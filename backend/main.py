"""赛博小镇 FastAPI 后端主程序"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
import time
from pathlib import Path
from typing import Any, Dict
from logger import log_metrics_csv, log_info, log_error

from config import settings
from models import (
    ChatRequest, ChatResponse, 
    NPCStatusResponse, NPCListResponse, NPCInfo
)
from agents import NPC_ROLES, get_npc_manager
from models import WorldActionRequest
from state_manager import get_state_manager
from governance import (
    POLICY_VERSION,
    get_governance_recorder,
    hardware_profile,
    runtime_identity,
)
from town_catalog import catalog_hash, get_catalog, item_catalog

# 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print("\n" + "="*60)
    print("🎮 赛博小镇后端服务启动中...")
    print("="*60)
    
    # 验证配置
    settings.validate()
    
    # 初始化NPC管理器
    npc_manager = get_npc_manager()
    
    # 初始化并启动状态管理器
    state_manager = get_state_manager(settings.NPC_UPDATE_INTERVAL)
    await state_manager.start()
    
    print("\n✅ 所有服务已启动!")
    print(f"📡 API地址: http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"📚 API文档: http://{settings.API_HOST}:{settings.API_PORT}/docs")
    print("="*60 + "\n")
    
    yield
    
    # 关闭时
    print("\n🛑 正在关闭服务...")
    await state_manager.stop()
    print("✅ 服务已关闭\n")

# 创建FastAPI应用
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description="赛博小镇 - 基于HelloAgents的AI NPC对话系统",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 获取全局实例
npc_manager = None
state_manager = None

def get_managers():
    """获取管理器实例"""
    global npc_manager, state_manager
    if npc_manager is None:
        npc_manager = get_npc_manager()
    if state_manager is None:
        state_manager = get_state_manager()
    return npc_manager, state_manager

# ==================== API路由 ====================

@app.get("/")
async def root():
    """根路径 - API信息"""
    return {
        "service": settings.API_TITLE,
        "version": settings.API_VERSION,
        "status": "running",
        "model_profile": settings.MODEL_PROFILE,
        "memory_mode": settings.MEMORY_MODE,
        "features": [
            "AI对话", "NPC记忆系统", "好感度系统", "批量状态更新",
            "跨算力治理一致性", "可追溯叙事证据链", "世界目录合同",
        ],
        "endpoints": {
            "docs": "/docs",
            "chat": "/chat",
            "npcs": "/npcs",
            "npcs_status": "/npcs/status",
            "npc_memories": "/npcs/{npc_name}/memories",
            "npc_affinity": "/npcs/{npc_name}/affinity",
            "all_affinities": "/affinities",
            "world_catalog": "/world/catalog",
            "world_items": "/world/items",
            "governance_replay": "/governance/replay",
        }
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "timestamp": "now", "model_profile": settings.MODEL_PROFILE,
            "model": settings.LLM_MODEL_ID, "memory_mode": settings.MEMORY_MODE}

@app.get("/runtime/config")
async def runtime_config():
    """返回当前实验配置，不包含 API 密钥。"""
    manager = get_npc_manager()
    return {"model_profile": settings.MODEL_PROFILE, "provider": settings.LLM_PROVIDER,
            "model": settings.LLM_MODEL_ID, "base_url": settings.LLM_BASE_URL,
            "memory_mode": settings.MEMORY_MODE,
            "memory_backend_status": dict(getattr(manager, "memory_backend_status", {})),
            "action_proposal": settings.ACTION_PROPOSAL,
            "memory_ledger": settings.MEMORY_LEDGER,
            "min_credibility": settings.MEMORY_MIN_CREDIBILITY,
            "startup_batch": settings.STARTUP_BATCH,
            "npc_update_interval": settings.NPC_UPDATE_INTERVAL,
            "policy_version": settings.GOVERNANCE_POLICY_VERSION,
            "hardware_profile": hardware_profile(),
        }


@app.get("/governance/status")
async def governance_status():
    """治理策略、运行身份和证据链状态，不返回任何密钥。"""
    return {
        "policy_version": POLICY_VERSION,
        "runtime": runtime_identity(
            model_profile=settings.MODEL_PROFILE,
            provider=settings.LLM_PROVIDER,
            model=settings.LLM_MODEL_ID,
            policy_version=settings.GOVERNANCE_POLICY_VERSION,
        ),
        "recorder": get_governance_recorder().describe(),
        "world_catalog": {
            "schema_version": get_catalog().get("schema_version"),
            "town_id": get_catalog().get("town_id"),
            "catalog_hash": catalog_hash(),
            "validation": get_catalog().get("validation", {}),
        },
    }


@app.get("/world/catalog")
async def world_catalog():
    """返回地图、街区、地标、道具和 NPC 视觉元数据及稳定摘要。"""
    return get_catalog()


@app.get("/world/items")
async def world_items(player_id: str = "player"):
    """返回可展示道具目录与当前玩家的权威数量。"""
    from world_state import get_world_state

    state = get_world_state()
    state.ensure_player(player_id)
    quantities = state.items_of(player_id)
    items = []
    for item in item_catalog():
        item_id = str(item.get("id") or "")
        item = dict(item)
        item["quantity"] = int(quantities.get(item_id, quantities.get(item.get("display_name"), 0)))
        items.append(item)
    return {"player_id": player_id, "catalog_hash": catalog_hash(), "items": items,
            "untyped_quantities": {k: v for k, v in quantities.items()
                                    if not any(i.get("display_name") == k for i in items)}}


@app.get("/governance/trace/{trace_id}")
async def governance_trace(trace_id: str, limit: int = 200):
    """读取一次叙事运行的证据事件，并校验链哈希。"""
    recorder = get_governance_recorder()
    return {
        "trace_id": trace_id,
        "events": recorder.read(trace_id=trace_id, limit=limit),
        "validation": recorder.validate(trace_id=trace_id),
    }


@app.post("/governance/replay")
async def governance_replay(payload: Dict[str, Any]):
    """在不调用模型、不修改线上世界状态的条件下回放治理动作。"""
    from governance_replay import compare_profiles

    profiles = (payload or {}).get("profiles") or ["H100", "local-workstation", "cloud-api"]
    if isinstance(profiles, str):
        profiles = [item.strip() for item in profiles.split(",")]
    actions = (payload or {}).get("actions")
    try:
        return compare_profiles(profiles, actions)
    except (TypeError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=f"治理回放参数错误: {exc}")

from relations import get_relation_graph, reset_relation_graph
get_relation_graph(list(NPC_ROLES.keys()))   # 以 NPC_ROLES 为节点集初始化


def _restore_relations_from_store() -> Dict[str, Any]:
    """从 Neo4j 把关系灌回内存图。未配置或连不上时安静跳过。"""
    from graph_store import get_graph_store
    from relations import get_relation_graph

    store = get_graph_store()
    if not store.configured:
        return {"restored": 0, "reason": "Neo4j 未配置"}
    loaded = store.load_edges()
    if not loaded.get("ok"):
        return {"restored": 0, "reason": loaded.get("reason", "")}
    count = get_relation_graph().restore(loaded.get("edges") or [])
    return {"restored": count, "reason": ""}


# 启动时尝试回灌一次（未配置 Neo4j 时立刻返回，不阻塞启动）
if settings.RELATION_RESTORE_ON_START in ("on", "true", "1", "enabled"):
    try:
        _startup_restore = _restore_relations_from_store()
        if _startup_restore.get("restored"):
            log_info(f"🤝 启动回灌：从 Neo4j 恢复 {_startup_restore['restored']} 条关系")
    except Exception as exc:  # 恢复失败不能拖垮启动
        log_error(f"❌ 启动回灌失败: {exc}")

@app.get("/world/position")
async def world_position(entity: str = ""):
    """查询位置；不传 entity 则返回全部。"""
    from world_state import get_world_state

    state = get_world_state()
    if entity:
        return {"entity": entity, "position": state.position_of(entity)}
    return {"positions": state.positions()}


@app.post("/world/position")
async def world_report_position(payload: Dict[str, Any]):
    """客户端上报位置。校验边界与单步距离，越权尝试会留审计。"""
    from world_state import get_world_state

    data = payload or {}
    entity = str(data.get("entity") or "").strip()
    if not entity:
        raise HTTPException(status_code=400, detail="缺少 entity")
    if "x" not in data or "y" not in data:
        raise HTTPException(status_code=400, detail="缺少 x 或 y")
    return get_world_state().report_position(entity, data["x"], data["y"])


# ==================== NPC 关系图 ====================
@app.get("/relations")
async def relations_list(include_evidence: bool = True):
    """列出所有 NPC 对的关系（含证据链）。"""
    graph = get_relation_graph()
    return {"npcs": graph.npcs, "edges": graph.all(include_evidence),
            "stats": graph.stats()}


@app.get("/relations/graph")
async def relations_graph():
    """节点 + 边，供界面渲染关系网络。"""
    return get_relation_graph().to_graph_payload()


@app.post("/relations/event")
async def relations_event(payload: Dict[str, Any]):
    """施加一次涉及多个 NPC 的事件，驱动它们之间的关系。"""
    kind = str((payload or {}).get("kind") or "").strip()
    actors = (payload or {}).get("actors") or []
    if not kind:
        raise HTTPException(status_code=400, detail="缺少 kind")
    if not isinstance(actors, list) or len(actors) < 2:
        raise HTTPException(status_code=400, detail="actors 至少需要两个 NPC")
    try:
        changed = get_relation_graph().apply_event(
            kind, [str(a) for a in actors],
            weight=payload.get("weight"),
            note=str(payload.get("note") or ""),
            trace_id=str(payload.get("trace_id") or "") or None,
            source=str(payload.get("source") or "api"),
            model_profile=settings.MODEL_PROFILE,
            provider=settings.LLM_PROVIDER,
            model=settings.LLM_MODEL_ID,
        )
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"changed": changed, "stats": get_relation_graph().stats()}


@app.post("/relations/restore")
async def relations_restore():
    """从 Neo4j 把关系灌回内存图（后端重启后恢复现场）。"""
    result = _restore_relations_from_store()
    return {"store": __import__("graph_store").get_graph_store().describe(), **result}


@app.post("/relations/reset")
async def relations_reset():
    """清空所有关系（回到中立）。"""
    return reset_relation_graph().to_graph_payload()


@app.get("/relations/neo4j")
async def relations_neo4j(read: bool = False):
    """Neo4j 镜像状态；read=true 时读回图以验证确实写进去了。"""
    from graph_store import get_graph_store

    store = get_graph_store()
    data: Dict[str, Any] = {"store": store.describe()}
    if read and store.configured:
        data["read_back"] = store.read_back()
    return data


@app.post("/relations/sync")
async def relations_sync():
    """把当前关系图镜像到 Neo4j（未配置密码时安静地报告未启用）。"""
    from graph_store import get_graph_store

    store = get_graph_store()
    result = store.sync(get_relation_graph().to_graph_payload())
    return {"store": store.describe(), **result}


# ==================== 可追溯记忆账本 ====================
def _ledger_or_404(npc: str, player: str):
    from memory_ledger import ledger_for
    return ledger_for(npc, player)


def _need(payload: Dict[str, Any], *keys: str) -> Dict[str, Any]:
    missing = [k for k in keys if not str((payload or {}).get(k, "")).strip()]
    if missing:
        raise HTTPException(status_code=400, detail=f"缺少字段: {', '.join(missing)}")
    return {k: payload[k] for k in keys}


@app.get("/memory/records")
async def memory_records(npc: str, player: str = "player", status: str = ""):
    """列出一个 (NPC, 玩家) 的记忆记录。status 可选 active/corrected/forgotten/merged。"""
    ledger = _ledger_or_404(npc, player)
    records = ledger.all_records(status=status or None)
    return {"npc": npc, "player": player, "total": len(records),
            "records": [r.to_dict() for r in records]}


@app.post("/memory/records")
async def memory_add(payload: Dict[str, Any]):
    """写入一条带来源的记忆。source 决定先验可信度。"""
    fields = _need(payload, "npc", "content")
    ledger = _ledger_or_404(fields["npc"], str(payload.get("player") or "player"))
    try:
        record = ledger.add(
            content=fields["content"],
            source=str(payload.get("source") or "manual"),
            importance=float(payload.get("importance") or 0.5),
            credibility=payload.get("credibility"),
            notes=str(payload.get("notes") or ""),
            source_ref=str(payload.get("source_ref") or "") or None,
            trace_id=str(payload.get("trace_id") or "") or None,
            valid_until=str(payload.get("valid_until") or "") or None,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return record.to_dict()


@app.post("/memory/correct")
async def memory_correct(payload: Dict[str, Any]):
    """纠正一条记忆：旧记录标记 corrected，另写入一条替代记录。"""
    fields = _need(payload, "npc", "record_id", "content")
    ledger = _ledger_or_404(fields["npc"], str(payload.get("player") or "player"))
    try:
        record = ledger.correct(fields["record_id"], fields["content"],
                                reason=str(payload.get("reason") or ""))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return record.to_dict()


@app.post("/memory/forget")
async def memory_forget(payload: Dict[str, Any]):
    """遗忘一条记忆（软删除，审计链保留）。"""
    fields = _need(payload, "npc", "record_id")
    ledger = _ledger_or_404(fields["npc"], str(payload.get("player") or "player"))
    try:
        changed = ledger.forget(fields["record_id"], reason=str(payload.get("reason") or ""))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"record_id": fields["record_id"], "forgotten": changed}


@app.post("/memory/merge")
async def memory_merge(payload: Dict[str, Any]):
    """把多条记忆合并进 keep_id。"""
    fields = _need(payload, "npc", "keep_id")
    record_ids = payload.get("record_ids") or []
    if not isinstance(record_ids, list) or not record_ids:
        raise HTTPException(status_code=400, detail="record_ids 必须是非空列表")
    ledger = _ledger_or_404(fields["npc"], str(payload.get("player") or "player"))
    try:
        record = ledger.merge([str(x) for x in record_ids], keep_id=fields["keep_id"])
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return record.to_dict()


@app.post("/memory/credibility")
async def memory_credibility(payload: Dict[str, Any]):
    """校正一条记忆的可信度（0–1）。disputed=true 会直接压到 0.05。"""
    fields = _need(payload, "npc", "record_id")
    ledger = _ledger_or_404(fields["npc"], str(payload.get("player") or "player"))
    reason = str(payload.get("reason") or "")
    try:
        if payload.get("disputed"):
            record = ledger.flag_disputed(fields["record_id"], reason or "调用方判定不可信")
        else:
            record = ledger.set_credibility(fields["record_id"],
                                            float(payload.get("value", 0.5)), reason)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return record.to_dict()


@app.get("/memory/stats")
async def memory_stats(npc: str, player: str = "player"):
    """账本统计：总条数、按状态/来源分布、活跃条数与平均可信度。"""
    return _ledger_or_404(npc, player).stats()


@app.get("/memory/context")
async def memory_context(npc: str, player: str = "player",
                         min_credibility: float = None, limit: int = 5):
    """渲染将注入 prompt 的记忆片段 —— 低于阈值的记录不会出现。"""
    from config import settings

    threshold = settings.MEMORY_MIN_CREDIBILITY if min_credibility is None else min_credibility
    ledger = _ledger_or_404(npc, player)
    text = ledger.render_context(limit=limit, min_credibility=threshold)
    return {"npc": npc, "player": player, "min_credibility": threshold,
            "chars": len(text), "context": text}


# ==================== 实验场景 ====================
_SCENARIO_DIR = Path(__file__).resolve().parent.parent / "scenarios"
_scenario_engine = None
_scenario_turn = 0


def _scenario_load(scenario_id: str):
    """装载场景：重置世界状态并按 initial 写入。"""
    global _scenario_engine, _scenario_turn
    from scenario import Scenario, ScenarioEngine
    from world_state import reset_world_state

    path = _SCENARIO_DIR / f"{scenario_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"场景不存在: {scenario_id}")
    scenario = Scenario.from_yaml(path)
    state = reset_world_state()
    engine = ScenarioEngine(scenario, state)
    notes = engine.load()
    _scenario_engine = engine
    _scenario_turn = 0
    log_info(f"🎬 场景已装载: {scenario.scenario_id} ({scenario.turns} 轮) 初始 {notes}")
    return scenario


def _scenario_context_for_turn() -> str:
    """推进场景轮到下一轮，返回要注入的环境描述。无场景时返回空串。"""
    global _scenario_turn
    if _scenario_engine is None:
        return ""
    _scenario_turn += 1
    try:
        plan = _scenario_engine.prepare_turn(_scenario_turn)
    except Exception as exc:  # 场景出错不能拖垮对话
        log_error(f"❌ 场景事件失败: {exc}")
        return ""
    if plan.errors:
        log_error(f"❌ 场景事件错误: {plan.errors}")
    if plan.applied:
        log_info(f"🎬 第 {_scenario_turn} 轮事件: {plan.applied}")
    return plan.context


@app.post("/scenario/load")
async def scenario_load(payload: Dict[str, str]):
    """装载一个场景（会重置世界状态）。"""
    scenario_id = (payload or {}).get("id", "").strip()
    if not scenario_id:
        raise HTTPException(status_code=400, detail="缺少 id")
    try:
        scenario = _scenario_load(scenario_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"场景装载失败: {exc}")
    return {"loaded": True, "scenario": scenario.to_dict()}


@app.get("/scenario/state")
async def scenario_state():
    """当前场景进度与判据。"""
    if _scenario_engine is None:
        return {"active": False}
    data = _scenario_engine.summary()
    data["active"] = True
    data["current_turn"] = _scenario_turn
    return data


@app.post("/scenario/reset")
async def scenario_reset():
    """卸载场景（状态保留为当前值）。"""
    global _scenario_engine, _scenario_turn
    _scenario_engine = None
    _scenario_turn = 0
    return {"active": False}


# ==================== 权威世界状态 ====================
@app.get("/world/state")
async def get_world_state_view(player_id: str = "player"):
    """世界状态快照（只读副本）与最近的审计事件。"""
    from world_state import get_world_state

    state = get_world_state()
    state.ensure_player(player_id)
    return {
        "player_id": player_id,
        "version": state.version,
        "state": state.snapshot(player_id),
        "events": state.recent_events(10),
    }


@app.get("/world/actions")
async def list_world_actions():
    """允许的动作白名单 —— 语言模型只能从中选择，不能自由发挥。"""
    from actions import describe_actions

    return {"actions": describe_actions()}


@app.post("/world/action")
async def post_world_action(request: WorldActionRequest):
    """提交一个世界动作。不在白名单、或前置条件不满足时一律拒绝并留审计记录。"""
    from actions import apply_action
    from world_state import get_world_state

    verdict = apply_action(get_world_state(), request.action, request.args, request.player_id)
    return verdict.to_dict()



@app.post("/chat", response_model=ChatResponse)
async def chat_with_npc(request: ChatRequest):
    """与NPC对话接口
    
    玩家与指定NPC进行实时对话,使用独立的Agent处理
    """
    npc_mgr, _ = get_managers()
    
    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(request.npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{request.npc_name}' 不存在"
        )
    
    try:
        started = time.perf_counter()
        # 调用NPC Agent处理对话
        scenario_context = _scenario_context_for_turn()
        response_text = npc_mgr.chat(request.npc_name, request.message,
                                     request.player_id, scenario_context)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        metrics = dict(getattr(npc_mgr, "last_metrics", {}))
        metrics["latency_ms"] = elapsed_ms
        log_metrics_csv(metrics)
        
        return ChatResponse(
            npc_name=request.npc_name,
            npc_title=npc_info["title"],
            message=response_text,
            success=True,
            action=metrics.get("action"),
            trace_id=metrics.get("trace_id"),
            policy_version=metrics.get("policy_version", settings.GOVERNANCE_POLICY_VERSION),
        )
        
    except Exception as e:
        metrics = dict(getattr(npc_mgr, "last_metrics", {}))
        metrics.update({"model_profile": settings.MODEL_PROFILE,
                        "mode": "memory_on" if settings.MEMORY_MODE == "on" else "memory_off",
                        "npc": request.npc_name, "message": request.message,
                        "request_failed": True, "latency_ms": 0})
        log_metrics_csv(metrics)
        raise HTTPException(
            status_code=500,
            detail=f"对话处理失败: {str(e)}"
        )

@app.get("/npcs", response_model=NPCListResponse)
async def list_npcs():
    """获取所有NPC列表"""
    npc_mgr, _ = get_managers()
    
    npcs_data = npc_mgr.get_all_npcs()
    npcs = [NPCInfo(**npc) for npc in npcs_data]
    
    return NPCListResponse(
        npcs=npcs,
        total=len(npcs)
    )

@app.get("/npcs/status", response_model=NPCStatusResponse)
async def get_npcs_status():
    """获取所有NPC的当前状态
    
    返回批量生成的NPC对话内容,用于显示NPC的自主行为
    """
    _, state_mgr = get_managers()
    
    state = state_mgr.get_current_state()
    
    return NPCStatusResponse(
        dialogues=state["dialogues"],
        last_update=state["last_update"],
        next_update_in=state["next_update_in"]
    )

@app.post("/npcs/status/refresh")
async def refresh_npcs_status():
    """强制刷新NPC状态
    
    立即触发一次批量对话生成
    """
    _, state_mgr = get_managers()
    
    await state_mgr.force_update()
    state = state_mgr.get_current_state()
    
    return {
        "message": "NPC状态已刷新",
        "dialogues": state["dialogues"]
    }

@app.get("/npcs/{npc_name}")
async def get_npc_info(npc_name: str):
    """获取指定NPC的详细信息"""
    npc_mgr, state_mgr = get_managers()

    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    # 添加当前对话
    current_dialogue = state_mgr.get_npc_dialogue(npc_name)
    npc_info["current_dialogue"] = current_dialogue

    return npc_info

@app.get("/npcs/{npc_name}/memories")
async def get_npc_memories(npc_name: str, limit: int = 10, player_id: str = "player"):
    """获取NPC的记忆列表

    Args:
        npc_name: NPC名称
        limit: 返回的记忆数量限制 (默认10条)

    Returns:
        NPC的记忆列表
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    try:
        memories = npc_mgr.get_npc_memories(npc_name, player_id=player_id, limit=limit)

        return {
            "npc_name": npc_name,
            "player_id": player_id,
            "memories": memories,
            "total": len(memories)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取记忆失败: {str(e)}"
        )

