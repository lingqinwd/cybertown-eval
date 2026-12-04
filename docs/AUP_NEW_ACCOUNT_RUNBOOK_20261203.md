# AUP 新账号配置与稳定实验运行手册

本手册对应 AUP 的 AMD Radeon 8060S / Strix Halo 环境，目标是复现本项目的 Qwen2.5-1.5B 与 DeepSeek 两组记忆消融实验。8B 不在 AUP 新账号流程内。

## 1. 服务器与项目目录

启动服务器时先选择足够覆盖模型加载、探针、正式矩阵、归档和下载的运行时长。完整正式矩阵包含两个模型条件，每个条件有记忆关和记忆开两组，每组 2 次预热、10 次正式重复和 6 轮对话。模型加载和 embedding 首次初始化也会占用时间。

服务器启动后在 JupyterLab 打开 Terminal，先建立项目目录。项目路径建议固定为 `~/cybertown-eval-aup`，模型缓存固定为 `~/models`，实验输出固定为项目内的 `experiments/` 和 `logs/`。

```bash
cd ~
test -d cybertown-eval-aup
cd ~/cybertown-eval-aup
```

新账号需要重新取得代码时使用 Git 或平台文件上传。不要把 `.env`、API key、SSH 私钥或完整凭据文件放进仓库。

## 2. Python、ROCm 和模型

先确认 AUP 镜像提供的是 ROCm PyTorch，并且 GPU 可见。

```bash
python3 - <<'PY'
import torch
print(torch.__version__)
print(torch.version.hip)
print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NO_GPU')
PY
```

Qwen2.5-1.5B 的本地文件必须至少包含 `config.json`、`tokenizer.json`、`tokenizer_config.json`、`vocab.json`、`merges.txt` 和 `model.safetensors`。服务启动时必须传本地绝对路径，不能让 Transformers 把 `Qwen/Qwen2.5-1.5B-Instruct` 当作在线模型名。

```bash
export MODEL_DIR="$HOME/models/Qwen2.5-1.5B-Instruct"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
SERVE_MODEL_ID="$MODEL_DIR" nohup python3 serve_qwen.py \
  > logs/qwen_$(date +%Y%m%d_%H%M%S).log 2>&1 &
```

更稳定的入口是项目脚本。

```bash
MODEL_DIR="$HOME/models/Qwen2.5-1.5B-Instruct" bash tools/aup_session.sh start-model
bash tools/aup_session.sh check
```

健康检查必须看到 `/v1/models` 返回本地路径模型，并且日志出现 `Loading weights: 100%`、`[serve] ready` 和 `127.0.0.1:8001`。只看到进程存在不能视为模型可用。

## 3. Qdrant 与记忆开启

记忆开实验必须有可访问的 Qdrant。先确定新账号的 Qdrant 端点，再设置环境变量。不要凭经验把端口写死。

```bash
export QDRANT_URL="http://127.0.0.1:6333"
curl --fail --max-time 5 "$QDRANT_URL/collections"
```

如果新账号提供的是远程 Qdrant，就只替换 `QDRANT_URL` 和必要的 `QDRANT_API_KEY`。如果账号没有 Qdrant 服务，先在 AUP 的可用容器或项目目录中部署一个隔离实例，再进行正式矩阵。Qdrant 不可达时不要用 `--skip-qdrant-check` 冒充记忆开启实验，因为那会把“记忆开”变成降级路径。

本项目使用本地 MiniLM embedding 时设置 `EMBED_MODEL_TYPE=local`。如果新账号没有 embedding 模型缓存，先完成缓存和一条实际编码探针，再开始正式矩阵。

## 4. DeepSeek 云端路径

DeepSeek API key 只通过当前会话环境变量提供，不写入 `.env`、日志、README 或实验 CSV。

```bash
export DEEPSEEK_API_KEY='从账号安全存储注入的值'
export LLM_BASE_URL='https://api.deepseek.com/v1'
```

正式 runner 会把 key 传给后端子进程，日志中不应出现 key。提交材料只保留模型名称、接口类型、实验条件和脱敏路径。

## 5. 短探针与正式矩阵

先执行一次健康检查和单次真实对话，确认不是模拟模式，再启动后台矩阵。正式矩阵由脚本自动执行 A/B 交错顺序、启动独立后端、记录原始 CSV，并在每个 block 结束后停止后端。

```bash
bash tools/aup_session.sh check
bash tools/aup_session.sh run-local
bash tools/aup_session.sh matrix-status
```

DeepSeek 条件在本地 Qwen 矩阵完成、原始数据归档且状态为空后执行。

```bash
bash tools/aup_session.sh run-deepseek
bash tools/aup_session.sh matrix-status
```

矩阵输出必须同时保留 CSV、后端日志、raw JSON 和 summary。正式样本不足 60 条、某个 block 中途退出、Qdrant 降级或请求错误率不为 0 时，该条件不能标记为完成。

## 6. 归档、下载与停止

矩阵进程结束后先检查文件数量和 JSON/CSV 是否可读，再归档到项目目录内。下载完成并在本地校验行数、SHA-256 和 trace 链后，再停止模型与服务器。

```bash
tar -czf "aup_artifacts_$(date +%Y%m%d_%H%M%S).tar.gz" \
  experiments logs tools/aup_session.sh
python3 - <<'PY'
from pathlib import Path
import csv, json
for path in sorted(Path('experiments').glob('aup_*formal*.csv')):
    with path.open(encoding='utf-8-sig', newline='') as f:
        print(path, 'rows=', sum(1 for _ in csv.DictReader(f)))
for path in sorted(Path('experiments').glob('aup_*summary*.json')):
    json.loads(path.read_text(encoding='utf-8'))
    print(path, 'json=ok')
PY
bash tools/aup_session.sh stop
```

## 7. CUA 与断流修复规则

CUA 只做短交互，不承载长时间采样。

1. 启动服务器、打开 JupyterLab 和输入一条命令分别作为独立阶段。
2. 长命令使用 `nohup`、PID 文件、日志文件和 `status.json`，提交后立即返回，不在同一个 CUA 轮次中等待完整矩阵。
3. 每次只读取 `status.json`、进程状态和日志最后几行，不连续刷新、滚动和截图。
4. 同一个阶段最多使用三次有界状态检查。无新证据时不重复启动、停止或下载。
5. 发生 `stream disconnected before completion`、工具返回后无后续事件或连续重连时，先读取本地 checkpoint，再从最后一个已验证阶段恢复。
6. 长矩阵采样期间不让 CUA 继续操作页面，用户也不要同时刷新同一个 AUP 终端标签。
7. 每个阶段完成后向用户报告阶段结果，再进入下一阶段。

这些规则把浏览器会话从“执行器”降为“启动与观察入口”，实验状态由远端文件和本地检查点承载，避免上下文增长或 CUA 重连造成重复采样。
