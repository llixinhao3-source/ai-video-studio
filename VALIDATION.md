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

只有两条录音。STOI 是参考信号与处理信号之间的客观指标，不能当成人类听写正确率。两条样本也参与了策略设计。未完成独立听众盲测，未验证多人交谈、方言或实际嘈杂环境。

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
