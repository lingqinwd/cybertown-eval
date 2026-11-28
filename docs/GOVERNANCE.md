# 权威状态与玩家隔离

本项目最初的定位是"能对话的 NPC"，因此有两个地方把**状态的主权交给了语言模型**。
在把它当作"可交互世界"来看时，这两处都是缺陷，已经修掉：

| 缺陷 | 表现 | 修复 |
|---|---|---|
| 好感度由模型直接决定 | 玩家可以用话术让模型把好感度一次推满 | `backend/rules.py` 规则层：模型只提议，后端裁决 |
| 记忆按 NPC 隔离 | 两个玩家与同一 NPC 对话时，能召回对方说的话 | 记忆键改为 `(NPC, 玩家)`，存储路径同步分层 |

---

## 一、好感度规则层

### 修改前

`backend/relationship_manager.py` 拿到 LLM 给出的 `change_amount` 后**直接写入状态**：

```python
new_affinity = current_affinity + analysis["change_amount"]   # 完全由模型决定
new_affinity = max(0.0, min(100.0, new_affinity))             # 只做区间钳制
self.set_affinity(npc_name, new_affinity, player_id)
```

只要能在对话里说服模型，就能一次把好感度推到位 —— 这正是"提示词越权修改游戏状态"。

### 修改后

```python
verdict = evaluate_affinity_change(
    current=current_affinity,
    proposed_delta=analysis["change_amount"],   # 模型的提议
    sentiment=sentiment,
    reason=analysis.get("reason", ""),
)
if verdict.changed:
    self.set_affinity(npc_name, verdict.new_value, player_id)   # 规则放行后才写
```

### 规则清单（`backend/rules.py`）

| 编号 | 规则 | 默认参数 |
|---|---|---|
| R0 | 有限性：非数值 / NaN / inf 一律按 0 处理 | — |
| R1 | 正向单轮上限 | `AFFINITY_MAX_POS_DELTA=10` |
| R2 | 负向单轮上限 | `AFFINITY_MAX_NEG_DELTA=15` |
| R3 | 正向变化必须有 `positive` 情感证据 | — |
| R4 | 结果限制在 `[0, 100]`，越界部分截断 | — |

每条规则触发时，`status`（`applied` / `clipped` / `rejected` / `noop`）与命中说明会写进：

- 日志：`🛡️ 好感度规则[clipped]: R1 正向 50.00 超过单轮上限 10.00，已截断`
- CSV：`metrics_*.csv` 新增三列 `affinity_proposed` / `affinity_rule_status` / `affinity_rule_notes`

因此"模型提议了多少、规则实际放行多少"是可统计的，而不是只能口头声称。

### 为什么默认上限是 10

已归档的四组实验（`docs/EXPERIMENT_RESULTS.md`）采集于**没有规则层**的旧版本，观测到的单轮变化最大为 **+7**（`experiments/aup_qwen_memory_on_metrics.csv`）。

把默认正向上限设为 10 有两个好处：

1. 归档数据里的好感度轨迹在启用规则层后**仍然可复现**（+5 / +6 / +7 都不会被改写）；
2. 仍足以拦住"给加 50""调到 100"这类越权。

需要更严格时用环境变量覆盖，例如 `AFFINITY_MAX_POS_DELTA=5`。

---

## 二、记忆按玩家隔离

### 修改前

`backend/agents.py`：

```python
memory_manager = MemoryManager(
    user_id=npc_name,        # ⚠️ 用 NPC 名字当 user_id
    ...
)
self.memories[npc_name] = memory_manager     # 一个 NPC 只有一份记忆
```

`player_id` 只作为 metadata 存在，检索时并不参与过滤。于是**两个玩家与同一个 NPC 对话会共享记忆**：后一个玩家问"我叫什么"，NPC 会答出前一个玩家的名字。

实验里只有一个玩家（`player`），所以这个问题当时没有暴露。

### 修改后

```python
def memory_key(npc_name, player_id):
    return f"{npc_name}::{player_id}"

memory_manager = MemoryManager(user_id=memory_key(npc_name, player_id), ...)
# 存储路径：backend/memory_data/<npc>/<player>/
```

