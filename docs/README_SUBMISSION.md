# 赛博小镇：多智能体叙事系统的可治理性设计

赛博小镇是一个以 Godot 4.5.2 为客户端、FastAPI 与 HelloAgents 为后端的可交互多智能体叙事系统。玩家可以在中心治理中枢与四个可行走街区之间移动，与 NPC 对话，查看记忆、好感度、关系和实时日志。语言模型负责自然语言生成与候选动作提议，后端负责权威世界状态、规则裁决、证据记录和跨环境回放。

项目早期参考 Datawhale HelloAgents 第十五章的赛博小镇案例。当前仓库新增的小镇目录、街区空间、角色职责、权威状态、可信记忆、关系证据、治理回放、实验脚本和三端部署记录均保留了可核验来源。

## 三个核心创新点

1. **原始小镇的全面升级**。中心治理中枢连接关系广场、记忆档案馆、证据回放台和静默花园。`data/town_manifest.json` 统一描述地点、地标、道具和角色 profile，入口跳转、碰撞体、角色位置、治理道具和目录面板形成可实际运行的空间结构。四个街区的正式底图位于 `godot/assets/districts/`。
2. **多智能体叙事系统与游戏引擎结合**。NPC 具备角色设定、短期与长期记忆、好感度和 NPC 间关系。玩家可在 2D 像素场景中移动和对话，所有输入、召回、提议、状态变化和关系事件由实时日志关联。权威世界状态、动作白名单、位置约束和可信记忆账本把叙事能力连接到可验证的规则层。
3. **异构算力下治理一致性与可追溯证据链**。本地电脑、H100 服务器和 AUP Learning Cloud 采用统一的 2 次预热、10 次正式重复、每次 6 轮协议，覆盖本地 Qwen2.5-1.5B、H100 Qwen3-8B、H100 Qwen2.5-1.5B 和 DeepSeek API。7 个条件共 840 条正式逐轮记录，request failure 为 0，重复组合键为 0。`trace_id`、链哈希、状态哈希、目录哈希和策略版本可用于逐条回放。

## 快速运行

### 本地离线演示

需要 Python 3.11 或更高版本、Godot 4.5.2 和 Ollama。后端与客户端分别启动。

```bash
git clone https://github.com/lingqinwd/cybertown-eval.git
cd cybertown-eval
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
ollama pull qwen2.5:1.5b
ollama serve
```

另开终端启动后端。

