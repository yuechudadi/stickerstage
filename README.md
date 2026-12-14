# StickerStage 🎬

**把 GIF 表情包 + 一份台词脚本，一键拼成 9:16 竖屏剧情短视频。**
**Turn GIF stickers + a YAML script into a vertical story video.**

![license](https://img.shields.io/badge/license-MIT-green)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

做表情包二创视频的人都知道这套手工流程：找场景底图、把 GIF 放大叠上去、
用前景盖住下缘让角色"站进"场景里、逐句加字幕、卡着 BGM 硬切。
在剪辑软件里一条 15 秒的视频要拖半小时。

StickerStage 把这套流程变成一份可复用的 YAML 脚本：

```yaml
title: my-sticker-story
canvas: { width: 1080, height: 1920, fps: 24 }
scenes:
  - duration: 2.5
    background: { image: assets/room.png }
    foreground: { color: "#3a2a24", height: 320 }   # 遮住角色下缘
    stickers:
      - { file: assets/hero.gif, width: 540, x: 90, y: 1010 }
      - { file: assets/buddy.gif, width: 590, x: 430, y: 960 }
    subtitles:
      top: "下班回家啦"          # 旁白层
      dialogue: "我回来啦！"     # 台词层
      bottom: "scene 1"          # 底部小字层
```

```bash
pip install stickerstage        # 需要系统里有 ffmpeg
stickerstage render script.yaml -o output.mp4
```

## 特性

- **三层字幕**：顶部旁白 / 中部台词 / 底部小字，自动换行、描边
- **前景遮挡**：前景带盖住贴纸下缘，角色像站在场景里，而不是浮在图上
- **GIF 原生循环**：按 GIF 自带帧时长循环，短 GIF 自动补满镜头时长
- **场景硬切**：每场独立背景（图片或纯色），换场即换景
- **BGM**：脚本里指定一首背景音乐，自动循环/裁剪到视频时长
- **配音卡点**：每场挂一个配音文件，镜头时长自动按配音对齐（前置停顿+配音+尾部停留），台词永不被切；有配音时 BGM 自动压低
- **零素材绑定**：贴纸和背景都是你自己的文件，工具不内置任何 IP 素材

## 快速开始

```bash
git clone https://github.com/yuechudadi/stickerstage.git
cd stickerstage
pip install -e .
python examples/demo/make_assets.py   # 生成 demo 素材（仓库不存二进制）
stickerstage render examples/demo/script.yaml -o demo.mp4
```

想从零写自己的：

```bash
stickerstage init my-story     # 生成 script.yaml 模板
stickerstage validate my-story/script.yaml
stickerstage render my-story/script.yaml -o my-story.mp4
```

脚本格式的完整说明见 [docs/script-format.md](docs/script-format.md)。

## 示例

`examples/demo/` 里有一个完整示例（素材由 `make_assets.py` 现场生成，
无第三方版权素材），渲染结果：

两场示例：下班回家双人同框 → 夜深了单人收尾，
三层字幕 + 前景遮挡下缘，渲染后即得 5 秒 1080×1920 成片。

## 路线图

- [x] 每场独立配音轨 + 台词时长自动对齐（v0.2.0）
- [ ] 贴纸入场/退场动画（弹入、滑入、抖动）
- [ ] 字幕样式主题（云朵泡泡、无框手写体、描边粗细）
- [ ] 背景场景包格式（多场景一键切换）
- [ ] Web 预览：改脚本实时看单帧

欢迎提 issue 和 PR，见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可

MIT © yuechudadi。工具本身自由使用；你用它拼的视频里贴纸素材的版权归原作者，
发布前请确认你有使用权。