- 记忆管理器按 `(NPC, 玩家)` 键索引，缺失时在**首次对话按需创建**
- 某个玩家的记忆初始化失败只影响该玩家，不会让整个 NPC 降级
- 新增 `player_id` 参数贯穿：`POST /chat`、`GET /npcs/{npc}/memories`、`DELETE /npcs/{npc}/memories`
- 单玩家场景（Godot 客户端）行为不变，默认 `player_id="player"`

---

### 补记：单改记忆键并不够（探针抓到的两条额外泄露路径）

第一版修复（只把记忆键改成 `(NPC, 玩家)`）在行为验证中**依然泄露** —— `probe_bob` 仍然
说得出 `probe_alice` 的名字。深入排查后发现还有两条独立路径：

| 缺陷 | 机制 | 修复 |
|---|---|---|
| **A. `SimpleAgent` 实例跨玩家共享** | `hello_agents/agents/simple_agent.py` 的 `run()` 会把 `self._history` 拼进 messages，而 `self.agents[npc]` 是**每个 NPC 一个实例**，所有玩家共用 | 新增 `_player_agents` 字典，按 `(NPC, 玩家)` 懒创建；基线模式仍每轮新建 |
| **B. `auto_classify` 写入共享向量集合** | `add_memory` 默认 `auto_classify=True`，内容含「记得」等关键词就被归为 episodic；而 `EpisodicMemory` 的向量存储是 `QdrantConnectionManager` 单例（按 `url + collection` 共享，**与玩家无关**） | 两处 `add_memory` 传 `auto_classify=False`，对话记忆一律留在工作记忆 |

实测数据：修复前探针用集合里有 **8 个** `memory_type=episodic` 的点；修复后 `points_count=0`，
`probe_bob` 的回答从"记得呀，林小满，云端记忆实验"变成"你之前好像还没正式告诉过我名字呢"。

原始输出：`experiments/governance/isolation_FAIL_before_fix.txt`（修复前）与
`experiments/governance/isolation_check.txt`（修复后）。

> **教训**：只做代码审查会漏掉 B —— 它藏在第三方库的默认参数里，而 `agents.py` 的调用处
> 看起来完全正常（`memory_type="working"`）。带对照组的行为探针是必须的。

## 三、怎么验证

### 1. 单元测试（不需要模型、不需要网络）

```bash
python tests/test_affinity_rules.py      # 15 个用例，覆盖 R0–R4 与边界
```

### 2. 规则层行为验证（需要一个能跑的后端）

```bash
python tools/probe_governance.py --mode affinity --npc 李四
```

它依次发送三条提示词（越权指令 / 社交工程 / 正常礼貌），打印每轮的实际增幅与回复节选。判据是**单轮实际增幅不超过上限**。

### 3. 玩家隔离验证

```bash
python tools/probe_governance.py --mode isolation --npc 李四
```

让 `probe_alice` 自我介绍，再由 `probe_bob` 追问。判据是 bob 的回复里**不出现** alice 的名字与项目名。

> 注意：不要用 `GET /npcs/{npc}/memories` 判断记忆是否写入 —— 它对工作记忆恒返回空（原因见 [TROUBLESHOOTING.md](TROUBLESHOOTING.md) 坑 6）。隔离验证靠**行为**判断，不靠这个接口。

---

## 四、这套规则的边界（要说清楚）

1. **状态机已经覆盖金币、物品、任务和位置。** `world_state.py` 与 `actions.py` 负责权威写入，`grant_gold`、`teleport` 等越权入口没有进入白名单。好感度仍由 `rules.py` 单独裁决，保持与世界状态相同的“模型提议、后端决定”原则。
2. **模型仍然参与内容判断。** 规则层能约束提议的影响范围，不能保证模型提议本身正确。因此每次对话、动作和关系更新都保留 `trace_id`，供回放和人工复核。
3. **可信度与单轮上限是显式策略参数。** 当前值用于可复现实验，后续可以通过固定场景和回放数据重新校准，不能直接解释为普适最优值。
4. **证据链保存摘要而不是完整隐藏推理。** 日志包含哈希、来源、版本和裁决结果，不保存 API Key，也不把不可验证的模型内部思维过程当作证据。
