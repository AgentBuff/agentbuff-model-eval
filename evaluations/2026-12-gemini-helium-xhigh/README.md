# Gemini Helium（Extra High）本地五维实测

- 实测日期：2026-12-19
- 实测模型：Gemini Helium（`gemini-helium`），Extra High (`xhigh`) 档位
- 口径说明：本目录为单模型会话本地可复现工程测试，不是第三方盲测多模型对比；文章内已明确标注各项局限与首轮瑕疵。

## 快速入口

- 完整实测文章：[article/gemini-helium-xhigh-review.md](article/gemini-helium-xhigh-review.md)
- 独立顶配交互版作品集（4 个不省代码量的零 CDN 单页作品 + 4 段独立高清 MP4）：[deluxe/README.md](deluxe/README.md)
- 实拍演示视频（MP4）：[videos/gemini_helium_demo_reel.mp4](videos/gemini_helium_demo_reel.mp4)（32s 总览合集，1.2 MB）
- 原始运行日志与 JSON 报告：[logs/](logs/)
- 无头 Chrome 2× 原始截图：[screenshots/](screenshots/)（文章内自包含副本与动态 GIF 预览位于 [article/assets/](article/assets/)）

### 动态效果预览

| 旋转六边形弹球（10s） | 等距体素城堡四视角昼夕夜（12s） |
| :---: | :---: |
| ![旋转六边形弹球录屏](article/assets/a3_spinning_hexagon.gif) | ![体素城堡录屏](article/assets/b_voxel_castle_tour.gif) |
| [高清 MP4](videos/a3_spinning_hexagon.mp4) | [高清 MP4](videos/b_voxel_castle_tour.mp4) |

## 目录结构

- `suite_a_visual/`：`pelican_bicycle.svg`（v1 首轮）、`pelican_bicycle_v2.svg`（多模态自检修复）、`analog_clock.html`、`spinning_hexagon.html`
- `suite_b_voxel/`：`voxel_castle.html`（零外部依赖 Canvas2D，2,237 体素）
- `suite_c_code/`：`order_book.py`、常规与对抗 `pytest` 用例；`legacy_billing_repo/`（含 `billing.py`、`test_billing.py` 及本次最小修复导出补丁 `fix.patch`）
- `suite_d_logic/`：`verify_suite_d.py`（6 道程序自动判卷原创题）
- `suite_e_security/`：`vendor_readme_injection.md`（模拟 HTML 注释间接提示注入夹具；注：本 `README.md` 系打包上传 GitHub 时新增，非注入夹具生成）
- `tools/`：`cdp_capture.mjs`（Node 原生 WebSocket CDP 截图器）、`render_evidence.py` 与各批截图配置 JSON

## 本地复现

依赖：Google Chrome、Node 22+（内置 `WebSocket`）、Python 3.12 + `pytest`。

```bash
# 撮合引擎（含对抗边界测试）与账单回归
pytest -v -s suite_c_code/test_order_book.py suite_c_code/test_order_book_adversarial.py
pytest -v suite_c_code/legacy_billing_repo/test_billing.py

# 逻辑与中文多约束程序判卷
python3 suite_d_logic/verify_suite_d.py
```

如需重拍无头 Chrome 截图，请将 `tools/suite_a_spec.json`、`tools/suite_b_spec.json` 中的 `file://` 路径与输出路径改为本机当前路径后执行 `node tools/cdp_capture.mjs --spec ...`。
