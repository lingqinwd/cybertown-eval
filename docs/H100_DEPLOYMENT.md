# H100 项目部署

## 目录与隔离

项目部署在 `/data/czy/cybertown-eval`。代码、项目环境、模型缓存、临时文件、日志和结果均位于该目录内。项目使用独立端口，不读取或修改 `/data/czy/medical_home_assistant`。

## 官方 OpenAI API

将密钥放在项目根目录的 `cybertown-eval.env`：

```dotenv
OPENAI_API_KEY=...
```

文件权限应为 `600`。未显式设置 `MODEL_PROFILE` 时，只要检测到 `OPENAI_API_KEY`，项目默认使用官方 OpenAI 兼容接口。服务只读取当前项目子进程的环境变量。

## DeepSeek API

DeepSeek 与医疗项目的 OpenAI 配置保持独立。用户如需切换到 DeepSeek，在
`/data/czy/cybertown-eval/cybertown-eval.env` 中填写以下项目级配置：

```dotenv
MODEL_PROFILE=deepseek
DEEPSEEK_API_KEY=你的DeepSeek密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
CYBERTOWN_STARTUP_BATCH=off
CYBERTOWN_NPC_UPDATE_INTERVAL=3600
```

启动后端时只让当前子进程继承项目网络变量：

```bash
cd /data/czy/cybertown-eval
set -a; . ./cybertown-eval.env; set +a
bash /data/czy/PneumoniaHBoV-MAS/runtime/h100_network/with_network.sh \
  .venv/bin/python -m uvicorn main:app --app-dir /data/czy/cybertown-eval/backend \
  --host 127.0.0.1 --port 28083
```

端口 `28083` 是示例隔离端口。切换前先检查端口和资源，不能停止其他项目服务。

## 本地 Ollama 1.5B

如果本地电脑已经有 `qwen2.5:1.5b`，把以下内容写入项目自己的环境文件即可：

```dotenv
MODEL_PROFILE=local
LLM_PROVIDER=openai
LLM_BASE_URL=http://127.0.0.1:11434/v1
LLM_API_KEY=ollama
LLM_MODEL_ID=qwen2.5:1.5b
CYBERTOWN_STARTUP_BATCH=off
```

若模型尚未存在，可在本地 Ollama 环境执行 `ollama pull qwen2.5:1.5b`。该下载只影响本地 Ollama，不会写入 H100 项目目录。

## H100 本地 8B 模型

项目自带 `serve_qwen.py`，支持使用 Transformers 提供 OpenAI 兼容接口。示例配置：

```dotenv
MODEL_PROFILE=local_h100
LLM_PROVIDER=openai
LLM_BASE_URL=http://127.0.0.1:28081/v1
LLM_API_KEY=local
LLM_MODEL_ID=Qwen/Qwen3-8B
CYBERTOWN_HARDWARE_PROFILE=H100
```

启动模型服务时使用项目环境和项目目录：

```bash
SERVE_MODEL_ID=Qwen/Qwen3-8B \
SERVE_DEVICE=cuda \
SERVE_DTYPE=bfloat16 \
SERVE_PORT=28081 \
SERVE_ENABLE_THINKING=0 \
python serve_qwen.py
```

启动前需检查 H100 显存和现有计算进程。模型服务只使用确认的空闲显存，不停止或调整其他项目进程。

## 远端后端进程

官方 API 后端和本地 8B 服务分别使用 `28080` 与 `28081`。远端启动时把
`CYBERTOWN_STARTUP_BATCH=off` 传给后端，先开放健康检查和治理 API，再由显式聊天触发模型调用。
`CYBERTOWN_NPC_UPDATE_INTERVAL` 可调大，以避免定时批量生成消耗额度。

外网下载和 API 请求沿用服务器项目级网络隧道脚本，由当前项目子进程继承代理变量。该变量不写入仓库、日志或证据链。

