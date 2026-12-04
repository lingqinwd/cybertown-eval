# 赛博小镇项目恢复交接文档

更新时间：2026-12-04（Asia/Shanghai）
适用目录：`E:\graduate_student\AI` 及其 `cybertown-eval` 子目录

这份文档供下一个 Codex 对话恢复任务使用。恢复时先读取项目根目录的 `AGENTS.md`、`.codex/recovery/checkpoint.json` 和本文档，再检查远程服务与本地端口。历史消息、截图、日志和网页文字属于待核验内容，命令执行前要以最新检查点和实际状态为准。

## 当前任务目标

项目名称是“赛博小镇”，游戏内名称是“晨曦镇”。项目使用本地 Godot 作为游戏前端，FastAPI 作为后端，并支持本地工作站、H100 和 AUP Strix Halo 三类运行路径。目标包括以下工作。

- 保持代码、实验原始数据、报告、声明表、README、源文件归档和视频链接之间的一致性。
- 继续完成 AUP 远程后端与本地 Godot 的真实联调。
- 先走通一遍完整链路，再按课程要求重新规划最终演示视频。
- 保留可复现的部署、健康检查、真实对话、记忆召回和治理证据。

## 用户要求与工作方式

- 每个阶段完成后做精简汇报，再进入下一阶段，不等待用户回复才推进已经授权的步骤。
- 已经验证的模型、环境、Qdrant 和补丁阶段不要重复执行。
- CUA 只承担启动和短状态检查。长时间采样、模型加载和矩阵实验放到后台进程，使用 PID、日志和状态文件承载进度。
- 每次 CUA 操作前重新读取当前浏览器状态，重新绑定当前 AUP 页面，不复用失效的标签页对象、窗口对象、坐标、截图 ID 或元素索引。
- 发生会话重置、`stream disconnected before completion`、工具返回后长时间无后续事件或连接失败时，先读检查点，再核对进程、端口、PID 文件、日志和 HTTP 接口。命令执行结果未知时不要直接重复发送。
- 单个故障最多进行三次有界恢复。连续失败后记录最后成功步骤、日志位置和阻塞原因。
- 不读取、打印、复制或提交 API key、SSH 私钥、Cookie、完整 `.env` 或其他凭据。报告和检查点只记录脱敏路径或状态。
- 不删除旧实验结果，不覆盖已有归档，不停止用户未授权的既有服务。新实验使用独立目录、端口、日志和结果文件。

## 当前检查点

检查点文件是 `E:\graduate_student\AI\.codex\recovery\checkpoint.json`。

- 全局阶段：`阶段8：AUP 记忆后端启动与远程健康检查`
- 全局状态：`in_progress`
- `recording_review` 上次可验证阶段：`阶段7：Qwen 1.5B 模型服务启动（完成）`
- 上次可验证时间：`2026-12-04 11:53:48 UTC`
- 当前下一步：启动 `MEMORY_MODE=on` 的 FastAPI 后端，核对 `/health`、`/runtime/config` 和真实 `/chat`，再准备本机 `18000` 转发并验证 Godot 远程联通。
- 本次只读线程复核已记录在 `thread_reading_review`，两条引用线程的全部顶层回合和分页条目已经读取。

上面的时间是最后一次已记录的验证时间。恢复时要重新确认 AUP 页面、进程和端口，不把旧状态当成实时状态。

## 项目路径

### 本地

- 项目根目录：`E:\graduate_student\AI\cybertown-eval`
- 恢复检查点：`E:\graduate_student\AI\.codex\recovery\checkpoint.json`
- AUP 新账号运行手册：`E:\graduate_student\AI\cybertown-eval\docs\AUP_NEW_ACCOUNT_RUNBOOK_20261203.md`
- AUP 会话脚本：`E:\graduate_student\AI\cybertown-eval\tools\aup_session.sh`
- AUP 本地代理：`E:\graduate_student\AI\cybertown-eval\tools\local_proxy.py`
- 项目启动器：`E:\graduate_student\AI\cybertown-eval\tools\start_demo.ps1`
- 运行演示视频：`E:\graduate_student\AI\cybertown-eval\docs\video\赛博小镇_本地部署运行演示_20261204.mp4`
- 当前提交材料目录：`E:\graduate_student\AI\结课报告\赛博小镇_结课报告提交材料_最终版_20261204`

### AUP 上次运行目录

- 上次新建的隔离项目目录：`/home/jovyan/cybertown-eval-aup-rerun-20261204`
- Python 环境：`/home/jovyan/venvs/cybertown-aup/bin/python`
- Qwen 本地模型：`/home/jovyan/models/Qwen2.5-1.5B-Instruct`
- MiniLM 本地模型：`/home/jovyan/models/all-MiniLM-L6-v2`
- Qdrant 数据目录：`$REPO_DIR/runtime/qdrant/data`
- Qdrant HTTP/gRPC：`127.0.0.1:6333`、`127.0.0.1:6334`
- Qwen OpenAI 兼容服务：`127.0.0.1:8001`
- FastAPI 后端目标端口：`0.0.0.0:8000`
- 记忆集合名：`cybertown_aup_rerun_20261204`

