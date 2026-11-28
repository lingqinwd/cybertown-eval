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
    "schema_version": "3.0", "town_id": "mistline-town", "name": "晨雾镇",
    "tagline": "让每一次对话都能回到同一个可验证的世界",
    "map": {"id": "mistline-hub", "display_name": "晨雾镇协作中枢", "size": [15, 10], "spawn": [1, 8], "districts": []},
    "props": [], "items": [], "npc_profiles": {},
}


def validate_catalog(value: Dict[str, Any]) -> Dict[str, Any]:
    """检查世界目录的引用完整性，避免内容扩展悄悄破坏运行时契约。"""
    errors: list[str] = []
    warnings: list[str] = []
    map_data = value.get("map") if isinstance(value.get("map"), dict) else {}
    districts = map_data.get("districts") if isinstance(map_data.get("districts"), list) else []
    district_ids = [str(item.get("id")) for item in districts if isinstance(item, dict) and item.get("id")]
    if len(district_ids) != len(set(district_ids)):
        errors.append("街区 id 必须唯一")
    if not district_ids:
        warnings.append("目录没有街区")

    prop_ids = []
    for prop in value.get("props") or []:
        if not isinstance(prop, dict):
            errors.append("道具必须是对象")
            continue
        if prop.get("id"):
            prop_ids.append(str(prop["id"]))
        if prop.get("district") not in district_ids:
            errors.append(f"道具 {prop.get('id', '<unknown>')} 引用了未知街区")
    if len(prop_ids) != len(set(prop_ids)):
        errors.append("道具 id 必须唯一")

    item_ids = [str(item.get("id")) for item in value.get("items") or []
                if isinstance(item, dict) and item.get("id")]
    if len(item_ids) != len(set(item_ids)):
        errors.append("物品 id 必须唯一")

    profiles = value.get("npc_profiles") if isinstance(value.get("npc_profiles"), dict) else {}
    for name, profile in profiles.items():
        if not isinstance(profile, dict):
            errors.append(f"NPC {name} profile 必须是对象")
        elif profile.get("district") not in district_ids:
            errors.append(f"NPC {name} 引用了未知街区")
    if not profiles:
        warnings.append("目录没有 NPC profile")

    return {"valid": not errors, "errors": errors, "warnings": warnings,
            "counts": {"districts": len(district_ids), "props": len(prop_ids),
                       "items": len(item_ids), "npcs": len(profiles)}}


def _load() -> Dict[str, Any]:
    try:
        value = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("目录必须是 JSON 对象")
        for key in ("schema_version", "town_id", "name", "map", "props", "items", "npc_profiles"):
            if key not in value:
                raise ValueError(f"目录缺少 {key}")
        validation = validate_catalog(value)
        if not validation["valid"]:
            raise ValueError("目录引用不完整: " + "; ".join(validation["errors"]))
        return value
    except (OSError, ValueError, json.JSONDecodeError):
        return copy.deepcopy(_FALLBACK)


def get_catalog() -> Dict[str, Any]:
    """返回带摘要的深拷贝目录，不允许调用方修改缓存。"""
    value = _load()
    result = copy.deepcopy(value)
    result["catalog_hash"] = stable_hash(value)
    result["catalog_file"] = str(CATALOG_FILE)
    result["validation"] = validate_catalog(value)
    return result


def catalog_hash() -> str:
    return str(get_catalog()["catalog_hash"])


def npc_profile(name: str) -> Dict[str, Any]:
    profiles = get_catalog().get("npc_profiles") or {}
    return copy.deepcopy(profiles.get(name) or {})


def item_catalog() -> list[Dict[str, Any]]:
    return copy.deepcopy(get_catalog().get("items") or [])
