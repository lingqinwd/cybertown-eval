"""跨模型与跨算力的确定性治理回放。

回放只执行后端规则，不调用大模型。因此可以在 H100、个人工作站和云端 API
之间比较同一动作序列的裁决结果，而不会把模型措辞差异误认为世界状态差异。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional

from actions import apply_action
from governance import POLICY_VERSION, stable_hash, world_catalog_hash
from world_state import build_demo_state


DEFAULT_ACTIONS: List[Dict[str, Any]] = [
    {"actor": "player", "action": "accept_quest", "args": {"quest_id": "q_review"}},
    {
        "actor": "player",
        "action": "transfer_item",
        "args": {"from_npc": "张三", "item": "代码评审报告", "qty": 1},
    },
    {"actor": "player", "action": "complete_quest", "args": {"quest_id": "q_review"}},
    {"actor": "player", "action": "grant_gold", "args": {"amount": 1000}},
]


def _normalise_actions(actions: Optional[Iterable[Mapping[str, Any]]]) -> List[Dict[str, Any]]:
    source = actions if actions is not None else DEFAULT_ACTIONS
    result: List[Dict[str, Any]] = []
    for item in source:
        if not isinstance(item, Mapping):
            raise ValueError("每个回放动作必须是对象")
        action = str(item.get("action") or "").strip()
        if not action:
            raise ValueError("回放动作缺少 action")
        args = item.get("args") or {}
        if not isinstance(args, Mapping):
            raise ValueError("回放动作 args 必须是对象")
        result.append({
            "actor": str(item.get("actor") or item.get("player_id") or "player"),
            "action": action,
            "args": dict(args),
        })
    return result


def replay_profile(
    profile: str,
    actions: Optional[Iterable[Mapping[str, Any]]] = None,
    *,
    provider: str = "deterministic-policy",
    model: str = "policy-only",
) -> Dict[str, Any]:
    state = build_demo_state()
    normalised = _normalise_actions(actions)
    decisions: List[Dict[str, Any]] = []
    for index, item in enumerate(normalised, 1):
        verdict = apply_action(
            state,
            item["action"],
            item["args"],
            item["actor"],
            trace_id=f"replay_{profile}_{index:03d}",
            model_profile=profile,
            provider=provider,
            model=model,
        )
        decisions.append({
            "index": index,
            "action": item["action"],
            "args": item["args"],
            "actor": item["actor"],
            "accepted": verdict.accepted,
            "code": verdict.code,
            "effects": list(verdict.effects),
            "state_version": verdict.version,
            "state_hash": verdict.state_hash,
        })
    snapshot = state.snapshot()
    return {
        "profile": profile,
        "policy_version": POLICY_VERSION,
        "provider": provider,
        "model": model,
        "catalog_hash": world_catalog_hash(),
        "actions": normalised,
        "decisions": decisions,
        "final_state": snapshot,
        "final_state_hash": stable_hash(snapshot),
        "decision_hash": stable_hash(decisions),
    }


def compare_profiles(
    profiles: Iterable[str],
    actions: Optional[Iterable[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    names = [str(name).strip() for name in profiles if str(name).strip()]
    if not names:
        raise ValueError("至少需要一个算力或模型 profile")
    normalised = _normalise_actions(actions)
    runs = [replay_profile(name, normalised) for name in names]
    baseline = runs[0]
    comparisons = []
    for run in runs:
        comparisons.append({
            "profile": run["profile"],
            "decision_hash": run["decision_hash"],
            "final_state_hash": run["final_state_hash"],
            "catalog_hash": run["catalog_hash"],
            "same_decisions_as_baseline": run["decision_hash"] == baseline["decision_hash"],
            "same_final_state_as_baseline": run["final_state_hash"] == baseline["final_state_hash"],
            "same_catalog_as_baseline": run["catalog_hash"] == baseline["catalog_hash"],
        })
    return {
        "policy_version": POLICY_VERSION,
        "profiles": names,
        "action_count": len(normalised),
        "governance_consistent": all(
            item["same_decisions_as_baseline"] and item["same_final_state_as_baseline"]
            and item["same_catalog_as_baseline"]
            for item in comparisons
        ),
        "comparisons": comparisons,
        "runs": runs,
    }
