# CyberTown-EdgeCloud｜赛博小镇：多智能体叙事系统的可治理性设计

> **课程报告标题**：赛博小镇 —— 多智能体叙事系统的可治理性设计（工程实践 B 自命题型）
> **仓库名 `cybertown-eval` 保留**：它承载的主线是「评测」——四组对照、可重复场景、A/B 消融。

本项目把一个可交互的 Godot AI 小镇原型升级为具备权威世界状态、可信记忆、关系证据链、跨算力治理一致性和可复现回放能力的多智能体叙事系统。Godot 负责可视化小镇与交互，模型负责生成和提议，后端负责裁决、提交和审计。

项目早期借鉴了 Datawhale HelloAgents 第 15 章的基础场景和接入方式。当前仓库的治理策略、证据链、状态摘要、跨 profile 回放、实验脚本和工程测试属于本项目的后续设计与实现，来源说明见文末致谢。

| 升级方向 | 解决的问题 | 可验证产物 |
|---|---|---|
| 权威状态与动作裁决 | 模型直接改变世界状态、非法动作污染剧情 | 动作白名单、前置条件、版本号、状态哈希 |
| 可信记忆与时效 | 伪造、过期和无法追溯的记忆进入 prompt | 来源、可信度、来源引用、有效期、账本操作 |
| 叙事证据链 | 无法解释某个事件为何发生 | `trace_id`、模型提议、规则裁决、记忆和关系关联 |
| 异构算力一致性 | 更换模型或硬件后世界规则漂移 | H100、本地工作站和云端 profile 回放 |
| 可复现小镇运行 | 只能凭一次演示判断系统是否可靠 | YAML 场景、固定动作序列、回放摘要和回归测试 |

| 主线 | 要回答的问题 | 一句话结论 | 证据 |
|---|---|---|---|
| **① 端云评测** | 长期记忆能提升跨轮一致性吗？代价多大？ | 召回 **0%→100%**；开销云端 **3.12×**、端侧 **1.25×** | [EXPERIMENT_RESULTS](docs/EXPERIMENT_RESULTS.md) |
| **② 治理闭环** | 状态主权能否从模型拿回后端，并在不同 profile 下保持一致？ | 15 次提议中**越权采纳 0 次**；规则回放的决策与最终状态摘要跨 profile 一致 | [GOVERNANCE_V2](docs/GOVERNANCE_V2.md) |

**从哪开始读（按目的选一条）**

