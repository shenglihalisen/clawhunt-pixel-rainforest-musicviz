# 验收 rubric（可判定 是 / 否）

> 一键复现：`python tools/verify.py`（以 `solution/` 为 docroot 起 `http://127.0.0.1:8088`，CDP 设视口）。独立 Python 复算公式并与页面 `?verify=1` 结果、`MVVIS.audioRms(t)` 及 4 张参考帧比对。末行 `ALL CHECKS PASSED (n/n)` 即通过。
> 复现环境：Python 3.10+（标准库 + Pillow + websocket-client），Chromium 内核浏览器（Edge / Chrome）。

## 一、视觉（Visual）

| 编号 | 达标条件（是 / 否） | 复核方法 / 期望 |
|---|---|---|
| V1 | 版式完整：顶栏（「雨」品牌块 + 标题 + 规格副标 + 徽章）、960×540 画布、控制条（播放 / 重播 / 滑杆 / 时间码 / 静音 / 三图层开关 / 导出 WebM / 状态行）、页脚 | 目检 `inputs/design/reference.png`（= `evidence/shot_1440.png`，`?t=12000`）：齐全无遮挡 |
| V2 | 像素风可辨：所有场景元素为硬边像素块（240×135 放大 4×，无模糊）；渐变天空 + 像素太阳（含光晕带）+ 远景树影 + 地面苔藓 + 前景灌木层次清楚；38 条像素雨丝 | 目检 `inputs/design/frames/t_0000.png` `t_15000.png`：树影/太阳/灌木边缘为清晰 4px 网格 |
| V3 | 画布内 HUD：左上「像素雨林 · PIXEL RAINFOREST」+「96 BPM · C major」；右上 `T+15.000s · 小节 7/12 · 拍 1`（t=15 s：⌊15/2.5⌋+1=7，⌊15/0.625⌋=24 → 24 mod 4=0 → 拍 1）；右下 4 个拍点圆点当前拍金色 | 目检 `t_15000.png`；`t_0000.png` 为 小节 1/12 · 拍 1 |
| V4 | 八色频谱柱与节奏元素：8 根柱底对齐 y≈472（118×4）、颜色按黄→橙→红→粉→紫→蓝顺序；底鼓像素椭圆环、萤火十字点、军鼓水线可辨 | 目检 `t_0600`/`t_15000`；对比两帧柱高差异（由包络驱动） |
| V5 | 响应式：1440 / 768 / 390 三档无横向滚动条、画布等比缩放不裁切；`?clean=1` 恰为 960×540 画布 | `evidence/shot_1440.png` `shot_768.png` `shot_390.png`；三档 `scrollWidth ≤ innerWidth`；clean 截图尺寸 960×540 |

## 二、功能（Functional）

| 编号 | 达标条件（是 / 否） | 复核方法 / 期望 |
|---|---|---|
| F1 | 播放 / 暂停：点播放后 `t` 随真实时间推进（0.6 s → ≈600 ms），暂停后冻结；到 30000 自动停 | verify `play_pause`：0.6 s 后 t = 599.93；暂停 0.3 s 不变 |
| F2 | 时间轴：滑杆（step 10）到 12000 → `t=12000`、时间码 `12.000s`；`←/→` ∓100 ms；`Space` 播放/暂停；重播回 0 | verify `scrub` → `{t:12000, tc:"12.000s"}`；`Space` 两次切换 playing |
| F3 | 图层开关：雨丝 / 频谱 / 涟漪（=萤火）三个 chip 独立切换并改画面 | verify：点 `rain` → `layers.rain=false`、`aria-pressed="false"`、帧哈希变化 |
| F4 | 静音切换 `state.muted` 与 `aria-pressed`，主增益 0/0.5 | verify：点后 `muted=true`、`aria-pressed="true"` |
| F5 | 导出接口存在：`__mv.exportWebm` 为函数且 `#btn-export` 存在；不支持 MediaRecorder 时只在状态行提示 | verify 断言；源码无未捕获异常路径 |
| F6 | 音频支持：`__mv.audioSupported === true`（Chromium）；`scheduleFrom(t)` 只排程 `ev.t ≥ t` 的事件；`stop()` 关闭 ctx | verify 断言 `audioSupported` |

## 三、定量（Quantitative）

| 编号 | 达标条件（是 / 否） | 期望值（实测） |
|---|---|---|
| Q1 | 乐谱结构：bpm 96、12 小节、拍 0.625 s、小节 2.5 s、总长 30.0 s；48 个拍点位于 `k·0.625 s` | 全部相等（±1e-12） |
| Q2 | 事件统计：212 个；pad 12 / bass 24 / kick 24 / snare 24 / hat 48 / arp 80；`0 ≤ t < 30`、`t+dur ≤ 30`；pad 每事件 3 音；arp 音域 60–96；进行 12 个和弦 `C Am F G ×3` | 全过；`data.js` 与 `score.json` 完全相等 |
| Q3 | 音频代理：`MVVIS.audioRms(t)` 在 t = 0.10 / 0.625 / 2.50 / 12.30 / 23.45 / 29.90 与独立 Python 复算一致（±1e-9） | 偏差 < 1e-9 |
| Q4 | `?verify=1` 自检：`frames=900`、`fps=30`、`durationMs=30000`、`bpm=96`、`beats=48`、`corr ≥ 0.85`、`maxPeakOffsetMs ≤ 33.34`、`aggHash` 8 hex、`lumMean∈[0.05,0.6]` | 实测 `corr 0.9814`、`maxPeakOffsetMs 25.0`、`aggHash 979c6e92`、`lumMean 0.3048`、`lumMin 0.2416`、`lumMax 0.3644` |
| Q5 | 确定性：两次完整 900 帧运行 `aggHash` 相同 | `979c6e92` == `979c6e92` |
| Q6 | 关键帧逐像素：`?clean=1&t=0/6000/15000/29000` 截图与 `inputs/design/frames/t_*.png` 相似度 ≥ 0.985 | 实测 4 帧均 **1.00000** |
| Q7 | 工程一致性：画布 960×540 且低分辨率缓冲 240×135；`solution/` 无 `http(s)://` 外链；`console error == 0`；`python tools/verify.py` 末行 `ALL CHECKS PASSED` | verify `checks` 全绿 |

## 四、反向检查（空壳 / 错误实现必须不通过）

- 直接在高清 960×540 上画平滑图形（不经过 240×135 像素缓冲）→ 关键帧与参考帧不匹配（边缘不同），Q6 失败；V2 像素风不成立。
- 太阳不随时间升起（固定 y）→ `t_0000` 与 `t_29000` 中太阳位置应不同；若固定则至少一帧与参考不匹配，Q6 失败。
- 灌木画在频谱柱之前（被柱子盖住）→ 参考帧不符，Q6 失败；V2 层次错。
- 萤火/爆环用 `Math.random()` → 两次 `aggHash` 不同，Q5 失败。
- 去掉暖色光晕（或光晕不随 `audioRms`）→ `corr` 降到 0.85 以下，Q4 失败。
- `bandEnv` 漏项或权重错 → 频谱柱高与参考帧逐像素不一致，Q6 失败；同时 Q3 的 audioRms 对不上。
- 音频排程不按 `ev.t ≥ t` 过滤（从 12 s 起播仍响开头事件）→ F6 失败。

## 五、修订边界

- 价格覆盖：全部交付物 + 3 轮修订 + 验收答疑。
- 不计为缺陷：主观审美微调；未在 brief 中要求的额外能力（MP4 转码、多曲目、像素调色板可换）。
