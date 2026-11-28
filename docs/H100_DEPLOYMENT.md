# H100 项目部署

## 目录与隔离

项目部署在 `/data/czy/cybertown-eval`。代码、项目环境、模型缓存、临时文件、日志和结果均位于该目录内。项目使用独立端口，不读取或修改 `/data/czy/medical_home_assistant`。

## 官方 OpenAI API

将密钥放在项目根目录的 `cybertown-eval.env`：

```dotenv
OPENAI_API_KEY=...
```

文件权限应为 `600`。未显式设置 `MODEL_PROFILE` 时，只要检测到 `OPENAI_API_KEY`，项目默认使用官方 OpenAI 兼容接口。服务只读取当前项目子进程的环境变量。

## H100 本地 8B 模型

项目自带 `serve_qwen.py`，支持使用 Transformers 提供 OpenAI 兼容接口。示例配置：

```dotenv
MODEL_PROFILE=local_h100
LLM_PROVIDER=openai
LLM_BASE_URL=http://127.0.0.1:8001/v1
LLM_API_KEY=local
LLM_MODEL_ID=Qwen/Qwen3-8B
CYBERTOWN_HARDWARE_PROFILE=H100
```

启动模型服务时使用项目环境和项目目录：

```bash
SERVE_MODEL_ID=Qwen/Qwen3-8B \
SERVE_DEVICE=cuda \
SERVE_DTYPE=bfloat16 \
SERVE_PORT=8001 \
python serve_qwen.py
```

启动前需检查 H100 显存和现有计算进程。模型服务只使用确认的空闲显存，不停止或调整其他项目进程。

