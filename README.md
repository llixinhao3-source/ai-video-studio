![Video Studio](cover.svg)

# 短片工作台 · Video Studio

## 预览能播放，哪几秒还需要回看？

[逐帧细节检查](focus_review.py)给剪辑人员标出同一镜头中细节突然减少的时段。只给出复核位置，不改片、不自动验收。适用三段各 5 秒的 9∶16 无声母片，24 fps、YUV420p。需要 FFmpeg、ffprobe 和 Pillow。

```bash
python focus_review.py preview.mp4
python -m unittest test_focus
```

[自制测试](test_focus.py)用平移条纹和纯色画面编码一条 H.264 短片。第一镜没有触发提醒。第二镜人工加入三处模糊，定位到第 140–145 帧和 193–201 帧，分别从 5.833 秒和 8.042 秒开始。**漏掉第 166–167 帧**，这两帧短于三帧触发门槛。第三镜纹理不足，返回 insufficient_detail，需人工检查。输出帧号从零开始，stop 和 until_s 均不含终点。

每镜跳过首尾各 7 帧，在固定区域比较灰度图和轻度平滑图的平均差值。连续至少三帧低于镜内中位数的 36% 才提示回看。[参数](business/focus.json)可独立调整。主体移出取样区也可能触发提醒，持续整镜的失焦可能没有明显下降。no_drop 只表示未发现相对下降。尚未用真实广告评测。

## V18 · 画面里有咖啡，能证明它无糖吗？

[实测记录](caption-results.json)来自本机 LAION CLIP 和两条真实编码的演示短片。咖啡、挂钟各有三段，分别测试主体相符、主体写错和缺少画面依据。6 段中有 2 段主体相符、2 段错配、2 段转人工。即便识别出咖啡，「无糖咖啡」仍然需要资料支持。

[检查器](caption_review.py)读取 720 × 1280、24 fps 的 15 秒无声工作台成片。每镜取 3 帧，裁掉字幕、页码和进度条，再对照[配置](business/caption_review.json)中的英文图像描述。中文文案映射到有限主体词表，要求三帧投票一致且余弦得分和领先幅度达标。subject_match 只表示主体一致。无法核对任意修饰语、动作、品牌、价格或口播。文案由调用方提供，程序不做字幕 OCR。

按 V3 准备本地 CLIP。assets 内使用企业平台配套的 coffee.png 与 clock.png。图片来自 scikit-image 的 CC0 咖啡照片和自制挂钟。演示采用重复静态图，不能据此推断真实广告的准确率。

```bash
python verify_caption.py /tmp/clip ../assets
python caption_review.py /tmp/clip preview.mp4 午后咖啡 圆形挂钟 无糖咖啡
python -m unittest test_storyboard
```

## V17 · 只修第二个镜头，另外两个有没有变？

在 15 秒培训短片中插入 4 帧黑画面，三个镜头的中间帧仍然正常。[逐帧检查](shot_review.py)定位到第二个镜头第 133–136 帧（从零计数，约 5.54 秒）。用已核准母片的第二段替换后，另外 240 帧解码像素的 SHA-256 全部与返工前一致。[返工前](shot-before.json) · [返工后](shot-after.json)

```bash
python -m unittest test_preview
python shot_review.py defect.mp4 --approved master.mp4
python shot_review.py defect.mp4 --approved master.mp4 --replace 2 --output review.mp4
```

适用范围为本工作台固定三段、24 fps、15 秒、单视频轨的 YUV420p 文件。逐帧缩小到 90 × 160 检测低对比画面及突变，提供已核准母片时另对比全分辨率解码帧。检查带淡入淡出的成片可用 --fade 跳过边界亮度检查。[阈值配置](business/shot_review.json)

替换只用于无转场版本，需业务人员确认母片授权和镜头顺序。整个容器重新编码为无损 H.264 审片文件，建议用 FFmpeg 或 VLC 检查。其他镜头仍有差异时会保留失败状态。工具不识别台词或商品语义，也不会自动发布。

## V5 · 企业短片项目联调

[短片适配器](project_preview.py) 从标准输入读取 candidate 本地图、asset 文件摘要、lines 三行已确认文案与 output 新 MP4 路径。校验输入后用 Pillow 和 FFmpeg 制作三张各五秒的静态画面，检查单视频轨时长并返回文件摘要。需安装 Pillow、FFmpeg 和中文字体，必要时指定 PREVIEW_FONT。仅供可信服务调用。