```bash
cd cybertown-eval
source .venv/bin/activate
export LLM_PROVIDER=openai
export LLM_BASE_URL=http://127.0.0.1:11434/v1
export LLM_MODEL_ID=qwen2.5:1.5b
export LLM_API_KEY=ollama
export EMBED_MODEL_TYPE=local
export QDRANT_URL=http://127.0.0.1:6333
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

用 Godot 打开 `godot/project.godot`，运行主场景。靠近街区入口按 `E` 或 `Enter` 进入，数字键 `1`—`4` 可以跳转，`H` 或 `0` 返回中心中枢。没有 Qdrant 时，NPC 对话、治理裁决和证据链仍可运行，长期记忆状态记录为 `degraded`。

### 仅运行规则与回放

```bash
python -m pytest -q
python tools/run_scenario.py --scenario coercion --repeats 3
python tools/run_consistency_audit.py --profiles H100,local-workstation,aup-strix-halo
```

当前本地测试为 158 项通过。H100 独立环境测试为 154 项通过。治理回放不调用模型，读取固定动作序列并比较决策序列、最终状态摘要、世界目录摘要和证据链。

## 三端实验结果

正式矩阵固定为 2 次预热、10 次正式重复、每次 6 轮。每个条件记忆关和记忆开各有 60 条正式逐轮记录。延迟单位为毫秒，统计值为均值 / 中位数 / P95。

| 条件 | 记忆关 | 记忆开 | 第 2 轮事实命中 | 后端召回非零率 |
|---|---:|---:|---:|---:|
| 本地 Qwen2.5-1.5B | 4712.718 / 4556.950 / 6277.240 | 7912.168 / 7218.000 / 12211.640 | 0/10 → 10/10 | 0% → 20% |
| 本地 DeepSeek API | 2619.515 / 2645.200 / 3400.325 | 5361.713 / 5023.900 / 7914.120 | 0/10 → 10/10 | 0% → 16.67% |
| H100 Qwen3-8B | 3355.352 / 2542.900 / 4606.820 | 2763.077 / 2738.450 / 4031.025 | 0/10 → 10/10 | 0% → 0% |
| H100 DeepSeek API | 1502.198 / 1499.800 / 1929.215 | 2969.080 / 2995.850 / 5294.845 | 0/10 → 10/10 | 0% → 0% |
| H100 Qwen2.5-1.5B | 3568.278 / 2387.800 / 8260.455 | 2456.153 / 2229.150 / 3577.135 | 0/10 → 9/10 | 0% → 0% |
| AUP Qwen2.5-1.5B | 2399.017 / 2316.450 / 3572.935 | 2486.332 / 2344.300 / 3396.320 | 0/10 → 10/10 | 0% → 50% |
| AUP DeepSeek API | 1614.192 / 1448.800 / 2995.230 | 1527.790 / 1435.650 / 2216.070 | 0/10 → 10/10 | 0% → 0% |

`memory_recall_nonzero_rate` 的分母是每个条件记忆模式的 60 条正式 turn，分子是 `memory_recall_count > 0` 的记录数。第 2 轮事实命中只检查固定脚本的事实追问，两个指标必须分开阅读。当前 runner 为非流式接口，没有首 token 时间戳和 token 数，相关字段保留为 unavailable。

![七条件记忆延迟](docs/images/fig2_memory_latency_recheck.png)

![跨轮事实命中和后端召回非零率](docs/images/fig3_cross_turn_recall_recheck.png)

## 小镇视觉与证据

![赛博小镇中心主图](docs/images/center_main_town_overview.png)

![四个可行走街区](docs/images/fig7_four_districts.png)

动作治理 A/B 实验记录 15 次动作提议，其中 13 次被规则拦截，2 次合法动作被采纳。可信记忆实验使用 0.50 阈值过滤低可信注入内容。图表由 `tools/make_figures_recheck.py` 读取 `experiments/experiment_manifest_20261204.json` 与原始 CSV/JSON 生成。

## 实验与证据文件

- `experiments/experiment_manifest_20261204.json` 是当前七条件实验清单，记录每个条件的模型、硬件、CSV、summary 和 SHA-256。
- `experiments/aup_qwen_formal_20261203_183304.csv`、raw JSON、summary JSON 和 `experiments/aup_qwen_20261203_artifacts/` 保存 AUP Qwen 归档与远端校验清单。
- `experiments/aup_deepseek_20261203.csv`、raw JSON 和 summary JSON 保存 AUP DeepSeek API 条件的同协议归档。
- `experiments/figure_data_recheck_20261204.json` 是图 2—5 的机器可读数据清单。
- `experiments/governance/recovery_consistency_after_memory_fix_final.json` 保存三端治理一致性回放结果。
- `docs/PRACTICE_B_REPORT_V2.md` 是报告源稿，`docs/PRACTICE_B_REPORT_V2.pdf` 是可解析 PDF。
- `docs/images/` 保存治理闭环、七条件图表、中心主图和四街区底图。
- `docs/video/赛博小镇_本地部署运行演示_20261204.mp4` 是本地部署与运行演示视频，1280×720、30 fps，约 50 MB。

## AUP、H100 与本地部署索引

AUP 新账号从零部署和停止流程见 `docs/AUP_NEW_ACCOUNT_RUNBOOK_20261203.md`，包括本地绝对模型路径、离线环境、MiniLM、隔离 Qdrant、矩阵启动、归档和停止。H100 连接说明见 `docs/H100_SSH_CONNECTION.md`，不包含私钥。项目级实验脚本 `tools/aup_session.sh` 提供 `check`、`start-model`、`run-local`、`run-deepseek`、`matrix-status` 和 `stop` 入口。

H100 结果只使用 `/data/czy/cybertown-eval/h100_exp_20261202` 内的独立实验目录。AUP 结果只引用归档 CSV、raw JSON、summary JSON 和 sha256 清单。模型权重、API 密钥、SSH 私钥、个人对话日志和运行时缓存不进入仓库。

## 视频与提交入口

- GitHub 仓库：`https://github.com/lingqinwd/cybertown-eval`
- 本地视频：`docs/video/赛博小镇_本地部署运行演示_20261204.mp4`
- 本地源文件归档：`结课报告/赛博小镇_结课报告提交材料_最终版_20261204/可编辑源文件.rar`

## 复用说明

系统级复用需要 Python 依赖、Godot 4.5.2、可选 Ollama、可选 Qdrant 1.20.0 和一个 OpenAI 兼容模型端点。DeepSeek API 运行时只从项目级环境变量读取密钥，不在 README、日志或提交材料中显示。替换模型时保持 `model_profile`、`hardware_profile`、`policy_version`、`catalog_hash` 和 trace 事件结构，随后运行治理回放与固定矩阵。

## 许可证与来源

项目代码采用 MIT License。小镇基础场景和 HelloAgents 接入方式参考 Datawhale HelloAgents 第十五章，相关来源在报告参考文献和 `docs/` 中保留。第三方像素素材、模型和字体按各自许可证使用。请勿提交 `.env`、API Key、SSH 私钥、`memory_data/`、`qdrant_data/` 或个人对话日志。
