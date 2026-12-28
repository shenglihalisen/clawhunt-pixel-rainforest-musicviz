# 来源与授权（Provenance & Licensing）

本题包内所有文件均为本单原创或由本仓库脚本生成；不含第三方素材、采样音频、第三方代码、真实数据或个人信息。整体 MIT 许可（见 `LICENSE`），允许用于 AI 模型的训练、评测与改写加工。

| 文件 / 目录 | 来源 | 许可证 | 可用于训练 / 评测 / 改写 |
|---|---|---|---|
| `task/brief.md`、`inputs/audio/synth-spec.md`、`rubric.md`、`README.md`、`PROVENANCE.md`、`solution/README.md` | 本单原创撰写 | MIT | 是 |
| `inputs/audio/score.json` | `tools/gen_score.py` 生成：固定和弦进行（C Am F G ×3）、固定五声音阶琶音模式与节奏模板，全程无随机数 | MIT | 是 |
| `solution/data.js` | `tools/build_data_js.py` 由 `score.json` 机械打包（完全一致） | MIT | 是 |
| `solution/index.html`、`styles.css`、`visuals.js`、`audio.js`、`app.js` | 本单原创手写；像素场景、Web Audio 合成、确定性哈希全部自写，无任何库 | MIT | 是 |
| `inputs/design/frames/t_*.png`、`poster.png` | 由 `tools/capture_frames.py` 驱动 `solution/` 在 `?clean=1&t=T` 下 960×540 截图生成 | MIT | 是 |
| `evidence/shot_1440.png`、`shot_768.png`、`shot_390.png` | `tools/verify.py` 生成 | MIT | 是 |
| `tools/gen_score.py`、`tools/build_data_js.py`、`tools/capture_frames.py`、`tools/verify.py` | 本单原创；仅 Python 标准库（`verify.py` 另用 Pillow、websocket-client） | MIT | 是 |

## 明确不存在的内容

- 无外部网络请求：`solution/` 下 `html/js/css` 不含 `http://` / `https://` 引用。
- 无音频采样与位图素材：声音由振荡器 + 种子噪声合成，画面由代码逐像素绘制；参考帧为自截图。
- 无第三方库 / 字体 / 框架：使用系统字体栈与等宽字体。
- 无真实音乐版权内容：「像素雨林」为虚构曲名，旋律由三和弦进行与五声音阶琶音模式生成，不含任何既有作品片段。

## 许可摘要（MIT）

允许免费使用、复制、修改、合并、发布、分发、再许可及销售副本，须保留版权与许可声明。软件按「原样」提供，不附带任何担保。