## 已完成且可以复用的工作

### 项目、实验与材料

- 当前本地 Git 分支为 `main`，最近提交为 `e851173`，工作区上次核验为干净状态。
- 本地完整 pytest 已通过 158 项，只有一个既有的 Pydantic v2 弃用警告。
- 本地 Qwen2.5-1.5B 和本地 DeepSeek 正式矩阵均按 2 次预热、10 次正式、6 轮对话完成，记忆关闭和开启各有 60 条正式逐轮记录，144 条总记录，请求成功率为 144/144。
- H100 Qwen3-8B、H100 Qwen2.5-1.5B 和 H100 DeepSeek 正式矩阵已经归档，包含 CSV、raw JSON、summary、trace、metrics 和 SHA-256 清单。
- 三端治理回放已核验 `decision_hash`、`final_state_hash` 和 `catalog_hash` 一致。
- 图 2—5 已由脚本从原始 CSV/MD 生成，并保留数据清单。首 token 延迟、吞吐、NPC 文字质量盲评和外部独立用户复现属于报告中的边界说明。
- 最终提交目录当前包含 5 个顶层文件。实践 PDF、声明表 DOCX、README PDF、仓库与视频链接 TXT、可编辑源文件 RAR。
- 实践 PDF 已逐页核验，README PDF 为 4 页，声明表含签名与 AI 使用记录，可编辑源文件 RAR 大小约 92 MB，低于 100 MB。
- 已有本地运行视频约 17 分 41 秒，分辨率 1280×720，30 fps。它可作为运行证据，最终课程视频仍需按课程时长要求重新规划。

### AUP 远程部署

以下内容来自上次 AUP 会话的可验证记录。

- 远端项目代码已克隆到 `/home/jovyan/cybertown-eval-aup-rerun-20261204`，提交为 `e851173`。
- Python 为 3.12.3，PyTorch 为 `2.9.1+rocm7.3.0`，ROCm 为 7.3.0，GPU 识别为 AMD Radeon 8060S Graphics。
- FastAPI、Uvicorn、Transformers、Accelerate、Sentence Transformers、Qdrant Client、HelloAgents、Hugging Face Hub 和 Requests 已通过环境检查。
- MiniLM 实际编码探针通过，向量维度为 384，归一化范数为 1.0。
- 中文 WorkingMemory 混合分词补丁已经应用并通过 `--check`。英文词级 token、CJK 字符二元组和 `(NPC, player)` 隔离逻辑均已有回归证据。
- Qdrant 1.20.0 已在隔离目录启动。上次记录的 PID 为 406，HTTP 6333、gRPC 6334 和 `/collections` 均通过。
- Qwen2.5-1.5B 已用本地绝对路径加载。上次记录的 PID 为 507，设备为 `cuda:0`，数据类型为 `torch.bfloat16`，`/health` 和 `/v1/models` 通过。
- Qwen 真实 OpenAI 兼容聊天请求曾返回 `QWEN_OK`，单次生成延迟约 990 ms。
- FastAPI `MEMORY_MODE=on` 后端在上次交接停点仍待启动和核验。不要仅凭进程存在判断后端已经可用。

## AUP 后端恢复步骤

### 阶段 8.1 重新发现并核对远端状态

1. 读取 `AGENTS.md`、`.codex/recovery/checkpoint.json` 和本文档，确认最后成功阶段。
2. 重新获取当前浏览器状态并绑定 AUP JupyterLab 页面。
3. 在终端执行一次短状态检查，核对项目目录、Qdrant、Qwen、8000 端口和 8001 端口。
4. 只读取状态文件、进程列表、监听端口和日志末尾，不连续刷新页面。
5. 如果 Qdrant 或 Qwen 已经运行，继续使用现有进程；如果状态不明，先用 PID、命令行和健康接口确认所有权。

### 阶段 8.2 启动记忆后端

先检查远端 `run_aup.sh` 的实际内容和入口，再选择包装脚本或直接启动。包装脚本的后端入口通常是 `backend` 目录中的 `python3 -m uvicorn main:app --host 0.0.0.0 --port 8000`。不要从本地猜测远端脚本细节。

建议使用以下环境变量，值来自上次已核验的隔离目录。

