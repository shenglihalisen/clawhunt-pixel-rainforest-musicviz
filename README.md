# 像素雨林 · 30 秒程序化音乐可视化 — Visual Coding 题包（代码生成视频 · 音乐可视化 · 中等）

一道完整的 Visual Coding 创意编程评测题：给定一份 96 BPM、12 小节、212 个事件的合成乐谱，要求用**原生 Web Audio 实时合成 + 240×135 像素画布（4× 最近邻放大到 960×540）逐帧渲染** 30 fps、900 帧的「像素雨林」音乐可视化，并提供定格、图层开关、WebM 导出与 900 帧离线确定性自检。

四部分齐全：**原始需求**（`task/brief.md`）· **输入素材**（`inputs/`）· **参考成品**（`solution/`）· **验收 rubric**（`rubric.md`）。编号 #03441，场景「代码生成视频 · 音乐可视化 · 中等」。

## 验收标准 → 文件映射

| 验收标准 | 对应文件 | 说明 |
|---|---|---|
| 1. 四部分齐全，放一个仓库 | `task/brief.md` · `inputs/` · `solution/` · `rubric.md` | 本 README 顶部即入口 |
| 2. 参考成品干净环境可启动运行、与需求逐条对应 | `solution/index.html` + `visuals.js` + `audio.js` + `app.js` + `styles.css` + `solution/README.md` 的 R1–R11 对照表 | 零依赖静态页：`python -m http.server 8080 --directory solution`，或 `file://` 直接打开 |
| 3. rubric 对视觉 / 功能 / 定量各有可判定条件 | `rubric.md` | 视觉 V1–V5、功能 F1–F6、定量 Q1–Q7，全部「是 / 否」+ 复核方法 + 期望值 + 反向检查 |
| 4. 素材来源与授权（覆盖训练并允许改写） | `PROVENANCE.md` · `LICENSE` | 全部自建/自生成（合成乐谱、无采样）；MIT；逐文件来源表 |
| 5. 属指定场景与题型、不与其他单重复 | `task/brief.md` 第 1 行 · 本 README | 「像素雨林」清晨像素风（像素太阳/树影/八色频谱/萤火/爆环）与雨夜电车的平滑霓虹风在题材、画风、图层、调性上完全区分；编号 #03441 |

## 目录结构

```
pixel-rainforest-musicviz/
├─ README.md                       本文件
├─ task/brief.md                   原始需求 R1–R11，三轮演进
├─ inputs/
│  ├─ audio/score.json             乐谱：96 BPM、12 小节、48 拍点、212 事件（pad/bass/kick/snare/hat/arp）
│  ├─ audio/synth-spec.md          包络、audioRms、像素场景逐元素公式、HUD、?verify=1 自检契约
│  ├─ design/frames/t_0000.png  t_6000.png  t_15000.png  t_29000.png   4 张 960×540 参考关键帧
│  └─ design/poster.png            海报（= t_15000）
├─ solution/                       零依赖参考成品
│  ├─ index.html                   顶栏 + 960×540 画布 + 控制条
│  ├─ styles.css                   深色主题、.clean 模式
│  ├─ visuals.js                   240×135 像素缓冲 + 4× blit + 光晕 + HUD；包络/audioRms/frameStats
│  ├─ audio.js                     Web Audio 排程合成（无采样；噪声 buffer 种子 20261228）
│  ├─ app.js                       rAF 时钟、控件、verifyRun（900 帧离线）、exportWebm、window.__mv、diag
│  ├─ data.js                      由 inputs/audio/score.json 生成
│  └─ README.md                    R1–R11 对照表 + 启动说明
├─ tools/
│  ├─ gen_score.py                 乐谱生成器
│  ├─ build_data_js.py             JSON → solution/data.js
│  ├─ capture_frames.py            重拍 4 张参考关键帧（CDP，960×540）
│  └─ verify.py                    验收脚本（独立复算 + 两次 900 帧自检 + 关键帧像素比对 + 交互 + 三档视口）
├─ evidence/                       三档视口截图
├─ rubric.md                       评分器（V / F / Q 三表 + 反向检查）
├─ PROVENANCE.md · LICENSE         来源、授权、MIT
└─ verification-evidence.json      自动验收实测输出
```

## 启动（参考成品）

```sh
cd solution && python -m http.server 8080     # http://127.0.0.1:8080/
```

URL 参数：`?t=12500` 定格、`?clean=1` 只留画布、`?verify=1` 900 帧离线自检、`?diag=1` 诊断 JSON。

## 验收（一键复现）

```sh
python tools/verify.py          # 全量（含两次 900 帧自检，约 25–40 s）
python tools/verify.py --layout # 只检查必需路径
python tools/capture_frames.py  # 可选：重拍 4 张参考关键帧
```

依赖：Python 3.10+、`pillow`、`websocket-client`、本机 Chromium 内核浏览器（Edge / Chrome，可用 `VERIFY_BROWSER` 指定路径）。
成功时末行打印 `ALL CHECKS PASSED (n/n)`，并覆盖写入 `verification-evidence.json`。

最近一次结果：**35 / 35 通过**（见 `verification-evidence.json` 的 `summary` 字段）。

## 关键实测数字

| 项 | 实测 |
|---|---|
| 乐谱 | 96 BPM · 12 小节 · 48 拍（k×0.625 s）· 212 事件（pad 12 / bass 24 / kick 24 / snare 24 / hat 48 / arp 80）· 总长 30.0 s |
| 离线自检（`?verify=1`） | 900 帧 / 30 fps / `corr = 0.9814`（阈值 ≥ 0.85）/ `maxPeakOffsetMs = 25.0`（≤ 33.34）/ `lumMean 0.3048`、`rmsMean 0.4210` |
| 确定性 | 两次完整 900 帧运行 `aggHash = 979c6e92` 完全相同 |
| 关键帧逐像素 | `t=0 / 6000 / 15000 / 29000 ms` 与参考帧相似度 **1.00000**（960×540，0 像素不匹配） |
| 交互 | 播放 0.6 s → t = 599.93 ms；暂停冻结；滑杆 12000 → `12.000s`；关「雨丝」→ 帧哈希改变 |
| 视口 | 1440 / 768 / 390 无横向溢出、截图非空 |
