# 晨雾镇世界目录

`data/town_manifest.json` 是客户端展示、内容扩展和后端治理共同使用的只读世界目录。当前目录合同为 `schema_version=3.0`，包含 5 个街区、8 个治理道具、6 类权威物品和 4 个角色 profile。

## 内容与治理职责

| 世界对象 | 当前设计 | 对应治理价值 |
|---|---|---|
| 街区 | 协作实验室、关系广场、记忆档案馆、证据回放台、静默花园 | 每个空间绑定一个治理层或低资源降级场景 |
| 地标 | 任务公告板、构建工作台、关系信标、记忆校正桌、证据回放台、链哈希灯等 | 把动作、记忆、关系、回放和降级状态变成可见交互对象 |
| 物品 | 代码评审报告、调试日志、设计稿、证据索引牌、记忆校正印、街区通行证 | 记录来源、生命周期、是否可交易和堆叠上限 |
| 角色 | builder、orchestrator、archivist、auditor | 角色职责分别对应状态、叙事编排、记忆策展和证据审计 |

每个街区还声明 `route_to`、`landmarks` 和 `narrative_hooks`。这使地图扩展形成可验证的数据变更，而不是把更多装饰节点硬编码在 Godot 场景里。赵六负责证据回放，王五从 UI 设计师升级为记忆策展人，角色职责与四层治理形成一一对应。

## 目录合同

后端 `GET /world/catalog` 返回目录、`catalog_hash` 和 `validation`。`GET /governance/status` 同时返回目录摘要和验证结果，证据链的每条事件也记录同一 `catalog_hash`。这样可以回答“这条叙事证据是在什么地图、角色和物品定义下产生的”。

`GET /world/items` 将目录中的展示名、生命周期与当前玩家的权威数量合并。数量仍只能通过 `actions.py` 的白名单动作改变，目录中的 `governance_role` 只负责解释用途，不赋予客户端写状态权限。

## 扩展约束

新增街区、道具、物品或角色时必须保持唯一 `id`，补齐用途和治理层，确保所有 `district` 引用存在，并运行：

```bash
python -m json.tool data/town_manifest.json >/dev/null
python -m unittest discover -s tests -p "test_*.py"
```

目录只描述世界语义和展示元数据，不把模型输出写回文件。模型提议仍需经过 `actions.py`，关系与记忆变化仍需进入证据链。`docs/images/mistline_town_overview_generated.png` 和 `docs/images/mistline_npc_lineup_generated.png` 是使用专门生图模型制作的原创视觉资产，用于报告与演示，不作为权威状态来源。
