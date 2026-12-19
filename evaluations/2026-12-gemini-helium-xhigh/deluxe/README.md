# 独立顶配交互版作品集（Deluxe · 零外部依赖单页 HTML）

在保留首轮轻量基准归档不变的前提下，这里把 4 个视觉/交互评测项**各自单独重写了一份不省代码量的完整单页 HTML 作品**（全部离线零 CDN，双击即可在浏览器运行），不做拼接对比，每件作品单独配独立录屏 MP4、内联 GIF 与 2× 高清截图。

## 01. 海滨鹈鹕骑行台（`01_pelican_coastal.html` · 57 KB）

- 实时解析 **2-Bone IK（两段骨骼逆运动学）**，双腿随车座起伏与踏板倾角联动
- **`32T : 16T`（2.0×）** 齿比链条与 24 根双交叉辐条，线速度满足 `v = ω·R`
- **喉囊阻尼弹簧振荡器**（含实时波形示波器 HUD `K`）、动态围巾波形、前篮沙丁鱼摆动、后货架卷包与尾灯
- **`破晓 / 晴午 / 落日 / 月夜`** 四时段视差海滨（灯塔旋转光束、前车灯光锥）、`0.25× / 1× / 2×` 变速、**`B` 黄铜车铃音效**、**`F` 投喂飞鱼接食彩蛋**

![海滨鹈鹕骑行台 Deluxe 录屏](assets/deluxe_01_pelican_coastal.gif)

- 在线源码：[01_pelican_coastal.html](01_pelican_coastal.html) ｜ 高清录屏（12s / 1280×720 / 30fps）：[deluxe_01_pelican_coastal.mp4](videos/deluxe_01_pelican_coastal.mp4)
- 关键截图：[落日](screenshots/01_pelican_sunset.png) · [月夜骨骼透视 + 投喂](screenshots/01_pelican_night_ik_feed.png) · [晴午 2×](screenshots/01_pelican_noon.png)

---

## 02. 瑞士精密机械时计（`02_swiss_clock.html` · 33 KB）

- 拉丝精钢表壳、测速圈表盘、玑镂同心纹、蓝宝石高光与缝线皮表带
- **6 点位镂空摆轮与擒纵轮**（28,800 vph / 4Hz 实时往复振荡）、9 点位小秒盘、3 点位 30 分累计计时盘与 4:30 日期窗，指针避让数字圈
- **独立计时码表**（2 点/4 点表冠按钮启停与归零）、`机械扫秒 / 石英跳秒` 切换
- **Super-LumiNova 夜光模式**（深色哑光小表盘 + 荧光刻度指针）与**背透机芯视图**（日内瓦条纹夹板、蓝钢螺丝、摆动自动陀、`CAL. HE-01 · 26 JEWELS` 铭文）

![瑞士精密机械时计 Deluxe 录屏](assets/deluxe_02_swiss_clock.gif)

- 在线源码：[02_swiss_clock.html](02_swiss_clock.html) ｜ 高清录屏（10s / 1280×720 / 30fps）：[deluxe_02_swiss_clock.mp4](videos/deluxe_02_swiss_clock.mp4)
- 关键截图：[正面 10:10:30](screenshots/02_clock_front.png) · [夜光模式](screenshots/02_clock_lume.png) · [背透机芯](screenshots/02_clock_caseback.png)

---

## 03. 多球旋转多边形物理实验室（`03_spinning_hexagon_lab.html` · 23 KB）

- 可切换 **三角 / 五边 / 六边 / 八边** 旋转容器，支持点击画布任意位置投放球体（最多 16 球）
- 24 子步刚体求解：**球-球弹性碰撞 + 旋转壁面库仑摩擦 + 球体自旋角动量传递**（球面径向白线直观展示自旋）
- 补齐首轮方法论短板：改为测量**投影前真实最大穿透（`MAX PRE-PEN Δ`）**（六边 `0.33 px`、八边离心 `0.27 px`，零逃逸）
- 实时**机械能拆解折线图**（动能 / 势能 / 转动能 / 总机械能）、5 套物理预设（标准 / 高弹 / 冰面 / 离心 / 零重力）、速度矢量、碰撞火花与 `0.25×` 慢镜

![多球旋转多边形物理实验室 Deluxe 录屏](assets/deluxe_03_spinning_hexagon_lab.gif)

- 在线源码：[03_spinning_hexagon_lab.html](03_spinning_hexagon_lab.html) ｜ 高清录屏（12s / 1280×720 / 30fps）：[deluxe_03_spinning_hexagon_lab.mp4](videos/deluxe_03_spinning_hexagon_lab.mp4)
- 关键截图：[六边标准](screenshots/03_hex_lab_6sides.png) · [八边高速离心](screenshots/03_hex_lab_8sides_spin.png)

---

## 04. 浮岛等距体素城堡世界（`04_voxel_castle_world.html` · 33 KB）

- `26×26` 浮岛地形扩展至 **5,248 体素**：锥形悬空岩底、青色发光水晶矿脉、垂挂藤蔓、动态瀑布与水雾
- 修正首轮全部 4 个渲染瑕疵：**按 Painter 顺序局部叠光消除辉光穿墙**、主堡中心对称尖塔、独立 `beginPath` 云朵消除接缝、离屏 `destination-out` 月牙消除光晕挖洞
- 新增东侧草地**旋转木风车**、西侧护城河码头与浮船、庭院集市摊位、巡逻体素小人、**`晨雾 / 正午 / 黄昏 / 月夜`** 四时段（夜晚萤火虫）与 **`晴朗 / 细雨 / 飘雪`** 三天气

![浮岛等距体素城堡世界 Deluxe 录屏](assets/deluxe_04_voxel_castle_world.gif)

- 在线源码：[04_voxel_castle_world.html](04_voxel_castle_world.html) ｜ 高清录屏（12s / 1280×720 / 30fps）：[deluxe_04_voxel_castle_world.mp4](videos/deluxe_04_voxel_castle_world.mp4)
- 关键截图：[正午 SE](screenshots/04_voxel_day_se.png) · [黄昏 SW](screenshots/04_voxel_sunset_sw.png) · [月夜飘雪](screenshots/04_voxel_night_snow.png)