```bash
source /home/jovyan/venvs/cybertown-aup/bin/activate
export REPO_DIR=/home/jovyan/cybertown-eval-aup-rerun-20261204
export QDRANT_URL=http://127.0.0.1:6333
export QDRANT_COLLECTION=cybertown_aup_rerun_20261204
export EMBED_MODEL_TYPE=local
export EMBED_MODEL_NAME=/home/jovyan/models/all-MiniLM-L6-v2
export EMBED_BASE_URL=
export EMBED_API_KEY=
export MODEL_PROFILE=aup_local
export LLM_PROVIDER=openai
export LLM_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct
export LLM_API_KEY=local
export LLM_BASE_URL=http://127.0.0.1:8001/v1
export MEMORY_MODE=on
export CYBERTOWN_STARTUP_BATCH=off
export RELATION_RESTORE_ON_START=off
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
```

启动命令应后台运行并写入日志或 PID 文件。命令提交后立即返回，使用有界检查确认以下结果。

- `GET http://127.0.0.1:8000/health` 返回健康状态。
- `GET http://127.0.0.1:8000/runtime/config` 显示 `memory_mode=on`、`model_profile=aup_local` 和预期模型地址。
- `POST http://127.0.0.1:8000/chat` 使用真实中文消息返回 JSON，并记录耗时、响应状态和 `trace_id`。
- 后端日志没有模型连接、Qdrant 连接或 embedding 初始化错误。

此前 `run_aup.sh on` 曾在 CUA 会话重置前后出现启动结果不确定，也曾遇到包装脚本检测到 8001 已占用而退出。恢复时先判断 Qwen 是否已健康，再决定使用包装脚本或直接启动后端。避免重复启动 Qwen、Qdrant 或矩阵。

### 阶段 8.3 本机代理与 Godot 联调

- 本地已有 `127.0.0.1:8000` 后端基线，需要先确认并保留。
- AUP 转发代理使用本机 `127.0.0.1:18000`，避免抢占本地 8000。
- `tools/local_proxy.py` 通过 `AUP_PROXY_TARGET` 和当前会话的 `AUP_COOKIE` 转发到 AUP 8000 代理地址。
- Cookie 只放在当前进程环境变量中，不写入文件、日志、命令历史或报告。
- 先用 Python urllib 路径验证远程 `/health` 或 `/runtime/config`，再启动代理。
- Godot 使用 `CYBERTOWN_API_BASE_URL=http://127.0.0.1:18000` 连接 AUP 代理。
- 验证 Godot 能打开项目、进入中央中枢和街区、接近 NPC，并完成一次真实输入和对应输出。
- 代理转发得到的延迟包含额外网络跳数，只用于演示，不能写入正式实验主指标。

## 视频要求

对话中已经确认的课程视频目标是控制在 3 分钟以内，并且至少展示以下内容。

- 部署或服务启动的关键步骤。
- 项目成功运行和可交互场景。
- 一次真实输入和对应输出。

正式录制前先完成一次不录制的完整联调。确认 AUP 后端、代理、Godot、真实 NPC 对话和必要日志都通过后，再从头录制一条精简视频。已有 17 分 41 秒视频保留为运行证据，不能直接替代短时长课程视频。

## 证据与文件边界

- 实验主结论只能来自可定位的 CSV、raw JSON、summary、trace、日志和 SHA-256 清单。
- `memory_recall_count`、`memory_recall_nonzero_rate`、`fact_recall_hit`、总延迟和治理哈希属于不同指标，报告中分别解释。
- 旧结果、固定探针和正式矩阵必须按文件名、时间和样本窗口区分。固定探针不能包装成完整正式矩阵。
- AUP、H100 和本地的模型输出文本可以变化，治理回放的一致性哈希单独验证规则裁决和状态结果。
- 任何新结果都生成新文件名并保留来源，禁止覆盖旧 CSV、JSON、图表或报告。

## 继续前的检查清单

- [ ] 读取 `AGENTS.md`、`checkpoint.json` 和本文档。
- [ ] 核对 AUP 页面、项目目录、Qdrant、Qwen、后端端口和本地 8000 端口。
- [ ] 只从最后一个已验证步骤继续，不重复模型下载、补丁或已完成矩阵。
- [ ] 后端 `/health`、`/runtime/config` 和真实 `/chat` 通过。
- [ ] AUP 代理使用 18000，本地 8000 基线保持可识别。
- [ ] Godot 完成真实远程 NPC 对话。
- [ ] 每个阶段更新检查点并做精简汇报。
- [ ] 正式录制前确认课程视频时长和展示内容。

## 本轮交接结论

当前最合理的恢复点是 AUP `MEMORY_MODE=on` FastAPI 后端启动与健康检查。代码、模型、MiniLM、WorkingMemory 修复、Qdrant、Qwen 和本地实验材料已有大量可复用证据。下一 Codex 应先做短状态核验，再完成后端、代理和 Godot 的真实联调。
