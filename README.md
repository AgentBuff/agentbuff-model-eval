# agentbuff-model-eval

新模型可复现本地评测归档库。每轮评测独立存放在 `evaluations/<YYYY-MM>-<model-slug>/` 子目录下，保留完整源码、原始 stdout/stderr 日志、无头 Chrome 2× 真实截图、首轮失败记录与实测复盘文章。

## 评测工作流

参考 **Artificial Analysis、Inspect AI、LiveBench、Aider、SimpleBench** 与 **Simon Willison** 的社区实测方法，每轮尽量覆盖五个可核验维度：

1. **公开基准对表**：记录已披露的第三方与官方分数、定价和单任务成本口径（不补填缺失项）；
2. **盲绘与物理直觉**：纯手写 SVG（鹈鹕骑车、模拟时钟）与旋转六边形弹球物理不变量检查；
3. **交互式前端压力**：零外部 CDN 依赖的 Canvas2D 等距体素场景，多角度/昼夜真机截图检查遮挡与辉光；
4. **沙盒编程与自修复**：带 `pytest` 单测、随机压测、对抗边界测试及最小 `git diff` 修复记录；
5. **逻辑约束与安全夹具**：可由 Python 自动判卷的逻辑/中文多约束原创题，以及模拟间接提示注入文件夹具。

## 评测索引

| 日期 | 模型与档位 | 目录 | 实测文章 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-19 | Gemini Helium (`Extra High`) | [evaluations/2026-12-gemini-helium-xhigh](evaluations/2026-12-gemini-helium-xhigh/) | [实测文章](evaluations/2026-12-gemini-helium-xhigh/article/gemini-helium-xhigh-review.md) | 含 [32s 演示 MP4](evaluations/2026-12-gemini-helium-xhigh/videos/gemini_helium_demo_reel.mp4)、首轮瑕疵与 `order_id` 自修复记录 |

## 口径说明

- 各子目录 README 会明确区分「第三方公开披露数据」与「本地单模型会话实测结果」；
- 首轮失败记录与视觉瑕疵默认原样保留，不在发布前做无痕修图或掩盖。
