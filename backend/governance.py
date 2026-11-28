"""可治理叙事的通用审计与复现基础设施。

本模块把一次叙事运行拆成可验证的证据事件。它不保存密钥和完整提示词，
而是保存稳定哈希、来源、策略版本、模型/硬件标签以及决定性结果，支持：

* 跨模型、跨算力比较同一治理策略是否给出相同裁决；
* 从输入、模型提议、规则裁决到状态变化建立可追溯链；
* 对规则层结果做离线回放，而不需要再次调用模型。

所有文件都落在项目自己的 ``backend/logs`` 目录或调用方明确提供的目录中。
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional


POLICY_VERSION = "cybertown-governance-1.1"
TRACE_SCHEMA_VERSION = 1


def _json_default(value: Any) -> str:
    return str(value)


def canonical_json(value: Any) -> str:
    """返回跨 Python 进程稳定的 JSON 表示。"""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=_json_default,
        allow_nan=False,
    )


def stable_hash(value: Any) -> str:
    """对 JSON 语义求 SHA-256，不依赖字典插入顺序。"""
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def world_catalog_hash() -> str:
    """读取当前世界目录摘要，绑定每条证据到同一版地图与角色定义。"""
    catalog_file = Path(__file__).resolve().parent.parent / "data" / "town_manifest.json"
    try:
        return stable_hash(json.loads(catalog_file.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return ""


def new_trace_id(prefix: str = "tr") -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _is_secret_key(key: str) -> bool:
    lowered = key.lower()
    return any(token in lowered for token in (
        "api_key", "apikey", "token", "secret", "password", "authorization",
        "proxy", "private_key",
    ))


def sanitize(value: Any, *, max_text: int = 600, depth: int = 0) -> Any:
    """递归清理审计载荷，避免把凭据或超长文本写进日志。"""
    if depth > 5:
        return "<depth-limit>"
    if isinstance(value, Mapping):
        clean: Dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key)
            clean[key_text] = "<redacted>" if _is_secret_key(key_text) else sanitize(
                item, max_text=max_text, depth=depth + 1
            )
        return clean
    if isinstance(value, (list, tuple, set)):
        return [sanitize(item, max_text=max_text, depth=depth + 1) for item in value]
    if isinstance(value, str) and len(value) > max_text:
        return value[:max_text] + "…"
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def hardware_profile() -> str:
    """返回不含敏感信息的硬件标签。

    服务器部署可通过 ``CYBERTOWN_HARDWARE_PROFILE`` 显式标记 H100、4090D 或
    本地工作站。没有标签时使用操作系统和机器架构，避免虚构 GPU 型号。
    """
    explicit = os.getenv("CYBERTOWN_HARDWARE_PROFILE", "").strip()
    if explicit:
        return explicit
    return f"{platform.system()}-{platform.machine()}"


def runtime_identity(
    *,
    model_profile: str = "unknown",
    provider: str = "unknown",
    model: str = "unknown",
    policy_version: str = POLICY_VERSION,
) -> Dict[str, str]:
    return {
        "policy_version": policy_version,
        "model_profile": model_profile or "unknown",
        "provider": provider or "unknown",
        "model": model or "unknown",
        "hardware_profile": hardware_profile(),
    }


@dataclass
class DecisionEnvelope:
    """一次后端裁决的可比较摘要。"""

    trace_id: str
    decision_id: str
    policy_version: str
    model_profile: str
    hardware_profile: str
    action: str
    code: str
    accepted: bool
    state_version_before: int
    state_version_after: int
    state_hash: str
    effects: List[str] = field(default_factory=list)
    evidence_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class GovernanceRecorder:
    """追加式、带链哈希的 JSONL 证据记录器。"""

    def __init__(self, path: Optional[Path] = None):
        default_dir = Path(__file__).resolve().parent / "logs"
        self.path = Path(path) if path else default_dir / (
            "governance_trace_" + datetime.now().strftime("%Y-%m-%d") + ".jsonl"
        )
        self._lock = threading.RLock()
        self._last_hash = ""
        self._load_last_hash()

    def _load_last_hash(self) -> None:
        if not self.path.exists():
            return
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    if not line.strip():
                        continue
                    item = json.loads(line)
                    self._last_hash = str(item.get("chain_hash") or self._last_hash)
        except (OSError, ValueError, TypeError):
            self._last_hash = ""

    def record(
        self,
        kind: str,
        *,
        trace_id: Optional[str] = None,
        source: str = "backend",
        payload: Optional[Mapping[str, Any]] = None,
        parent_ids: Iterable[str] = (),
        identity: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        identity_data = dict(identity or {})
        safe_payload = sanitize(dict(payload or {}))
        event: Dict[str, Any] = {
            "schema_version": TRACE_SCHEMA_VERSION,
            "event_id": f"ev_{uuid.uuid4().hex}",
            "trace_id": trace_id or new_trace_id(),
            "parent_ids": [str(item) for item in parent_ids if item],
            "at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "kind": str(kind),
            "source": str(source),
            "policy_version": str(identity_data.get("policy_version") or POLICY_VERSION),
            "model_profile": str(identity_data.get("model_profile") or "unknown"),
            "provider": str(identity_data.get("provider") or "unknown"),
            "model": str(identity_data.get("model") or "unknown"),
            "hardware_profile": str(identity_data.get("hardware_profile") or hardware_profile()),
            "catalog_hash": world_catalog_hash(),
            "payload": safe_payload,
            "payload_hash": stable_hash(safe_payload),
            "previous_hash": self._last_hash,
        }
        event["chain_hash"] = stable_hash(event)
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(canonical_json(event) + "\n")
            self._last_hash = event["chain_hash"]
        return event

    def read(self, trace_id: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        result: List[Dict[str, Any]] = []
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    if not line.strip():
                        continue
                    item = json.loads(line)
                    if trace_id and item.get("trace_id") != trace_id:
                        continue
                    result.append(item)
                    if len(result) >= max(1, int(limit)):
                        break
        except (OSError, ValueError, TypeError):
            return result
        return result

    def describe(self) -> Dict[str, Any]:
        return {
            "schema_version": TRACE_SCHEMA_VERSION,
            "policy_version": POLICY_VERSION,
            "path": str(self.path),
            "last_chain_hash": self._last_hash,
            "catalog_hash": world_catalog_hash(),
            "events": len(self.read(limit=1000000)),
        }

    def validate(self, trace_id: Optional[str] = None) -> Dict[str, Any]:
        """验证 JSONL 证据链的前后哈希关系。"""
        all_events = self.read(limit=1000000)
        events = [item for item in all_events if not trace_id or item.get("trace_id") == trace_id]
        previous = ""
        checked = 0
        errors: List[str] = []
        for index, item in enumerate(events):
            expected = item.get("chain_hash")
            body = dict(item)
            body.pop("chain_hash", None)
            if not trace_id and item.get("previous_hash", "") != previous:
                errors.append(f"{item.get('event_id')}: previous_hash 不匹配")
            if expected != stable_hash(body):
                errors.append(f"{item.get('event_id')}: chain_hash 不匹配")
            previous = str(expected or "")
            checked += 1
        return {
            "valid": not errors,
            "checked": checked,
            "errors": errors,
            "trace_id": trace_id,
        }


_RECORDER: Optional[GovernanceRecorder] = None
_RECORDER_LOCK = threading.Lock()


def get_governance_recorder() -> GovernanceRecorder:
    global _RECORDER
    if _RECORDER is None:
        with _RECORDER_LOCK:
            if _RECORDER is None:
                _RECORDER = GovernanceRecorder()
    return _RECORDER
