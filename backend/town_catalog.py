"""晨雾镇的数据目录。

地图、地标、道具和 NPC 的展示信息集中在 ``data/town_manifest.json``。
目录是只读输入，后端通过 SHA-256 摘要把它绑定到治理状态，便于报告和跨算力回放
确认“同一套世界定义”确实被使用。
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict

from governance import stable_hash

CATALOG_FILE = Path(__file__).resolve().parent.parent / "data" / "town_manifest.json"

_FALLBACK: Dict[str, Any] = {
    "schema_version": "2.0", "town_id": "mistline-town", "name": "晨雾镇",
    "tagline": "让每一次对话都能回到同一个可验证的世界",
    "map": {"id": "mistline-hub", "display_name": "晨雾镇协作中枢", "size": [15, 10], "spawn": [1, 8], "districts": []},
    "props": [], "items": [], "npc_profiles": {},
}


def _load() -> Dict[str, Any]:
    try:
        value = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("目录必须是 JSON 对象")
        for key in ("schema_version", "town_id", "name", "map", "props", "items", "npc_profiles"):
            if key not in value:
                raise ValueError(f"目录缺少 {key}")
        return value
    except (OSError, ValueError, json.JSONDecodeError):
        return copy.deepcopy(_FALLBACK)


def get_catalog() -> Dict[str, Any]:
    """返回带摘要的深拷贝目录，不允许调用方修改缓存。"""
    value = _load()
    result = copy.deepcopy(value)
    result["catalog_hash"] = stable_hash(value)
    result["catalog_file"] = str(CATALOG_FILE)
    return result


def catalog_hash() -> str:
    return str(get_catalog()["catalog_hash"])


def npc_profile(name: str) -> Dict[str, Any]:
    profiles = get_catalog().get("npc_profiles") or {}
    return copy.deepcopy(profiles.get(name) or {})


def item_catalog() -> list[Dict[str, Any]]:
    return copy.deepcopy(get_catalog().get("items") or [])
