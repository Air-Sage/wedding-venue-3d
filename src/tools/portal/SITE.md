# 良辰 · 香槟色婚礼

[看 60 秒影片](https://air-sage.github.io/wedding-venue-3d/)　[走进 14 桌会场](https://air-sage.github.io/wedding-venue-3d/tour/#aisle)　[三套布光](https://air-sage.github.io/wedding-venue-3d/lighting/)　[下载原片与离线影集](https://github.com/Air-Sage/wedding-venue-3d/releases/tag/v2026.12.14)

![双环舞台与香槟色花径](assets/4k/01.jpg)

本项目根据现场照片重建酒店宴会厅和前厅。影片以对戒开场，珍珠留影区与签到桌之后是一段 21 秒连续穿行。跨过第四道厅门，镜头绕到花门后方，沿花径压低再抬升，最后回到双环主舞台。场地尺寸和摆位仍需现场复核。

| 查看内容 | 入口和操作 |
| --- | --- |
| 影片 | [主片](https://air-sage.github.io/wedding-venue-3d/)提供 1080p 和 720p 播放，8 个章节可跳转。60 秒，24 fps，原创钢琴与弦乐配乐。 |
| 入席路线 | [独立 21 秒长镜头](https://air-sage.github.io/wedding-venue-3d/take/)显示同步机位、焦段和镜头高度。 |
| 布景 | [10 张 4K 图](https://air-sage.github.io/wedding-venue-3d/#photos)可放大、保存和回到对应的电影镜头。 |
| 光影 | [初稿与摄影版](https://air-sage.github.io/wedding-venue-3d/#light)和[四个机位的三套布光](https://air-sage.github.io/wedding-venue-3d/lighting/)可拖动分界线比较。 |
| 三维漫游 | [14 桌](https://air-sage.github.io/wedding-venue-3d/tour/#bird)采用预烘焙光照。[24 桌初稿](https://air-sage.github.io/wedding-venue-3d/classic.html)保留作对照。漫游用于查看空间和桌位，细部以影片和独立渲染的静帧为准。 |

## 本地预览

仓库根目录是 GitHub Pages 可直接托管的静态文件。用 Node.js 22 或更高版本执行以下命令，在浏览器打开 http://127.0.0.1:8186/ 。视频支持按字节分段读取。

```sh
node src/tools/portal/preview.mjs . 8186
```

[下载 14 桌离线漫游](https://github.com/Air-Sage/wedding-venue-3d/releases/download/v2026.12.14/liangchen-tour.html)。用桌面浏览器打开单个 HTML 文件即可离线走动。也可在仓库根目录直接用 Node.js 生成这个文件，无需安装其他依赖。

```sh
node src/tools/portal/offline.cjs . ../liangchen-tour.html
```

## 修改并重新生成网页

所有网页、模型和播放器依赖均在仓库中。更改源码后执行以下命令，使用仓库内已发布的 3D 数据、影片和图片重新生成网页。建议使用 Python 3.9+ 和 Node.js 24。

```sh
npm ci --prefix src/tools
python3 -B src/tools/portal/recompile.py
```

预览服务启动后，可用 Chrome 做交互验证。非 macOS 环境请将 CHROME 指向浏览器可执行文件。

```sh
node src/tools/portal/test_site.mjs http://127.0.0.1:8186/
```

- [网页构建与测试](src/tools/portal/)包含页面模板、双环图案、发布前的模型处理和端到端测试。
- [14 桌前端](src/webgl/src/)与[24 桌前端](src/web/index.html)使用 Three.js。三维场景的主厅、前厅和花艺来自 [Blender 建模脚本](src/scripts/)。
- [摄影与灯光](src/film/atelier/code/)、[剪辑和配乐](src/film/code/)为制作阶段源码。复现完整渲染管线还需要创作工程、原始素材与中间输出。这些文件单独交付。
- [原片](https://github.com/Air-Sage/wedding-venue-3d/releases/download/v2026.12.14/liangchen-1080p.mp4)保留高码率视频。在线版为重新压缩的播放副本。[离线影集](https://github.com/Air-Sage/wedding-venue-3d/releases/download/v2026.12.14/liangchen-offline.zip)完整解压后，打开“良辰_观影与布景.html”。

## 技术与素材

使用 Blender Cycles、Three.js、Draco、FFmpeg 和 [Poly Haven 的 CC0 纹理与环境素材](https://polyhaven.com/license)。窗外景观按设计补充。第三方库的权利归各自作者，详见 [Three.js 许可](lib/THREE-LICENSE.txt)和 [Draco 许可](https://github.com/google/draco/blob/main/LICENSE)。
