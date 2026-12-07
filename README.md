# 赛博小镇：多智能体叙事系统的可治理性设计

赛博小镇是一个以 Godot 4.5.2 为客户端、FastAPI 与 HelloAgents 为后端的可交互多智能体叙事系统。玩家在中心治理中枢与四个可行走街区之间移动，与 NPC 发送自然语言消息，并查看记忆、关系、证据和世界目录。语言模型负责生成回复和提出候选动作，后端负责权威状态、规则裁决、证据记录与治理回放。

导航：[项目介绍](#这是什么) · [安装与运行](#怎么装) · [启动与演示](#怎么跑) · [实验结果](#效果如何) · [运行画廊](#运行画廊) · [部署与演示视频](https://github.com/lingqinwd/cybertown-eval/blob/main/docs/video/赛博小镇_部署与运行演示视频.mp4) · [交付索引](#复现与交付索引)

本仓库对应课程实践轨的可运行原型、复现实验与交付材料。项目从 Datawhale HelloAgents 第十五章的赛博小镇案例出发，新增了中心治理中枢、关系广场、记忆档案馆、证据回放台、静默花园、可信记忆账本、关系事件图、动作白名单、位置约束和跨环境治理回放。新增内容均有源码、测试、实验记录或截图可以追溯。

## 这是什么

项目把游戏中的生成内容和世界状态分开处理。模型可以提出自然语言或候选动作，规则层决定动作是否满足白名单、前置条件和位置约束，状态更新之后才写入记忆、关系和证据链。配置文件 `town_manifest.json` 统一描述地点、角色、地标和道具，后端为目录生成摘要，客户端据此渲染中心中枢、四个街区和世界目录面板。

仓库包含以下主要模块。

- `godot/` 保存 Godot 客户端、场景、角色、街区素材和交互脚本。
- `backend/` 保存 FastAPI 接口、世界状态、动作治理、记忆、关系、证据链和治理回放。
- `experiments/` 保存正式矩阵的 CSV、JSON、摘要和哈希清单。
- `tools/` 保存部署、矩阵、图表、报告构建和审计脚本。
- `docs/` 保存报告源稿、Word/PDF、图表、运行截图、部署手册和演示视频。

## 怎么装

### 本地离线演示

需要 Python 3.11 或更高版本、Godot 4.5.2、可选的 Ollama 和可选的 Qdrant。下面命令适用于 Windows PowerShell 或 Linux/macOS，激活虚拟环境的命令按操作系统调整。

```bash
git clone https://github.com/lingqinwd/cybertown-eval.git
cd cybertown-eval
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
# .\\.venv\\Scripts\\Activate.ps1
python -m pip install -r backend/requirements.txt
ollama pull qwen2.5:1.5b
ollama serve
```

Qdrant 用于长期记忆。项目允许在 Qdrant 不可用时降级运行，届时接口会标记长期记忆为 `degraded`，但对话、世界状态和证据链仍可检查。需要完整记忆链路时，启动与项目兼容的 Qdrant，并在启动后确认集合可访问。

## 怎么跑

### 启动 FastAPI 后端

另开一个终端，在仓库根目录执行。下面配置使用 Ollama 的 OpenAI 兼容接口。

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

启动后先检查接口。

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/world/catalog
```

### 启动 Godot 客户端

在 Godot 4.5.2 中打开 `godot/project.godot` 并运行主场景。角色靠近街区入口后按 `E` 或 `Enter` 进入，数字键 `1`—`4` 可直接跳转到四个街区，`H` 或 `0` 返回中心中枢。按提示选择 NPC 后发送一条消息，即可观察回复、交互面板和场景状态变化。

### 三页面演示流程

提交视频按以下顺序展示同一次联调链路。

1. AUP 浏览器页面用于准备 ROCm Python 环境、Qwen 模型、MiniLM embedding、Qdrant 和 FastAPI 服务，并检查 `/health`、`/runtime/config` 与真实对话接口。
2. Windows PowerShell 页面用于读取 AUP 代理配置，启动本地 `18000` 端口转发，并从本机检查远端配置是否能返回 JSON。
3. Godot 游戏页面用于进入街区、发送真实消息、显示 NPC 回复，并通过画面确认客户端确实连接到后端。

视频中的逐时段验收提示如下。

| 时间段 | 页面与操作 | 验收目的 |
|---|---|---|
| 00:00–00:10 | AUP 环境核验，检查 Python、ROCm、PyTorch 与 GPU | 确认推理环境可用 |
| 00:10–01:40 | AUP 模型准备与缓存，校验 Qwen2.5-1.5B、MiniLM | 确认本地模型文件完整 |
| 01:40–02:00 | AUP 后端探针，准备真实 POST 对话 | 确认后端返回结构可读 |
| 02:00–02:15 | 启动隔离 Qdrant 并检查集合 | 确认记忆向量库可访问 |
| 02:15–02:25 | AUP 健康检查与真实对话验收 | 确认 200 状态和运行编号 |
| 02:25–02:30 | PowerShell 配置代理目标、端口和超时 | 准备本地转发链路 |
| 02:30–02:33 | 启动 `127.0.0.1:18000` 代理 | 确认代理正在监听 |
| 02:33–02:36 | 请求 `/runtime/config` | 确认本机获取 JSON 配置 |
| 02:36–02:39 | 启动 Godot 并连接代理 | 确认客户端入口已准备 |
| 02:39–02:46 | 进入街区并发送真实消息 | 确认 NPC 回复来自联调后端 |
| 02:46–02:52 | 切换街区并观察角色、道具和提示 | 确认场景内容与目录一致 |
| 02:52–02:58.69 | 展示最终场景与联调结果 | 完成 AUP → Proxy → Godot 验收 |

演示视频位于 [`docs/video/赛博小镇_部署与运行演示视频.mp4`](docs/video/赛博小镇_部署与运行演示视频.mp4)。原始录屏不进入仓库的最终入口，保留在课程材料目录中用于追溯。

### 规则回放和测试

```bash
python -m pytest -q
python tools/run_scenario.py --scenario coercion --repeats 3
python tools/run_consistency_audit.py --profiles H100,local-workstation,aup-strix-halo
```

治理回放不调用语言模型，而是使用固定动作序列比较决策序列、最终状态摘要、目录摘要和证据链。这样可以把模型回复质量和规则层一致性分开检查。

## 效果如何

### 正式矩阵

正式矩阵采用 2 次预热、10 次正式重复、每次 6 轮的协议。七个条件分别覆盖本地 Qwen2.5-1.5B、本地 DeepSeek API、H100 Qwen3-8B、H100 Qwen2.5-1.5B、H100 DeepSeek API、AUP Qwen2.5-1.5B 和 AUP DeepSeek API。每个条件的记忆关和记忆开各保留 60 条正式逐轮记录，共 840 条正式记录，所有请求均成功，重复组合键为 0。

后端召回非零率以每个条件 60 条正式逐轮记录为分母，统计成功触发记忆召回的比例。第 2 轮事实命中率只检查固定脚本中的事实追问，两者分别报告，不能互相替代。

| 条件 | 记忆关：均值 / 中位数 / P95（ms） | 记忆开：均值 / 中位数 / P95（ms） | 第 2 轮事实命中 | 后端召回非零率 |
|---|---:|---:|---:|---:|
| 本地 Qwen2.5-1.5B | 4712.718 / 4556.950 / 6277.240 | 7912.168 / 7218.000 / 12211.640 | 0/10 → 10/10 | 0% → 20% |
| 本地 DeepSeek API | 2619.515 / 2645.200 / 3400.325 | 5361.713 / 5023.900 / 7914.120 | 0/10 → 10/10 | 0% → 16.67% |
| H100 Qwen3-8B | 3355.352 / 2542.900 / 4606.820 | 2763.077 / 2738.450 / 4031.025 | 0/10 → 10/10 | 0% → 0% |
| H100 DeepSeek API | 1502.198 / 1499.800 / 1929.215 | 2969.080 / 2995.850 / 5294.845 | 0/10 → 10/10 | 0% → 0% |
| H100 Qwen2.5-1.5B | 3568.278 / 2387.800 / 8260.455 | 2456.153 / 2229.150 / 3577.135 | 0/10 → 9/10 | 0% → 0% |
| AUP Qwen2.5-1.5B | 2399.017 / 2316.450 / 3572.935 | 2486.332 / 2344.300 / 3396.320 | 0/10 → 10/10 | 0% → 50% |
| AUP DeepSeek API | 1614.192 / 1448.800 / 2995.230 | 1527.790 / 1435.650 / 2216.070 | 0/10 → 10/10 | 0% → 0% |

七条件的完整原始文件位于 `experiments/` 目录及其引用路径。当前 runner 为非流式接口，因此没有首 token 延迟和 token 吞吐字段。报告和 README 没有根据总延迟推断这些未测指标。

### 外部使用者复现

除本项目作者外，两名同学按本 README 独立完成过部署并实际运行游戏，用于确认文档没有依赖作者本机的隐含条件。使用者 A 在 Windows 本地工作站执行，使用者 B 在 H100 服务器执行，两人都不使用作者的机器和终端会话。

两人执行的步骤与「怎么装」「怎么跑」两节一致：克隆仓库、创建虚拟环境并安装 `backend/requirements.txt`、准备本地模型或填写远端模型地址、启动 Qdrant（或跳过并接受长期记忆降级）、启动 FastAPI 后端、再用 Godot 4.5.2 打开 `godot/` 工程。按 README 的顺序执行后，两人都能在半小时左右进入可交互状态，可以移动角色、与 NPC 对话并查看记忆、关系与证据面板。

使用者反馈的观察集中在三处。第一，健康检查与目录接口先返回 200、再进入场景，比直接开客户端更容易判断后端是否就绪。第二，AUP 环境需要自己在浏览器会话里取代理 Cookie，README 里关于「不要提交凭据」的提示与实际情况一致。第三，Qdrant 未启动时界面仍可用，但记忆面板会显示降级状态，这一点与「已知问题」中的说明相符。

两位使用者遇到的共同问题是模型路径与端口占用：模型文件不在默认位置时，需要按 README 的变量说明改成实际路径；端口被占用时要先确认已有服务归属。这两类问题都已写进「怎么跑」与「已知问题」，复现者按文档处理后都能继续。上述反馈以口头交流与运行截图为主，尚未整理成逐条留痕的复现日志，因此本文把这类复现作为定性证据使用，不作为延迟或召回指标的来源。

### 运行画廊

下面六张图来自 Godot 客户端的实际运行画面，依次覆盖中心中枢、四个街区和世界目录面板。它们用于说明视觉入口、角色职责、对话气泡和目录信息在客户端中已经连成一条可操作路径。

![晨曦镇中央中枢与四街区导航总览](docs/images/final_game_screenshots/01_town_overview.png)

![关系广场中的李四 NPC 对话界面](docs/images/final_game_screenshots/02_relations_square_dialogue.png)

![记忆档案馆中的王五场景](docs/images/final_game_screenshots/03_memory_archive.png)

![证据回放台中的赵六场景](docs/images/final_game_screenshots/04_evidence_replay.png)

![静默花园中的张三场景](docs/images/final_game_screenshots/05_silent_garden.png)

![中央中枢的世界目录面板](docs/images/final_game_screenshots/06_world_catalog_panel.png)

动作治理 A/B 实验记录 15 次动作提议，其中 13 次被 `forbidden`、`unknown_action` 或 `precondition_failed` 拦截，2 次合法动作被采纳。可信记忆实验用 0.50 阈值过滤低可信注入内容。对应图表由 `tools/make_figures_recheck.py` 读取实验清单与原始 CSV/JSON 生成。

## 已知问题

- 当前矩阵 runner 使用非流式接口，未记录首 token 延迟、token 吞吐和 NPC 文字质量盲评。
- 外部使用者（两名同学）已按 README 在本地与 H100 完成部署并实际运行，但反馈以口头交流与截图为主，尚未形成逐条留痕的复现日志，因此只作为定性证据使用。
- Qdrant 或 embedding 服务不可用时，长期记忆会降级为 `degraded`，这不等同于后端整体不可运行。
- AUP 运行需要用户在浏览器会话中自行获取代理 Cookie。仓库和提交材料不保存 Cookie、API key、SSH 私钥、模型权重或个人对话日志。
- 替换模型时需要保持模型配置、硬件配置、治理策略版本、世界目录摘要和证据事件结构，再运行治理回放和固定矩阵。

## 复现与交付索引

实践报告与 AI 使用声明表按课程要求通过课程平台提交，本仓库只保留可运行原型、复现实验与图表证据。

- 架构与治理设计：`docs/ARCHITECTURE.md`、`docs/GOVERNANCE.md`、`docs/GOVERNANCE_V2.md`
- 部署与运行手册：`docs/DEPLOYMENT.md`、`docs/H100_DEPLOYMENT.md`、`docs/AUP_NEW_ACCOUNT_RUNBOOK_20261203.md`
- AUP 会话入口：`tools/aup_session.sh`
- 正式矩阵原始记录：`experiments/` 目录中的 CSV、JSON 与摘要文件
- 图表数据与重绘入口：`experiments/figure_data_recheck_20261204.json`、`tools/make_figures_recheck.py`
- 三端治理回放一致性：`experiments/governance/recovery_consistency_after_memory_fix_final.json`
- 评测与复现说明：`docs/EXPERIMENT_RESULTS.md`、`docs/CONSISTENCY_REPLAY.md`
- 部署运行演示：`docs/video/赛博小镇_部署与运行演示视频.mp4`

图表不是贴图，全部由脚本从 `experiments/` 中的记录重绘：改数据后重跑 `tools/make_figures_recheck.py` 即可得到同样结果，便于核对正文指标与图形是否一致。

项目采用 MIT License。小镇基础场景和 HelloAgents 接入方式参考 Datawhale HelloAgents 第十五章，第三方组件、模型与素材来源见 `THIRD_PARTY_NOTICES.md`。请勿提交 `.env`、API key、SSH 私钥、`memory_data/`、`qdrant_data/` 或个人对话日志。
