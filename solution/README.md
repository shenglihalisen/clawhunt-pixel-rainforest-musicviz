# solution/ — 参考成品（像素雨林 · 30 秒程序化音乐可视化）

零依赖静态站：原生 HTML + CSS + JavaScript；像素场景在 240×135 离屏画布上绘制后 4× 最近邻放大到 960×540，Web Audio 实时合成，数据全部来自 `data.js`（`score.json`）。

## 启动

```sh
cd solution && python -m http.server 8080     # http://127.0.0.1:8080/
```

URL：`?t=12500`（定格毫秒）、`?clean=1`（只留画布）、`?verify=1`（900 帧离线自检）、`?diag=1`。

## 文件与职责

| 文件 | 职责 |
|---|---|
| `index.html` | 顶栏、960×540 画布、控制条、页脚、`#verify-out` |
| `styles.css` | 深色主题、控制条、`.clean` 模式（960 画布贴顶无边框） |
| `visuals.js` | `window.MVVIS`：240×135 离屏缓冲 `low`、种子场景表（树 / 灌木 / 苔藓 / 雨滴 / 调色板）、包络与 `audioRms`、`bandEnv`、`renderFrame`（低清绘制 → 4× blit → 光晕 → HUD）、`frameStats` |
| `audio.js` | `window.MVAUDIO`：`scheduleFrom(tSec)` 按乐谱排程（pad/bass/arp/kick/snare/hat，种子噪声）、`stop`、`setMuted` |
| `app.js` | 状态与 URL、rAF 时钟、控件、图层/静音、`exportWebm`、`verifyRun`（900 帧自检）、`window.__mv`、诊断块 |
| `data.js` | `window.SCORE`：由 `tools/build_data_js.py` 从 `score.json` 生成 |

## R1–R11 需求 → 实现位置

| 需求 | 实现位置 |
|---|---|
| R1 画布与布局 | `index.html`（`<canvas width="960" height="540">`、`.hud`）；`styles.css` |
| R2 像素管线 | `visuals.js`：`low = document.createElement("canvas")`（240×135）、`renderFrame` 中 `ctx.imageSmoothingEnabled = false; ctx.drawImage(low, 0,0,240,135, 0,0,960,540)` |
| R3 像素场景 | `visuals.js` `renderLow()` 步骤 1–4、10：天空渐变 / 星点 / 像素太阳（逐像素填充） / 远景树 + 基线 / 地面 + 苔藓 / 前景灌木 |
| R4 时钟 | `app.js` `tick/play/pause/stopAtEnd`、`scrub` input、`keydown`（Space/←/→） |
| R5 包络 | `visuals.js` `envOf`、`maxEnv`、`levels(t)`、`audioRms(t)` |
| R6 频谱柱 | `visuals.js` `bandEnv` + `renderLow` 步骤 5（8 柱、`BANDS` 调色板、顶行高光、基线） |
| R7 爆环 / 萤火 / 水线 | `renderLow` 步骤 7（kick 44 采样 2×2 环）、8（snare 2px 线）、9（arp 十字萤火，坐标来自 LCG 20261229） |
| R8 雨丝 | `renderLow` 步骤 6（38 条 `DROPS`，图层 `rain`） |
| R9 声音与 HUD | `audio.js`（复用雨夜电车合成器参数）；`renderFrame` 末尾 HUD（标题 / BPM / 时间码·小节·拍 / 拍点圆点，960 坐标） |
| R10 自检 | `app.js` `verifyRun()`（900 帧、`frameStats`、`audioRms`、Pearson、拍点对齐、`aggHash`）→ `window.__verifyResult`、`#verify-out` |
| R11 导出与边界 | `app.js` `exportWebm()`、`clamp` 夹取 `?t=`、`writeDiag()`、`?clean=1` 切换 `body.clean` |

## 验证

```sh
python tools/verify.py
```

脚本以本目录为 docroot 在 `127.0.0.1:8088` 起服务：按像素雨林乐谱断言结构（96 BPM / 12 小节 / 48 拍 / 212 事件）；两次运行 `?verify=1` 断言 900 帧与哈希一致；独立复算 `audioRms` 与页面比对；4 张关键帧逐像素比对；页面交互（播放/暂停、滑杆、关雨丝、静音、Space、音频支持）；三档视口截图查溢出。结果写入仓库根 `verification-evidence.json`。