@app.delete("/npcs/{npc_name}/memories")
async def clear_npc_memories(npc_name: str, memory_type: str = None, player_id: str = "player"):
    """清空NPC的记忆 (用于测试)

    Args:
        npc_name: NPC名称
        memory_type: 记忆类型 (working/episodic), 不指定则清空所有

    Returns:
        操作结果
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    try:
        npc_mgr.clear_npc_memory(npc_name, player_id=player_id, memory_type=memory_type)

        return {
            "message": f"已清空{npc_name}（玩家 {player_id}）的记忆",
            "npc_name": npc_name,
            "player_id": player_id,
            "memory_type": memory_type or "all"
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"清空记忆失败: {str(e)}"
        )

@app.get("/npcs/{npc_name}/affinity")
async def get_npc_affinity(npc_name: str, player_id: str = "player"):
    """获取NPC对玩家的好感度

    Args:
        npc_name: NPC名称
        player_id: 玩家ID (默认为"player")

    Returns:
        好感度信息
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    try:
        affinity_info = npc_mgr.get_npc_affinity(npc_name, player_id)

        return {
            "npc_name": npc_name,
            "player_id": player_id,
            **affinity_info
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取好感度失败: {str(e)}"
        )

@app.get("/affinities")
async def get_all_affinities(player_id: str = "player"):
    """获取所有NPC对玩家的好感度

    Args:
        player_id: 玩家ID (默认为"player")

    Returns:
        所有NPC的好感度信息
    """
    npc_mgr, _ = get_managers()

    try:
        affinities = npc_mgr.get_all_affinities(player_id)

        return {
            "player_id": player_id,
            "affinities": affinities
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取好感度失败: {str(e)}"
        )

