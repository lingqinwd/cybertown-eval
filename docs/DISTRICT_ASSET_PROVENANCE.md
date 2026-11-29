# 街区场景素材说明

四个新增街区的正式底图采用统一俯视像素风，由专门生图模型生成初稿，再按 Godot 街区尺寸统一适配。生成素材只负责可视化表现，游戏状态和碰撞仍由项目代码控制。

| 文件 | 场景结构 | 运行时碰撞重点 |
|---|---|---|
| `forum_room_gen.png` | 中央喷泉、四个关系亭台、环形石路、花坛与长椅 | 喷泉、亭台、长椅、外墙与底部门廊 |
| `archive_room_gen.png` | 书架墙、档案柜、修复桌、证据展柜、阅读地毯 | 书架、档案柜、修复桌、展柜与外墙 |
| `relay_room_gen.png` | 服务器机柜墙、三联回放屏、控制台、审计圆桌 | 机柜墙、控制台、回放屏、审计桌与外墙 |
| `garden_room_gen.png` | 温室、环形步道、中央水池、树木、花坛、记忆亭 | 温室、水池、树木、记忆亭与外墙 |

素材位于 `godot/assets/districts/`。`tools/build_district_assets.py` 保留程序化回退底图，便于在没有生成素材的环境中复现可运行版本。`godot/scripts/room_district_map.gd` 为每个场景声明独立 `StaticBody2D` 碰撞体，门廊位置与 `ZONES` 中的入口坐标一致。

## 可交互道具层

`godot/assets/props/governance_props.png` 是本项目专门生成的透明像素道具图集，按 4×3 网格裁切为代码评审报告、调试日志、关系设计稿、记忆校正印、档案登记册、证据索引牌、链哈希灯、街区通行证和静默记忆瓶九个独立精灵。`room_district_map.gd` 在运行时将它们作为 `Sprite2D` 子节点挂入 `GovernanceProps`，并与各街区物品坐标、碰撞布局和治理语义绑定。

玩家进入街区后相机切换到室内尺度，其他街区的总览文字和治理面板自动收起。靠近道具按 `E` 调查，调查结果写入当前运行状态并改变道具可见性；走到真实门廊按 `E` 返回中枢。这样底图、角色、道具、碰撞和叙事状态形成可验证的运行闭环，而不是只展示一张背景图。

素材制作参考了 GodotLab 的 2D 相机、精灵动画和 TileMap 工作流，最终运行素材保持本项目统一的俯视像素风。外部教程只用于工程方法参考，正式素材均保存在仓库内并在本文件中登记来源。

参考入口：[GodotLab 首页](https://godotlab.org/)、[GodotLab 素材库](https://godotlab.org/assets)、[GodotLab 2D 教程目录](https://godotlab.org/tutorials)。

验收方式如下。

```powershell
E:\Software\Godot\Godot-4.5.2\Godot_v4.5.2-stable_win64_console.exe --headless --path godot --script res://tests/navigation_map_check.gd
```

测试会检查五个街区、中央道路、数字跳转、门廊入口、墙体碰撞、独立道具精灵和街区交互状态。
