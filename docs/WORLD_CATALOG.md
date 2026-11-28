# 晨雾镇世界目录

`data/town_manifest.json` 是客户端展示和后端治理共同使用的只读世界目录。它把地图、街区、地标、道具和角色视觉元数据从 Godot 场景脚本中抽离，使新增内容可以先经过结构检查，再进入叙事运行。

## 目录内容

- 四个街区：协作实验室、关系广场、记忆档案馆、证据回放台。
- 四个可交互道具：任务公告板、关系信标、记忆档案架、证据回放台。
- 四类权威物品：代码评审报告、调试日志、设计稿、证据索引牌。
- 三个角色 profile：builder、orchestrator、archivist。角色视觉标签与后端 NPC 设定分开保存。

## 治理绑定

后端 `GET /world/catalog` 返回目录和 `catalog_hash`。`GET /governance/status` 同时返回 `schema_version`、`town_id` 和同一摘要，报告可以据此确认实验使用的是哪一版地图与角色定义。`GET /world/items` 将目录中的展示名与权威世界状态中的数量合并，数量仍只能通过动作白名单改变。

## 扩展约束

新增街区或道具时必须保持唯一 `id`、补齐用途说明，并运行：

```bash
python -m json.tool data/town_manifest.json >/dev/null
python -m unittest discover -s tests -p "test_*.py"
```

目录只描述世界语义和展示元数据，不把模型输出写回文件。模型提议仍需经过 `actions.py`，关系与记忆变化仍需进入证据链。
