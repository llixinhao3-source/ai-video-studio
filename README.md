![Video Studio](cover.svg)

# 短片工作台 · Video Studio

选择模板与图片，确认分镜，生成竖屏短片。

新品展示、员工培训和展览预告分别使用每镜 2、3、4 秒。可修改为 1 至 8 行，每行 1 至 14 字。

**[下载演示包](https://github.com/llixinhao3-source/ai-video-studio/archive/refs/heads/main.zip)**　·　[核心实现](core.js)　·　[测试用例](test.cjs)　·　[作品集](https://github.com/llixinhao3-source)

解压后用桌面 Chrome 打开 `index.html`。核心流程无需安装依赖或配置密钥。使用模拟或公开材料。

## 从一张图开始

直接点生成可使用自制圆环图形。也可上传自己的图片，每行文案对应一个镜头。保持标签页在前台，录完后可播放并保存。

Canvas 画布 → 分镜时间轴 → MediaRecorder。本地模板合成，静音，540 × 960。编码和时长取决于浏览器与设备，后台节流会影响录制。没有第三方视频抓取或扩散模型。

## 复现与测试

```sh
git clone https://github.com/llixinhao3-source/ai-video-studio.git
cd ai-video-studio
node --test test.cjs
```

Node.js 22+ · Tests exercise the domain logic. Open `index.html` locally for the interactive demo. Browser APIs require separate device checks.

[业务配置](business.js) 提供场景参数，`core.js` 实现共享逻辑，`app.js` 负责页面交互。公开原型由 AI 辅助开发，功能范围以本仓库为准。