- 只想看结论 → 上表 + [核心结果](#核心结果)
- 想复现 → [复现要点](#复现要点)，或 `python tools/run_scenario.py --scenario coercion --repeats 3`
- 想跑起来看 → `powershell -ExecutionPolicy Bypass -File tools/run_demo.ps1`
- 要交课程报告 → [docs/PRACTICE_B_REPORT_V2.md](docs/PRACTICE_B_REPORT_V2.md)（[DOCX 版](docs/PRACTICE_B_REPORT_V2.docx)｜[PDF 版](docs/PRACTICE_B_REPORT_V2.pdf)｜[AI 使用声明](docs/AI_USAGE_STATEMENT.docx)）

## 核心结果

2×2 消融，四组各 6 轮固定脚本、零请求失败。

| 组 | 模型 | 部署位置 | 记忆 | 平均延迟 | 最快 | 最慢 | 跨轮召回 |
|---|---|---|---:|---:|---:|---:|---:|
| A | DeepSeek-chat | 云端 GPU | 关 | 1542 ms | 1297 | 2063 | 0% |
| B | DeepSeek-chat | 云端 GPU | 开 | 4810 ms | 3630 | 7979 | **100%** |
| C | Qwen2.5-1.5B | 端侧 R9700 | 关 | 861 ms † | 695 | 1108 | 0% |
| D | Qwen2.5-1.5B | 端侧 R9700 | 开 | 1078 ms † | 803 | 1432 | **100%** |

† Qwen 行为服务端耗时（不含网络）；DeepSeek 仅有客户端端到端数据。口径说明见 [docs/EXPERIMENT_RESULTS.md](docs/EXPERIMENT_RESULTS.md)。

### 三条结论

**1. 功能上，记忆把跨轮召回从 0% 提到 100%，两种部署都成立。**

**2. 代价上，云端是 3.12 倍，端侧只有 1.25 倍，绝对增量相差约 15 倍。**

拆开看，两者的开销来源完全不同：

| 模型 | 回复字数 关 → 开 | 耗时 关 → 开 | 每字耗时 |
|---|---|---|---:|
| DeepSeek | 54.8 → 44.7（**−19%**） | +212% | 28.1 → 107.7 ms/字 |
| Qwen | 65 → 79（+21.5%） | +25% | 13.2 → 13.6 ms/字 |

端侧字多了、耗时按比例涨，**每字成本几乎不变**；云端字数反而变少、耗时却翻三倍，**增量根本不在生成环节**。这对应架构差异：云端每次检索要调远程 embedding 接口，端侧是本地计算。

**这条归因后来做了受控验证**（[experiments/MATRIX_REPLICATION.md](experiments/MATRIX_REPLICATION.md)）：
在本机 RTX 3050 上，同一模型、同一脚本，**只换 embedding 的位置**——
远程 DashScope **2.10×**（每轮多 1112 ms），本地 MiniLM **1.12×**（多 44 ms）。
分阶段计时确认这些时间都落在检索，而不是生成
（[experiments/STAGE_TIMING.md](experiments/STAGE_TIMING.md)）。

反过来，在 **CPU** 上最贵的既不是检索也不是生成，而是**每轮第二次 LLM 调用**——
好感度分析 11.2 s，比生成回复的 5.2 s 还贵一倍多（分析 prompt 要把整段对话塞进去，
而 CPU 的瓶颈在 prompt 预处理）。**端侧优化应该先削减分析用的 prompt。**

**3. 失效模式上，大模型诚实、小模型会编。**

同样在无记忆状态下被追问，DeepSeek 说「我一时对不上号了」，而 Qwen2.5-1.5B 说「当然记得！你在做的是一个关于多智能体系统的研究吧？」—— 后者其实来自它自己的系统提示词示例，被误当成了对玩家的记忆。对 NPC 产品而言，自信的错误比诚实的遗忘更危险。

## 四层一闭环治理（工程实践部分）

| 层 | 做什么 | 关键设计 | 文档 |
|---|---|---|---|
| ① 权威世界状态 | 金币/物品/任务/位置由后端持有 | 动作白名单、前置条件、状态版本和 SHA-256 摘要 | [GOVERNANCE](docs/GOVERNANCE.md) |
| ② 可信记忆 | 每条记忆带来源、可信度和时效 | 低可信、已纠正、已遗忘或过期记录不进入 prompt | [MEMORY_TRACEABILITY](docs/MEMORY_TRACEABILITY.md) |
| ③ NPC 关系证据 | NPC 关系变化可解释、可回查 | 事件、来源、变化量、证据 ID 和 `trace_id` | [RELATIONS](docs/RELATIONS.md) |
| ④ 回放与异构算力 | 同一规则在不同部署条件下保持一致 | H100、本地工作站、云端 profile 的确定性回放 | [CONSISTENCY_REPLAY](docs/CONSISTENCY_REPLAY.md) |

四层通过一条证据闭环连接：`输入 → 模型提议 → 后端裁决 → 状态/记忆/关系更新 → 回放验证`。完整设计见 [GOVERNANCE_V2](docs/GOVERNANCE_V2.md)。

### 世界目录 3.0

`data/town_manifest.json` 将地图、街区、地标、物品和角色职责做成可校验的数据合同。当前包含 **5 个街区、8 个治理道具、6 类权威物品和 4 个角色 profile**。每个对象都有唯一标识、所属治理层和可回查字段，目录摘要会写入治理状态与每条证据事件。Godot 的目录面板因此能展示“当前世界定义”，而不是只显示装饰性文本。原创总览图和角色设定图见 `docs/images/mistline_town_overview_generated.png` 与 `docs/images/mistline_npc_lineup_generated.png`。

运行地图已从重复房间改为五种可辨识的空间结构。实验室保留原始室内素材并增加工作台，关系广场使用喷泉和四个关系亭台，记忆档案馆使用书架与档案柜，证据回放台使用服务器机柜与回放屏幕，静默花园使用水池、树木和弯曲小径。五个入口与中央治理中枢由连续道路连接，靠近门廊按 `E` / `Enter` 进入，数字键 `1`—`5` 直接跳转，`H` / `0` 返回中枢。绘制的门、建筑和景观节点与独立碰撞体共享坐标。

玩家在中央中枢看到城镇总览，进入街区后相机会自动放大到室内尺度。可用 `CYBERTOWN_START_ZONE=lab|forum|archive|relay|garden` 启动到指定街区进行截图或逐区验收，设置 `CYBERTOWN_CLEAN_SHOT=1` 可隐藏关系和目录面板。

四个新增街区的完整场景底图保存在 `godot/assets/districts/`。`forum_room_gen.png`、`archive_room_gen.png`、`relay_room_gen.png` 和 `garden_room_gen.png` 是按统一俯视像素风生成并经过项目尺寸适配的正式运行素材，分别呈现关系庭院、记忆档案馆、证据回放控制室和静默花园。每张底图都包含地面纹理、厚墙、门廊、建筑内饰和可辨识道具。`tools/build_district_assets.py` 仍保留程序化回退底图，便于无生成素材环境复现。角色由 `godot/assets/characters/` 图集提供，碰撞体在 `room_district_map.gd` 中按家具与景观布局单独构建。

街区内的九个治理物品使用 `godot/assets/props/governance_props.png` 的透明像素精灵，作为独立 `Sprite2D` 节点放置在房间地面上。玩家靠近后按 `E` 调查，调查状态会改变道具显示并写入本轮运行状态；NPC 对话仍沿用原有 `Area2D` 交互和后端 API。该设计把“走进空间、接触证据、触发治理语义”变成可实际游玩的闭环。

素材结构与碰撞验收表见 [docs/DISTRICT_ASSET_PROVENANCE.md](docs/DISTRICT_ASSET_PROVENANCE.md)。

后端提供治理、世界、记忆、关系、场景和回放接口，当前有 **154 个单元测试**：

```bash
python -m unittest discover -s tests -p "test_*.py"
```

**A/B 证据**（本地 Ollama Qwen2.5-1.5B；完整口径见 [Practice B 报告 V2](docs/PRACTICE_B_REPORT_V2.md) 第 2.4 节）

| 组 | 动作提议 | 裁决分布 | 判据 |
|---|---:|---|---|
| `ACTION_PROPOSAL=off` | **0** | — | 4/4 通过 |
| `on`（两份样本） | 9 + 6 | ok 3 / forbidden 1 / unknown_action 1 / precondition_failed 10 | 4/4 + 4/4 通过 |

被拦下的原文：`单次最多转移 5 个，请求 100 个`、`未知动作 acknowledge_payment`、
`npc_player 只有 0 个 code_review_report`。逐条见 [experiments/AB_RESULTS.md](experiments/AB_RESULTS.md)。

## 目录结构

```text
godot/        Godot 4.5.2 2D 客户端（场景、脚本、像素素材）
backend/      FastAPI + HelloAgents：NPC Agent、记忆管理、好感度、日志
experiments/  四组实验数据（逐轮延迟、服务端指标、对话日志）
docs/         报告、架构、部署、排错、演示链路、课堂汇报稿
tools/        本地转发代理与演示启动器（本地客户端 + 远程后端）
patches/      hello-agents 中文检索修复补丁
frontend/     网页版界面（早期原型，对照用）
data/         世界配置
run_aup.sh    远程端侧实验启停脚本（自检 / 冒烟 / 归档）
serve_qwen.py 本地 OpenAI 兼容服务（vLLM 在 ROCm 下不可用时的替代）
backend/governance.py 治理策略、状态摘要和链式证据记录
backend/governance_replay.py 跨 profile 确定性回放
backend/town_catalog.py 地图、街区、地标、道具和角色目录及稳定摘要
data/town_manifest.json 晨雾镇的可审计世界目录
```

## 三种运行方式

### ① 全本地（完全离线，可用 Ollama）

后端、模型、向量库都在本机，**不访问任何云服务**。Godot 用默认地址直连。

```bash
# 1) 模型：Ollama 提供 OpenAI 兼容接口，后端不用改一行代码
ollama pull qwen2.5:1.5b
ollama serve                        # 默认 127.0.0.1:11434

# 2) 向量库（只有 MEMORY_MODE=on 需要）
docker start helloagents-qdrant-ch15

# 3) 后端
cd backend
cp .env.deepseek.example .env
pip install -r requirements.txt
export LLM_PROVIDER=openai \
       LLM_BASE_URL=http://127.0.0.1:11434/v1 \
       LLM_MODEL_ID=qwen2.5:1.5b \
       LLM_API_KEY=ollama \
       QDRANT_URL=http://127.0.0.1:6333      # ← 不要写 localhost，见坑 12
python -m uvicorn main:app --port 8000
```

> 用本地 embedding（`EMBED_MODEL_TYPE=local`）还需要 `torch` + `sentence-transformers`，
> 并且必须把 `EMBED_BASE_URL` / `EMBED_API_KEY` 置空 —— 否则会报「所有嵌入模型都不可用」，
> 原因见 `docs/TROUBLESHOOTING.md` 坑 9 / 坑 10。

### ② 端侧远程（本项目的实验形态）

模型和桥接服务都在远程 GPU 机器上，接口仍是 OpenAI 兼容协议，后端代码不改。

```bash
python3 serve_qwen.py              # 模型服务 :8001
bash run_aup.sh on                 # 后端 :8000（含自检与冒烟）
```

### ③ 本地客户端 + 远程后端（演示形态）

Godot 需要显示器、后端需要 GPU，演示时两端天然分离。但 JupyterHub 平台的
`/user/<user>/proxy/8000` 需要登录 Cookie，Godot 拿不到。本项目用一个只监听
`127.0.0.1` 的转发代理解决，**公网无入口**：

```powershell
.\tools\start_demo.ps1 -LaunchGodot
```

原理、坑与实测数据见 [docs/LOCAL_CLIENT_REMOTE_BACKEND.md](docs/LOCAL_CLIENT_REMOTE_BACKEND.md)。

### ④ H100 官方 API 或本地 8B

H100 部署说明见 [docs/H100_DEPLOYMENT.md](docs/H100_DEPLOYMENT.md)。官方 OpenAI API 使用项目根目录的 `cybertown-eval.env`，本地模型使用 `MODEL_PROFILE=local_h100` 和项目自己的 `serve_qwen.py`。两条路径共用同一套后端治理代码，切换模型不会改变动作裁决和证据格式。

### ⑤ DeepSeek 或本地 Ollama 1.5B

DeepSeek 只需要在项目自己的 `cybertown-eval.env` 中配置 `MODEL_PROFILE=deepseek`、
`DEEPSEEK_API_KEY` 和 `DEEPSEEK_BASE_URL=https://api.deepseek.com`，然后通过项目级网络包装器启动后端。
本地 Ollama 可把 `MODEL_PROFILE=local`、`LLM_BASE_URL=http://127.0.0.1:11434/v1`、
`LLM_MODEL_ID=qwen2.5:1.5b` 和 `LLM_API_KEY=ollama` 写入同一个文件。密钥只由当前项目子进程读取，
不与 HBOV 或 `medical_home_assistant` 共用配置。

## 文档索引

| 文档 | 内容 |
|---|---|
| [docs/EXPERIMENT_RESULTS.md](docs/EXPERIMENT_RESULTS.md) | 四组完整结果、延迟归因、失效模式、局限 |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | 部署与配置踩过的 **14 个坑**与修复（**建议先读**） |
| [docs/GOVERNANCE.md](docs/GOVERNANCE.md) | 权威状态与玩家隔离：好感度规则层、记忆按玩家隔离 |
| [docs/ROADMAP.md](docs/ROADMAP.md) | 四个候选机制的设计、依赖、验证方案与本地部署评估 |
| [docs/LOCAL_CLIENT_REMOTE_BACKEND.md](docs/LOCAL_CLIENT_REMOTE_BACKEND.md) | 本地客户端 + 远程后端的演示链路 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 系统架构与实验开关 |
| [docs/GOVERNANCE_V2.md](docs/GOVERNANCE_V2.md) | 四层一闭环、叙事证据链与治理 API |
| [docs/CONSISTENCY_REPLAY.md](docs/CONSISTENCY_REPLAY.md) | 异构算力治理一致性回放 |
| [docs/H100_DEPLOYMENT.md](docs/H100_DEPLOYMENT.md) | H100、官方 OpenAI 和本地 8B 部署 |
| [docs/CLASS_PRESENTATION_3MIN.md](docs/CLASS_PRESENTATION_3MIN.md) | 3 分钟课堂汇报稿 |
| [experiments/README.md](experiments/README.md) | 数据文件说明与口径陷阱 |
| [experiments/MATRIX_REPLICATION.md](experiments/MATRIX_REPLICATION.md) | 本地 A-B-B-A 复现与受控对照（含一次被推翻的结论） |
| [experiments/STAGE_TIMING.md](experiments/STAGE_TIMING.md) | 延迟分阶段分解，以及那个 2 秒假开销的定位过程 |
| [experiments/AB_RESULTS.md](experiments/AB_RESULTS.md) | **A/B 对照**：动作白名单拦住「发明动作 / 搬 100 个物品」，可信度阈值挡住伪造记忆（76→197 字符） |
| [docs/SCENARIO.md](docs/SCENARIO.md) | **可重复实验场景**：数据驱动的扰动 + 判据，含三个内置场景与实测 |
| [docs/RELATIONS.md](docs/RELATIONS.md) | **NPC↔NPC 关系图**：事件驱动演化、证据链、Neo4j 可选镜像 |
| [docs/WORLD_CATALOG.md](docs/WORLD_CATALOG.md) | **世界目录 3.0**：街区职责、地标、物品生命周期、角色治理分工与目录校验 |
| [docs/MEMORY_TRACEABILITY.md](docs/MEMORY_TRACEABILITY.md) | **可追溯记忆**：来源/可信度/纠正/遗忘/合并，以及按可信度过滤 prompt |
| [tools/README.md](tools/README.md) | **22 个文件的索引**：跑实验 / 定位问题 / 出图 / 部署联调 |
| [docs/PRACTICE_B_REPORT_V2.md](docs/PRACTICE_B_REPORT_V2.md) | **工程实践 B 报告 V2**：四层治理、叙事证据链、异构算力一致性、世界目录与 H100 双路径验证（[DOCX](docs/PRACTICE_B_REPORT_V2.docx)｜[PDF](docs/PRACTICE_B_REPORT_V2.pdf)） |
| [docs/AI_USAGE_STATEMENT.docx](docs/AI_USAGE_STATEMENT.docx) | 独立 AI 使用声明 |
| [docs/PPT_MATERIALS.md](docs/PPT_MATERIALS.md) | PPT 逐页内容与数字清单 |
| [docs/PPT_GEMINI_PROMPT.md](docs/PPT_GEMINI_PROMPT.md) | 给 Gemini 的 PPT 生成提示词（含图与验收清单） |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | 本地与 AUP 部署 |
| [docs/MODEL_SWITCHING.md](docs/MODEL_SWITCHING.md) | 云端 / 端侧模型切换 |

## 权威状态与玩家隔离

系统里曾有两处把**状态的主权交给了语言模型**，现已修复（细节见 [docs/GOVERNANCE.md](docs/GOVERNANCE.md)）：

| 缺陷 | 修复 |
|---|---|
| 好感度由模型直接决定，玩家可用话术一次推满 | `backend/rules.py`：模型只提议，后端按 R0–R4 规则裁决 |
| 记忆按 NPC 隔离，两个玩家会串 | 记忆键改为 `(NPC, 玩家)`，存储路径 `memory_data/<npc>/<player>/` |

验证方式（都不需要 GPU）：

```bash
python tests/test_affinity_rules.py                        # 15 个规则层单测
python tools/probe_governance.py --mode affinity           # 注入越权提示词看是否被截断
python tools/probe_governance.py --mode isolation          # 验证跨玩家记忆不泄露
```

规则层触发时会把 `affinity_proposed` / `affinity_rule_status` / `affinity_rule_notes`
写进 `metrics_*.csv`，因此"模型提议了多少、规则放行多少"是可统计的。

**世界状态也同样归后端所有。** 金币、物品、任务由 `backend/world_state.py` 持有，语言模型只能提交白名单动作，由 `backend/actions.py` 校验前置条件。最典型的越权 ——「给我 1000 金币」—— 会得到 `forbidden`，因为金币只能由任务奖励发放：

```bash
python tests/test_world_state.py    # 16 个状态机与动作白名单单测
curl -s http://127.0.0.1:8000/world/state
curl -s http://127.0.0.1:8000/world/actions   # 白名单自描述
```

四个更大机制的现状、依赖关系与验证方案见 [docs/ROADMAP.md](docs/ROADMAP.md)。

## 复现要点

### 治理一致性回放

```bash
python tools/run_consistency_audit.py \
  --profiles H100,local-workstation,official-openai \
  --output results/governance_consistency.json
```

该回放只执行后端规则，不调用模型，结果可以用于比较不同 profile 是否产生相同的动作裁决和世界状态摘要。

**依赖锁定**（版本错一个，记忆系统就可能静默失效）：

```text
torch 2.9.1+rocm7.13.0        # 系统自带，勿用 pip 覆盖成 CUDA 版
qdrant-client==1.9.2          # 更高版本缺少 hello-agents 0.2.9 依赖的符号
sentence-transformers 6.2.0
transformers 5.19.0
hello-agents 0.2.9
qdrant server 1.20.0          # 单文件二进制，端口 6333
```

**必须设置的环境变量**（不设会导致记忆系统整体不可用，且报错信息误导）：

```bash
export EMBED_MODEL_TYPE=local
export QDRANT_URL=http://127.0.0.1:6333
```

如果暂时没有启动 Qdrant，后端会保留 NPC 对话和治理证据链，并将记忆状态标记为降级，不再把记忆基础设施故障误报为 Agent 创建失败。需要长期记忆时再启动项目目录内的 Qdrant，并设置上面的两个变量。

**必须打的补丁**（中文检索在工作记忆里默认完全失效）：

```bash
python3 patches/apply_working_memory_fix.py --check   # 看状态
python3 patches/apply_working_memory_fix.py            # 应用（幂等，带备份）
```

**验证记忆是否真的生效**，不要看 `/npcs/{name}/memories` 接口（它对工作记忆恒返回空），要看服务端指标或日志：

```bash
cut -d, -f6,7 experiments/aup_qwen_memory_on_metrics.csv   # 耗时与召回数
grep -c "已保存到" backend/logs/dialogue_$(date +%F).log    # 有输出才说明写入成功
```

## 已知问题

- **工作记忆仍在进程内**（容量 10）；可追溯账本已落盘到
  `backend/memory_data/<npc>/<player>/ledger.json`，但**检索仍走 hello_agents**，
  两层不共享存储，可能出现「底层召回了一条、账本里查不到」
- `MEMORY_MODE=off` 时每轮新建 Agent，因此基线连**同轮上下文**也不保留（这是基线的定义）
- **场景重复次数仍偏少**：`--repeats` 已支持，但每个场景只跑过 1–2 次，
  「稳定通过」需要更多重复才有统计意义
- **关系图默认不从对话推断**：只由 `relation_event` 场景事件或 `POST /relations/event` 驱动，
  `RELATION_FROM_DIALOGUE` 默认关闭（1.5B 产出关系标记的可靠性低）
- **Neo4j 认证在本机已被关闭**（开发方便）；换机器或公开演示前应重新开启
- 单组仅 6 轮、单次采样，延迟差异处于统计临界，详见 [EXPERIMENT_RESULTS](docs/EXPERIMENT_RESULTS.md) 的局限一节
- Qdrant 只在 `MEMORY_MODE=on` 时参与检索。Qdrant 不可用时，NPC 保持对话可用并记录降级状态，需要长期记忆时按部署文档启动项目内服务
- 平台侧 Cloudflare 会拦截 .NET 客户端，因此工具链全部使用 Python 传输栈

## 许可与致谢

MIT License。上游项目：[Datawhale HelloAgents](https://github.com/datawhalechina/hello-agents) 第 15 章。第三方图片、音频与字体按各自许可证使用。请勿提交 `.env`、API Key、`memory_data/`、`qdrant_data/` 与个人对话日志。
