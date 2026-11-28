"""配置文件"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

_BACKEND_DIR = Path(__file__).resolve().parent
_PROJECT_DIR = _BACKEND_DIR.parent
# 允许把用户明确提供的 ``medical_home_assistant.env`` 放在本项目根目录。
# 文件名沿用用户现有习惯，且被 .gitignore 排除，不会进入 Git。
for _env_file in (
    _BACKEND_DIR / ".env",
    _PROJECT_DIR / ".env",
    _PROJECT_DIR / "cybertown-eval.env",
    _PROJECT_DIR / "medical_home_assistant.env",
):
    load_dotenv(_env_file, override=False)

class Settings:
    """应用配置"""
    
    # API配置
    API_TITLE = "赛博小镇 API"
    API_VERSION = "1.0.0"
    API_HOST = "0.0.0.0"
    API_PORT = 8000
    
    # NPC配置
    NPC_UPDATE_INTERVAL = int(os.getenv("CYBERTOWN_NPC_UPDATE_INTERVAL", "30"))  # NPC状态更新间隔(秒)
    
    # LLM配置 (从环境变量读取)
    # HelloAgents 使用 OpenAI 兼容接口，DeepSeek、Qwen 等服务只需要切换
    # provider、model 和 base_url，不需要改 NPC Agent 代码。
    _configured_profile = os.getenv("MODEL_PROFILE", "").strip().lower()
    # 本项目目录存在 OPENAI_API_KEY 且未显式指定 profile 时优先走官方 OpenAI。
    # 显式设置 MODEL_PROFILE=deepseek 或 MODEL_PROFILE=local 可保留其它路径。
    MODEL_PROFILE: str = _configured_profile or (
        "official_openai" if os.getenv("OPENAI_API_KEY") else "deepseek"
    )
    _is_official_openai = MODEL_PROFILE in ("official_openai", "openai_official")
    _is_local_profile = MODEL_PROFILE in (
        "aup_local", "local", "local_small", "local_h100", "qwen8b"
    )
    _is_h100_profile = MODEL_PROFILE in ("local_h100", "qwen8b")
    LLM_PROVIDER: str = os.getenv(
        "LLM_PROVIDER",
        "openai" if (_is_local_profile or _is_official_openai) else "deepseek",
    ).strip().lower()
    LLM_MODEL_ID: str = os.getenv(
        "LLM_MODEL_ID",
        os.getenv("OPENAI_MODEL", "gpt-4o-mini") if _is_official_openai
        else (
            "Qwen/Qwen3-8B" if _is_h100_profile
            else ("Qwen/Qwen2.5-1.5B-Instruct" if _is_local_profile else "deepseek-chat")
        ),
    )
    LLM_API_KEY: Optional[str] = (
        os.getenv("LLM_API_KEY")
        or (os.getenv("OPENAI_API_KEY") if _is_official_openai else None)
        or os.getenv("DEEPSEEK_API_KEY")
        or ("local" if _is_local_profile else None)
    )
    LLM_BASE_URL: str = os.getenv(
        "LLM_BASE_URL",
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1") if _is_official_openai
        else ("http://127.0.0.1:8001/v1" if _is_local_profile else "https://api.deepseek.com"),
    )
    LLM_TIMEOUT: int = int(os.getenv("LLM_TIMEOUT", "120"))

    # 实验开关：on 使用 WorkingMemory/SQLite/Qdrant，off 完全禁用长期记忆
    MEMORY_MODE: str = os.getenv("MEMORY_MODE", "on").strip().lower()

    # 实验开关：允许模型在回复里附带世界动作提议（提议必须经 actions.py 校验）
    # 默认 off，保证已有实验的 prompt 与行为可复现
    ACTION_PROPOSAL: str = os.getenv("ACTION_PROPOSAL", "off").strip().lower()

    # 实验开关：是否启用可追溯记忆账本（来源 / 可信度 / 纠正 / 遗忘 / 合并）
    # 默认 off，保证归档实验的 prompt 与行为完全不变
    MEMORY_LEDGER: str = os.getenv("MEMORY_LEDGER", "off").strip().lower()
    # 账本注入 prompt 时的可信度下限：低于此值的记忆不会进入上下文
    MEMORY_MIN_CREDIBILITY: float = float(os.getenv("MEMORY_MIN_CREDIBILITY", "0.5"))

    # 启动时是否立即调用模型生成一轮 NPC 环境对话。远端部署通常关闭，
    # 让健康检查和治理 API 先可用，并把模型调用留给显式聊天或定时任务。
    STARTUP_BATCH: str = os.getenv("CYBERTOWN_STARTUP_BATCH", "on").strip().lower()

    # 治理与复现标识
    HARDWARE_PROFILE: str = os.getenv("CYBERTOWN_HARDWARE_PROFILE", "").strip()
    GOVERNANCE_POLICY_VERSION: str = os.getenv(
        "CYBERTOWN_POLICY_VERSION", "cybertown-governance-1.1"
    ).strip()

    # 是否允许 NPC 在回复里用 <<RELATION {json}>> 提议改变 NPC 间关系
    # 默认 off：小模型产出这种标记的可靠性很低，开着只是多一层可观测性
    RELATION_FROM_DIALOGUE: str = os.getenv("RELATION_FROM_DIALOGUE", "off").strip().lower()
    # 后端启动时是否从 Neo4j 回灌关系图
    RELATION_RESTORE_ON_START: str = os.getenv("RELATION_RESTORE_ON_START", "on").strip().lower()

    # CORS配置
    CORS_ORIGINS = ["*"]  # 生产环境应限制具体域名

    @classmethod
    def validate(cls):
        """验证配置"""
        if not cls.LLM_API_KEY:
            print(f"⚠️  警告: 未设置 {cls.LLM_PROVIDER} API 密钥")
            if cls.MODEL_PROFILE in ("official_openai", "openai_official"):
                print("   请在项目根目录 cybertown-eval.env 中配置 OPENAI_API_KEY")
            else:
                print("   请在项目环境中配置 LLM_API_KEY 或对应供应商密钥")
            return False

        print(f"✅ LLM配置:")
        print(f"   提供商: {cls.LLM_PROVIDER}")
        print(f"   模型配置: {cls.MODEL_PROFILE}")
        print(f"   模型: {cls.LLM_MODEL_ID}")
        print(f"   服务地址: {cls.LLM_BASE_URL}")
        print(f"   记忆模式: {cls.MEMORY_MODE}")
        print(f"   治理策略: {cls.GOVERNANCE_POLICY_VERSION}")
        if cls.HARDWARE_PROFILE:
            print(f"   硬件标签: {cls.HARDWARE_PROFILE}")
        return True

settings = Settings()