@app.put("/npcs/{npc_name}/affinity")
async def set_npc_affinity(npc_name: str, affinity: float, player_id: str = "player"):
    """设置NPC对玩家的好感度 (用于测试)

    Args:
        npc_name: NPC名称
        affinity: 好感度值 (0-100)
        player_id: 玩家ID (默认为"player")

    Returns:
        操作结果
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    # 验证好感度范围
    if affinity < 0 or affinity > 100:
        raise HTTPException(
            status_code=400,
            detail="好感度必须在0-100之间"
        )

    try:
        npc_mgr.set_npc_affinity(npc_name, affinity, player_id)
        affinity_info = npc_mgr.get_npc_affinity(npc_name, player_id)

        return {
            "message": f"已设置{npc_name}对玩家的好感度",
            "npc_name": npc_name,
            "player_id": player_id,
            **affinity_info
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"设置好感度失败: {str(e)}"
        )

# ==================== 主程序入口 ====================

if __name__ == "__main__":
    print("\n🚀 启动赛博小镇后端服务...")
    print(f"📍 监听地址: {settings.API_HOST}:{settings.API_PORT}")
    print(f"📖 访问文档: http://localhost:{settings.API_PORT}/docs\n")
    
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,  # 开发模式自动重载
        log_level="info"
    )
