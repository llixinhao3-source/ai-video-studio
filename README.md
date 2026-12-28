![Video Studio](cover.svg)

# 商品短片工作台 · Video Studio

导入商品图，确认三段文案，预览并录制 6 秒竖屏短片。

**[下载演示包](https://github.com/llixinhao3-source/ai-video-studio/archive/refs/heads/main.zip)**　·　[核心实现](core.js)　·　[测试用例](test.cjs)　·　[作品集](https://github.com/llixinhao3-source)

解压后用桌面 Chrome 打开 `index.html`。核心流程无需安装依赖或配置密钥。使用模拟或公开材料。

## 从一张图开始

直接点生成可使用自制圆环图形。也可上传自己的图片，每行文案对应两秒。保持标签页在前台，录完后可播放并保存。

Canvas 画布 → 分镜时间轴 → MediaRecorder。本地模板合成，静音，540 × 960。编码和时长取决于浏览器与设备，后台节流会影响录制。没有第三方视频抓取或扩散模型。

## 复现与测试

```sh
git clone https://github.com/llixinhao3-source/ai-video-studio.git
cd ai-video-studio
node --test test.cjs
```

Node.js 22+ · Tests exercise the domain logic. Open `index.html` locally for the interactive demo. Browser APIs require separate device checks.

`core.js` 实现业务规则，`app.js` 负责页面交互。公开原型由 AI 辅助开发，功能范围以本仓库为准。
