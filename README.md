![Video Studio](cover.svg)

# 短片工作台 · Video Studio

选择模板与图片，确认分镜，生成竖屏短片。

新品展示、员工培训和展览预告分别使用每镜 2、3、4 秒。可修改为 1 至 8 行，每行 1 至 14 字。

**[下载演示包](https://github.com/llixinhao3-source/ai-video-studio/archive/refs/heads/main.zip)**　·　[核心实现](core.js)　·　[测试用例](test.cjs)　·　[作品集](https://github.com/llixinhao3-source)

解压后用桌面 Chrome 打开 `index.html`。核心流程无需安装依赖或配置密钥。使用模拟或公开材料。

[复杂背景盲听报告](LISTENING.md) · 六人听写合成通知，原模式答对 22/54 个要点，口播优先答对 47/54 个。

## 从一张图开始

直接点生成可使用自制圆环图形。也可上传自己的图片，每行文案对应一个镜头。录制时保持前台。切到后台或画面停顿超过一秒时会取消录制，保留当前页面的文案与配图，返回后可重试。

Canvas 画布 → 分镜时间轴 → MediaRecorder。本地模板合成，静音，540 × 960。编码和时长取决于浏览器与设备，后台节流会影响录制。没有第三方视频抓取或扩散模型。

## 可选配音 · 让口播完整播完

网页仍录制静音画面。导出后用 [本地工具](narration.py) 加入自己录制或获授权的口播与环境声。需要 Python 3.9+、FFmpeg 和 ffprobe，编码器需支持 libx264 和 AAC。使用本地磁盘上允许创建硬链接的输出目录。

```sh
python3 narration.py spot.webm voice.wav lesson.mp4
python3 narration.py spot.webm voice.wav tour.mp4 --background room.wav --profile exhibition
```

- 只接受单路、无音轨、最长 60 秒的短片。口播超时、全静音或自身峰值超过预留上限时停止导出，保留原件。短口播结束后不循环。环境声只取短片时长。
- [场景配置](audio-policy.json) 单独定义培训和展览的环境声增益及混音峰值上限。两路都重采样为 48 kHz 单声道。若峰值之和可能超限，只降低环境声的全片增益。例如培训模式下两路峰值均为 0.8，口播保持原增益，环境声增益从 0.25 降至 0.10。
- 重新编码为 H.264 和 AAC 后再解码检查。音视频轨时长相差超过 50 毫秒，或解码采样峰值达到满刻度，均不交付文件。成功时终端显示增益、峰值和时长差。

**回归案例**　流式 WebM 可能不带总时长，初版曾误拒有效文件。现改用视频包时间戳估算，最后一帧缺少时长时参考相邻间隔。[测试](test_narration.py) 在临时目录生成两种 2 秒 WebM，以及 16 kHz 和 44.1 kHz 的确定性噪声信号。两种文件都实际导出并检查了 MP4，超长输入会被拦截。运行测试还需要 libvpx-vp9 编码器。

[验证记录](VALIDATION.md)涵盖音轨、参考信号指标和浏览器录制。[两台手机实测](VALIDATION.md#手机真机录制)中，Android 夸克保存 WebM，iPhone Safari 保存 MP4。两台均能从文件管理播放到结尾，录制中切后台后可保留文案并重新生成。Android 独立 Chrome、真人讲师录音的听众评测、感知响度与逐帧同步仍待验证。

### 口播优先模式

环境声可能盖过较轻的语句。使用 `python3 narration.py spot.webm voice.wav lesson-voice.mp4 --background room.wav --profile speech` 可额外按短时音量限制背景声。原有模板默认参数保持不变。

[中英文口播对照与浏览器验证](VALIDATION.md) · [跨浏览器脚本](browser-check.cjs) · [可懂度对照脚本](intelligibility.py)

## 复现与测试

```sh
git clone https://github.com/llixinhao3-source/ai-video-studio.git
cd ai-video-studio
node --test test.cjs interruption.test.cjs
python3 -m unittest -v test_narration
```

Node.js 22+ · Tests exercise the domain logic. Open `index.html` locally for the interactive demo. Browser APIs require separate device checks.

[业务配置](business.js) 提供场景参数，`core.js` 实现共享逻辑，`app.js` 负责页面交互。公开原型由 AI 辅助开发，功能范围以本仓库为准。
