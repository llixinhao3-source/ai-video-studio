# 短片验收记录 · 人声与浏览器

## 背景声没有削波，为什么仍可能听不清？

旧策略只控制峰值。较轻的语句和背景声同时出现时，总峰值合格，背景声仍可能遮盖人声。新增的 speech 模式在峰值检查之外，按 100 毫秒窗口计算声音均方根。口播轨均方根至少为 0.01 的重叠窗口，要求背景轨低于口播至少 15 dB。整段使用满足条件的最小增益，避免音量反复跳动。它可能把全片环境声压得过低，不能识别录音本身的噪声。

## 口播对照

使用 [Paraformer 普通话示例](https://modelscope.cn/models/iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-pytorch/files) 和 [Whisper 英语测试录音](https://github.com/openai/whisper/blob/main/tests/jfk.flac)。录音只用于本地验证。英语原始录音重采样后触发峰值保护，两组对照均使用同一份预先衰减 3 dB 的单声道输入。

Chrome 录制的 12 秒培训短片，背景为同一段固定种子粉红噪声。FFmpeg 9.0.2 解码至 16 kHz 单声道，以原口播长度截取，使用 pystoi 0.4.1 测量标准 STOI。

| 样本 | 无背景 | training | speech |
| --- | ---: | ---: | ---: |
| 普通话，5.55 秒 | 1.0000 | 0.9872 | 0.9984 |
| 英语，11 秒 | 0.9998 | 0.6520 | 0.9814 |

只有两条录音。STOI 是参考信号与处理信号之间的客观指标，不能当成人类听写正确率。两条样本也参与了策略设计。这两条录音未做听众盲测。另见[合成语音六人盲听报告](LISTENING.md)。

### 自行复现

准备不超过画面时长的授权口播 voice.wav，起点与画面对齐。用新文件名输出，避免覆盖已有文件。

```sh
python3 -m pip install pystoi==0.4.1
ffmpeg -f lavfi -i 'anoisesrc=color=pink:duration=12:amplitude=0.85:seed=42' -ar 44100 noise.wav
python3 narration.py spot.webm voice.wav baseline.mp4 --background noise.wav --profile training
python3 narration.py spot.webm voice.wav protected.mp4 --background noise.wav --profile speech
python3 intelligibility.py voice.wav baseline.mp4 protected.mp4
```

## 跨浏览器对照

在 macOS 本机，Playwright Core 1.66.1 分别打开本地页面，选择培训模板，录制、下载并检查原片预览。再用 speech 模式混入普通话样本和上述噪声，输出 540 × 960 的 H.264 / AAC 文件。每个环境均将三份 MP4 静音播放到 ended，并检查分辨率和时长。

| 录制环境 | 原片格式 | 成片音视频轨时长差 | Chrome 播放 | Firefox 播放 | WebKit 播放 |
| --- | --- | ---: | --- | --- | --- |
| Chrome 159.0.8154.113 | WebM | 23.1 ms | 通过 | 通过 | 通过 |
| Firefox 162.0.1 | WebM | 1.7 ms | 通过 | 通过 | 通过 |
| WebKit 27.2 | MP4 | 8.3 ms | 通过 | 通过 | 通过 |

```sh
npm install --no-save playwright-core@1.66.1
npx playwright-core install firefox webkit
node browser-check.cjs voice.wav noise.wav
```

需要已安装的桌面 Chrome。脚本使用临时目录，结束后清理。音轨长度差不代表逐帧同步误差。此次未检查扬声器输出、Safari 应用、移动设备、后台录制或其他操作系统。

## 补测 · 桌面 Safari、长录制与切后台

macOS 上使用实际 Safari 26.6.2 打开仅监听本机的测试页面，录制并在页内播放 540 × 960 的 MP4 到结束，时长 6.003 秒。另一次录制中切标签，观察到页面切为 hidden，草稿保留，下载按钮隐藏，重新生成按钮可用。没有验证 Safari 写入下载目录或手机系统相册。

浏览器可能暂停后台绘制。页面改为在隐藏或画面更新间隔超过 1 秒时取消录制，避免交付不完整的文件。恢复仅适用于页面仍存活时的内存草稿。系统回收页面、刷新或关闭后不保证恢复。没有实现不中断的后台录制。其他三个自动化环境切标签时仍报告 visible，未计入后台通过样本。

| 单机前台测试 | 32 秒常规上限 | 128 秒压力测试 | 压力测试最大相邻视频包间隔 |
| --- | ---: | ---: | ---: |
| Chrome | 31.975 s | 127.972 s | 94 ms |
| Firefox | 31.975 s | 127.965 s | 284 ms |
| WebKit | 31.970 s | 127.968 s | 138 ms |

以 8 段各 4 秒的分镜测试。压力测试只在测试脚本中把分镜复制四遍并平移时间戳，复用原录制逻辑。时长取末包与首包的显示时间戳之差，未加末帧时长。能结束录制不代表帧间隔稳定。网页上限仍为 32 秒，配音工具上限仍为 60 秒。运行 `node --test test.cjs interruption.test.cjs` 检查分镜及中断保护。

## 补测 · 多语音与干扰声

增加 [SenseVoice 粤语示例](https://modelscope.cn/models/iic/SenseVoiceSmall/files) 和前述普通话录音。两人轮流说话的测试将两条录音间隔 0.2 秒拼接。每段前景声归一到峰值 0.65。干扰 A 为幅度变化的粉红噪声与短促噪声，B 在 A 上叠加英语干扰人声。比较同一前景、同一干扰下的两种增益策略。

| 输入 | A · training → speech | B · training → speech |
| --- | --- | --- |
| 普通话 | 0.9510 → 0.9988 | 0.9200 → 0.9948 |
| 粤语 | 0.8195 → 0.9452 | 0.7743 → 0.9418 |
| 两人轮流说话 | 0.9181 → 0.9860 | 0.8802 → 0.9881 |

以上均为参考信号 STOI。前景和干扰是可分别处理的音轨。已混在同一支麦克风里的多人抢话、真实街道或车间录音、真人录音的听众评分仍需单独验证。仓库不包含测试录音。

## 手机真机录制

测试者在同一局域网打开单文件测试页，使用默认素材生成无声竖屏短片。测试页内嵌的 [app.js](app.js)、[core.js](core.js) 和 [business.js](business.js) 与提交 `0acc98c` 一致。测试页简化了素材选择，并增加事件日志与手工反馈。每台手机完成一轮，每轮有三次生成操作。

| 设备与浏览器 | 第一次生成与保存 | 第二次录制中切后台 | 第三次回到前台重新生成 |
| --- | --- | --- | --- |
| OPPO K10 · Android 14 · 夸克 10.2.2.997 | spot.webm，文件管理播放至结尾 | 离开 3.3 秒，中断并保留文案 | spot.webm 生成完成 |
| iPhone 14 Pro · Safari | spot.mp4，文件管理播放至结尾 | 离开 8.8 秒，中断并保留文案 | spot.mp4 生成完成 |

### 验收范围

两台设备均记录到生成完成、点击保存、录制中离开前台、中断提示、返回时文案一致和重新生成完成。下载文件能从文件管理打开并播完由测试者确认。没有收到页内预览结束事件，也未单独复核第三次生成的文件。默认素材未验证自选图片保留。切后台时取消当前录制，返回后从头生成。

### 复测方法

保持前台生成，保存后从文件管理打开并播放到结尾。返回后再次生成，在录制进度出现时立即切到另一应用，约 5 秒后返回，检查中断提示、文案与重试结果。表中为实际记录的离开时长，安卓本轮未覆盖完整 5 秒。

### 版本与限制

安卓浏览器标识含 Chrome 123 和 Quark，按夸克计，独立 Chrome 待测。iPhone 系统自报为 iOS 27.0.1，浏览器标识的系统字段为 18_7，Version 字段为 27.0.1，未独立核实系统版本。此次只验证这两组设备与浏览器的短片流程，未测试系统相册写入、带声录制或手机长时间录制。
