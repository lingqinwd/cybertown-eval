# 赛博小镇结课提交说明

本目录对应《人工智能技术科研应用实践》实践轨的提交材料。项目以 Godot 4.5.2、FastAPI 和 HelloAgents 为主要技术栈，演示一个能够移动、对话、记录记忆、维护关系并回放治理证据的多智能体叙事原型。

## 交付入口

- GitHub 仓库：https://github.com/lingqinwd/cybertown-eval
- 正式报告源稿：`docs/PRACTICE_B_REPORT_V2.md`
- 可编辑报告：`docs/PRACTICE_B_REPORT_V2.docx`
- 可解析报告 PDF：`docs/PRACTICE_B_REPORT_V2.pdf`
- 演示视频：`docs/video/赛博小镇_部署与运行演示_最终版_20261205.mp4`
- 六张 Godot 运行截图：`docs/images/final_game_screenshots/`
- 源文件归档：提交目录中的 `可编辑源文件.zip`

## 怎么安装与运行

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
source .venv/bin/activate
export LLM_PROVIDER=openai
export LLM_BASE_URL=http://127.0.0.1:11434/v1
export LLM_MODEL_ID=qwen2.5:1.5b
export LLM_API_KEY=ollama
export EMBED_MODEL_TYPE=local
export QDRANT_URL=http://127.0.0.1:6333
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

打开 `godot/project.godot` 运行主场景。`E` 或 `Enter` 进入街区，数字键 `1`—`4` 跳转街区，`H` 或 `0` 返回中心中枢。启动后可用以下命令检查后端。

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/world/catalog
python -m pytest -q
```

## 三页面演示在做什么

1. AUP 浏览器页面完成 ROCm、Qwen、MiniLM、Qdrant 与 FastAPI 的部署，并检查健康接口和真实对话。
2. Windows PowerShell 页面启动本地 `18000` 端口代理，验证本机能通过 AUP 会话获取运行时配置。
3. Godot 页面进入街区、发送真实消息并显示 NPC 回复，证明客户端、代理和后端已经连通。

视频按以下时间段逐步标注操作、目的和验收内容。

| 时间段 | 操作 | 验收内容 |
|---|---|---|
| 00:00–00:10 | AUP 环境核验 | Python、ROCm、PyTorch 与 GPU 可用 |
| 00:10–01:40 | Qwen 与 MiniLM 缓存校验 | 本地模型文件完整 |
| 01:40–02:00 | 后端真实 POST 探针 | 响应字段可读 |
| 02:00–02:15 | Qdrant 准备 | 集合可访问 |
| 02:15–02:25 | AUP 健康与对话验收 | 200 状态和 `trace_id` |
| 02:25–02:36 | PowerShell 代理配置、启动和接口验证 | `127.0.0.1:18000` 返回 JSON |
| 02:36–02:39 | Godot 启动 | 客户端连接代理入口 |
| 02:39–02:52 | 真实对话与街区切换 | NPC 回复、角色、道具和提示可见 |
| 02:52–02:58.69 | 最终联调展示 | AUP → Proxy → Godot 链路完成 |

## 效果与证据

正式矩阵采用 2 次预热、10 次正式重复、每次 6 轮，覆盖七个模型与硬件条件。每个条件保留记忆关和记忆开各 60 条正式逐轮记录，共 840 条正式记录，`request_ok` 为 840/840。动作治理 A/B 实验记录 15 次动作提议，其中 13 次被规则拦截，2 次合法动作被采纳。治理回放比较动作决策、最终状态、目录摘要和证据链，不重新调用模型。

当前 runner 为非流式接口，未记录首 token 延迟和 token 吞吐。外部独立用户的标准化复现记录尚未形成，报告只使用本项目测试、原始 CSV/JSON、日志、截图和视频作为证据。

## 截图目录

![晨曦镇中央中枢与四街区导航总览](images/final_game_screenshots/01_town_overview.png)

![关系广场中的李四 NPC 对话界面](images/final_game_screenshots/02_relations_square_dialogue.png)

![记忆档案馆中的王五场景](images/final_game_screenshots/03_memory_archive.png)

![证据回放台中的赵六场景](images/final_game_screenshots/04_evidence_replay.png)

![静默花园中的张三场景](images/final_game_screenshots/05_silent_garden.png)

![中央中枢的世界目录面板](images/final_game_screenshots/06_world_catalog_panel.png)

## 已知边界与安全

- Qdrant 或 embedding 服务不可用时，长期记忆标记为 `degraded`，对话和规则治理仍可检查。
- AUP 代理需要用户自行在浏览器会话中获取 Cookie。仓库、视频和归档不保存 Cookie、API key、SSH 私钥、模型权重或个人对话日志。
- 替换模型后应保持 `model_profile`、`hardware_profile`、`policy_version`、`catalog_hash` 和 trace 事件结构，并重新运行治理回放。