在[企业 Agent](https://github.com/llixinhao3-source/enterprise-ai-agent) 中按联调指南运行完整流程。接口为本地 JSON 进程协议，没有开放网络端口。

## V4 · 画面和口播说的是同一件事吗？

1. 打开 index.html，展开「参考视频与脚本」，导入[对齐样例](director-example.json)或[错位样例](director-conflict.json)。
2. 核对口播、分镜与脚本，补齐空行。可选择分析时的原始图片，浏览器按内容摘要匹配各镜。确认后才替换文案和配图。
3. 确认生成无声预览。没匹配的镜头使用通用配图或模板。口播仅用于核对，配音合成仍走独立流程。

### 本地分析

需要 Python 3.12、FFmpeg、ffprobe 和带普通话单人音轨的 0.8 至 30 秒 MP4。按 V3 下载 CLIP，然后准备另外两个模型。只使用获授权素材。JSON 含转写原文，分享前先检查。

```sh
pip install -r requirements-storyboard.txt
hf download Qwen/Qwen2.5-0.5B-Instruct --revision 7ae557604adf67be50417f59c2c2f167def9a775 --include '*.json' merges.txt model.safetensors --local-dir /tmp/qwen
hf download Systran/faster-whisper-small --revision 536b0662742c02347bc0e980a01041f333bce120 --local-dir /tmp/whisper
python director.py reference.mp4 /tmp/clip /tmp/qwen --whisper /tmp/whisper --assets coffee.png clock_motion.png > draft.json
```

[业务配置](business/voice.json)与[编排逻辑](director.py)分开维护。Whisper 以词的时间中点归镜，CLIP 比较三帧和候选图片，使用平均余弦相似度和领先幅度过滤。最多 16 张 JPEG 或 PNG，每张不超过 12 MP，网页每张限 20 MB。同一主体词同时出现在图像分类和口播中才调用本地 Qwen。输出仅接受原句或限定前缀加主体，否则退回短口播或留空。词表匹配无法判断复杂否定或核实商品参数。

### 六秒对照实验

给 V3 三镜样片配上合成普通话，每两秒一句「这是一杯咖啡」「这是一只小猫」「这是火箭」。实际跑通 CLIP、Whisper small 和 Qwen2.5 0.5B。两镜采用受限模型文案，一镜沿用转写。早期自由生成把静止火箭写成升空，加入输出检查后已拦截此类措辞。将音轨顺序旋转为猫、火箭、咖啡，三镜均留空，第二镜多收了下一句的「这是」。

[公开图片目录](https://github.com/scikit-image/scikit-image/tree/v0.22.0/skimage/data)中的 coffee.png（Rachel Michetti，CC0）和 clock_motion.png（Stefan van der Walt，公有领域）参与匹配。首镜命中同源咖啡图，分数 0.9565，其余两镜未匹配。仅验证同源素材与干扰项，跨角度、相似商品、多人语音和噪声仍待测试。CI 验证规则和浏览器操作，模型推理在本地运行。

## V3 · 参考片里拍了什么？先看分镜，再决定用哪句文案

1. 打开 index.html，在「参考视频与脚本」里导入 [示例 JSON](storyboard-example.json)。体验示例无需安装模型。
2. 核对各镜结束时间，编辑中文草稿，补全空行后点「替换文案和节奏」。已有口播时码不兼容时保留原稿。
3. 使用自己的配图，确认生成并预览。成片使用工作台模板，不带入参考片画面和声音。

### 用自己的授权视频生成草稿

本地命令需要 Python 3.12、FFmpeg 和 ffprobe。使用有视频流时长的本地 MP4，时长 0.8 至 30 秒。浏览器单独使用时仍可直接分析节奏，语义识别需要先运行 Python。

```sh
pip install -r requirements-storyboard.txt
hf download laion/CLIP-ViT-B-32-laion2B-s34B-b79K --revision 1a25a446712ba5ee05982a381eed697ef9b435cf --include '*.json' merges.txt model.safetensors --local-dir /tmp/clip
python storyboard.py reference.mp4 /tmp/clip > draft.json
```

[分析程序](storyboard.py)每 100 毫秒比较画面变化，每镜在 25%、50%、75% 采样。CLIP 将图像与[业务配置](business/shots.json)中的英文描述匹配。至少两帧支持同一类别，且平均余弦相似度与前两类得分差都过线，才使用对应的中文模板。其他情况留空待复核。分差不代表准确率。当前只处理有限类别的静态画面语义，无法推断连续动作、语音内容和商品功效。

### 验证范围

从 [scikit-image v0.22.0 示例目录](https://github.com/scikit-image/scikit-image/tree/v0.22.0/skimage/data) 取 coffee.png、chelsea.png、rocket.jpg，按顺序各显示 2 秒，合成 480×320、25 fps 无声硬切 MP4。模型依次返回咖啡、猫、火箭，结束时间为 2、4、6 秒。[两秒纯灰对照](storyboard-control.json)返回复核，文案为空。类别预先配置，四个镜头只验证流程。CI 检查结果文件、边界、离线 Chrome 导入与导出，不下载模型。

## V2 · 用参考片的节奏，制作自己的短片

1. 打开 index.html，选择模板与自己的配图。
2. 展开「参考视频与脚本」，选择获授权的本地 MP4 或 WebM。按建议镜头数填写文案，核对每镜结束时间，可手动修正。
3. 确认并生成，预览后保存。若填写口播区间，最终切点优先保护口播。

参考片只在浏览器内解码，渲染器只接收时间点。不会把参考画面、字幕或声音合入成片。适合 0.8 至 30 秒的可定位短片，最多 8 镜，每镜至少 800 毫秒。切换模板或点击「恢复模板节奏」可清除参考节奏。

[本地分析](reference.js) · [采样与阈值配置](business.js) · [逐帧结果](rhythm-results.json) · [窄屏操作预览](rhythm-mobile.png)

浏览器每 100 毫秒采样 32 × 18 RGB 图，按相邻帧平均绝对变化选取强切点。优先保留变化大的切点，去除间距过近的候选。只检测视觉突变，不理解语义。闪光、快速运动可能误报，淡入淡出或相似构图可能漏检。若时长元数据缺失或解码失败，可直接手填结束时间。

**本地 Chrome 验收**　用 FFmpeg 生成无声三色参考片，镜头分别持续 1.5、2.5、2 秒。离线页面检测到 1.5 和 4 秒切点。换成参观提示文案后录制 180 帧，逐帧检测导出画面在 1.512、4.012 秒切换。本次偏差各 12 毫秒，非通用精度保证。另验收 1280、390、320 像素宽度。原有录制与混音链路在 Chrome、Firefox 和 Playwright WebKit 上用两路测试噪声复测，不代表新增参考分析已通过手机真机或真人听感验证。

```sh
# 需本地 Chrome、Python 3、FFmpeg、ffprobe、Node.js 22
npm install --no-save --no-package-lock playwright-core@1.56.1
node verify_reference.cjs
```


选择模板与图片，确认分镜，生成竖屏短片。

新品展示、员工培训和展览预告分别使用每镜 2、3、4 秒。可修改为 1 至 8 行，每行 1 至 14 字。

**[下载演示包](https://github.com/llixinhao3-source/ai-video-studio/archive/refs/heads/main.zip)**　·　[核心实现](core.js)　·　[测试用例](test.cjs)　·　[作品集](https://github.com/llixinhao3-source)

解压后用桌面 Chrome 打开 `index.html`。核心流程无需安装依赖或配置密钥。使用模拟或公开材料。

[复杂背景盲听报告](LISTENING.md) · 六人听写合成通知，原模式答对 22/54 个要点，口播优先答对 47/54 个。

## 上一句还没说完，画面就切走了怎么办？

在默认三镜模板展开「按口播调整切镜」，粘贴以下自制模拟时码。每行对应一镜的口播起止时间，单位为毫秒。点击生成后保存短片。

```text
100-2500
2700-3700
3900-5600
```

| 六秒演示 | 第一处切镜 | 第二处切镜 | 对应画面完整覆盖的口播段 |
|---|---:|---:|---:|
| 原等长方案 | 2.0 秒 | 4.0 秒 | 1/3 |
| 初版贴着口播边界切镜，Chrome 实录 | 2.511 秒 | 3.912 秒 | 2/3 |
| 改进后计划 | 2.6 秒 | 3.8 秒 | 3/3 |
| 改进后 Chrome 实录 | 2.611 秒 | 3.812 秒 | 3/3 |

[分镜算法](core.js)先从末镜倒推可用时间，再顺序调整切镜，保持总时长及[最短镜头规则](business.js)。口播重叠、超出片长或无法满足每镜至少 800 毫秒时会暂停生成。试把第二行改为 `2400-3700`，即可复现重叠提示。清空时码恢复等长模式，切换模板会清空时码。

**验证范围**　计划覆盖率只比较模拟时码和对应镜头的起止时间。用 `python3 check_cuts.py spot.webm` 检查默认样例导出文件，需要 FFmpeg 和 ffprobe。脚本按左上区域背景色识别换镜，检查顺序和计划偏差。初版计划在 3.9 秒切镜，录制晚了 12 毫秒，第三段开头仍是上一镜。改进版遇到口播边界时优先切在停顿中间。两次各解码 180 帧，改进后两处切镜均在停顿内。100 毫秒是该样例的检查容差。建议为实际配音留出停顿，并在合成后复听。网页不自动识别语音，这次未验证真人口播同步或手机端时码功能。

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
