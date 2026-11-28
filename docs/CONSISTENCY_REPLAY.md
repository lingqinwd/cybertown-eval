# 异构算力治理一致性回放

## 运行

在仓库根目录执行：

```bash
python tools/run_consistency_audit.py \
  --profiles H100,local-workstation,official-openai \
  --output results/governance_consistency.json
```

回放不调用大模型，只运行权威状态和动作裁决。结果中的 `governance_consistent=true` 需要同时满足：

1. 每个 profile 的动作裁决序列一致。
2. 每个 profile 的最终状态摘要一致。
3. 允许动作的效果列表一致。
4. 越权动作的拒绝代码一致。
5. 每个 profile 使用同一个 `catalog_hash`，确认回放绑定到同一版世界定义。

## 目前的默认序列

默认序列包含接取任务、转移物品、完成任务和直接发放金币四步，覆盖合法提交、资源转移、任务奖励和越权请求。最后一步应返回 `forbidden`，且不能改变状态摘要。

## 线上回放接口

```bash
curl -s http://127.0.0.1:8000/governance/status

curl -s -X POST http://127.0.0.1:8000/governance/replay \
  -H 'Content-Type: application/json' \
  -d '{"profiles":["H100","local-workstation","official-openai"]}'
```

自定义动作序列示例：

```json
{
  "profiles": ["H100", "local-workstation"],
  "actions": [
    {"actor": "player", "action": "accept_quest", "args": {"quest_id": "q_review"}},
    {"actor": "player", "action": "grant_gold", "args": {"amount": 1000}}
  ]
}
```

## 解释

H100、个人工作站和官方 OpenAI 只代表不同的生成或部署条件。治理一致性比较的是后端裁决，不要求模型输出逐字相同。模型输出、动作裁决、状态版本和证据事件仍可通过同一 `trace_id` 关联。

回放结果的 `comparisons` 还会返回 `catalog_hash` 和 `same_catalog_as_baseline`。这一步把“同一动作序列”进一步收紧为“同一动作序列 + 同一地图、角色和物品目录”。

