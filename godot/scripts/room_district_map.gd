"""晨雾镇 2D 可行走街区地图。

五个治理街区使用不同的空间原型，街区之间由连续道路、门廊和中央中枢连接。
地图负责视觉、碰撞和导航交互，权威世界状态仍由后端裁决。
"""
extends Node2D

signal interaction_recorded(payload: Dictionary)

const ROOM_TEXTURE: Texture2D = preload("res://assets/interiors/Japanese_Home_1_preview_48x48.png")
const CHARACTER_TEXTURE: Texture2D = preload("res://assets/characters/character_4.png")
const FORUM_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/forum_room.png")
const ARCHIVE_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/archive_room.png")
const RELAY_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/relay_room.png")
const GARDEN_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/garden_room.png")
# 四个新增街区使用专门生成的完整场景底图。每张图都包含地面、墙体、门廊和可辨识家具，
# 旧版程序化底图仍保留在仓库中，作为无外部素材时的可复现回退资源。
const FORUM_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/forum_room_gen.png")
const ARCHIVE_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/archive_room_gen.png")
const RELAY_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/relay_room_gen.png")
const GARDEN_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/garden_room_gen.png")
const GOVERNANCE_PROPS_TEXTURE: Texture2D = preload("res://assets/props/governance_props.png")
const WORLD_SIZE := Vector2(2250.0, 1300.0)
const HUB := Vector2(1125.0, 650.0)
const WALL_THICKNESS := 14.0
const OVERVIEW_ZOOM := Vector2(0.65, 0.65)
# 街区镜头使用接近原始小镇的室内尺度。1.95 倍放大后，一个街区几乎占满视口，
# 玩家可以看清地板、门框、家具、角色和碰撞边界，不再把街区当作总览卡片。
const DISTRICT_ZOOM := Vector2(1.95, 1.95)

const ZONES: Array[Dictionary] = [
	{
		"id": "lab", "name": "协作实验室", "layer": "权威世界状态",
		"purpose": "任务、物品与动作契约", "rect": Rect2(95, 120, 610, 410),
		"entry": Vector2(400, 570), "inside": Vector2(400, 455), "side": "bottom",
		"accent": Color("#4DA3FF"), "props": ["任务公告板", "构建工作台"],
		"items": ["代码评审报告", "调试日志"], "route_to": ["forum", "relay"]
	},
	{
		"id": "forum", "name": "关系广场", "layer": "NPC 关系证据",
		"purpose": "协作事件与关系变化", "rect": Rect2(820, 120, 610, 410),
		"entry": Vector2(1125, 570), "inside": Vector2(1125, 432), "side": "bottom",
		"accent": Color("#53D88A"), "props": ["关系信标", "城镇时钟"],
		"items": ["设计稿"], "route_to": ["lab", "archive", "garden"]
	},
	{
		"id": "archive", "name": "记忆档案馆", "layer": "可信记忆账本",
		"purpose": "来源、可信度与生命周期", "rect": Rect2(1545, 120, 610, 410),
		"entry": Vector2(1850, 570), "inside": Vector2(1850, 455), "side": "bottom",
		"accent": Color("#C58CFF"), "props": ["记忆档案架", "记忆校正桌"],
		"items": ["记忆校正印"], "route_to": ["forum", "garden"]
	},
	{
		"id": "relay", "name": "证据回放台", "layer": "跨算力回放审计",
		"purpose": "H100、本地与云端裁决对照", "rect": Rect2(95, 785, 610, 410),
		"entry": Vector2(400, 735), "inside": Vector2(400, 860), "side": "top",
		"accent": Color("#FFB44D"), "props": ["证据回放台", "链哈希灯"],
		"items": ["证据索引牌"], "route_to": ["lab", "forum"]
	},
	{
		"id": "garden", "name": "静默花园", "layer": "低资源降级运行",
		"purpose": "保留工作记忆与可用对话", "rect": Rect2(1545, 785, 610, 410),
		"entry": Vector2(1850, 735), "inside": Vector2(1850, 860), "side": "top",
		"accent": Color("#52D6D0"), "props": ["静默长椅", "信号池"],
		"items": ["街区通行证"], "route_to": ["forum", "archive"]
	}
]

const NPC_MARKERS: Dictionary = {
	"张三": {"position": Vector2(420, 330), "accent": Color("#4DA3FF")},
	"李四": {"position": Vector2(1125, 470), "accent": Color("#53D88A")},
	"王五": {"position": Vector2(1850, 330), "accent": Color("#C58CFF")},
	"赵六": {"position": Vector2(270, 1040), "accent": Color("#FFB44D")}
}

var _pulse := 0.0
var _player: Node2D
var _nearby_zone_id := ""
var _current_zone_id := "hub"
var _status_label: Label
var _prompt_label: Label
var _route_label: Label
var _navigation_panel: PanelContainer
var _initial_zone_applied := false
var _room_mode := false
var _nearby_item_id := ""
var _collected_items: Dictionary = {}
var _interaction_ledger: Array[Dictionary] = []
var _interaction_sequence := 0

# 这些节点是场景总览信息。进入街区后隐藏，避免文字面板遮挡可行走的房间。
var _overview_decorations: Array[CanvasItem] = []

# 物品是地图中的真实交互点。视觉由场景底图和动态索引牌共同呈现，状态由这里记录。
const INTERACTABLE_ITEMS: Array[Dictionary] = [
	{"id": "lab_review", "zone": "lab", "position": Vector2(278, 468), "name": "代码评审报告", "action": "查看动作契约与审批记录"},
	{"id": "lab_debug", "zone": "lab", "position": Vector2(522, 468), "name": "调试日志", "action": "回放最近一次失败尝试"},
	{"id": "forum_design", "zone": "forum", "position": Vector2(1125, 438), "name": "关系设计稿", "action": "查看关系事件的来源标记"},
	{"id": "archive_seal", "zone": "archive", "position": Vector2(1760, 465), "name": "记忆校正印", "action": "检查记忆来源和可信度"},
	{"id": "archive_register", "zone": "archive", "position": Vector2(1990, 465), "name": "档案登记册", "action": "查看证据生命周期"},
	{"id": "relay_index", "zone": "relay", "position": Vector2(315, 1110), "name": "证据索引牌", "action": "对照 H100、本地和云端回放"},
	{"id": "relay_hash", "zone": "relay", "position": Vector2(595, 1110), "name": "链哈希灯", "action": "验证叙事证据链的连续性"},
	{"id": "garden_pass", "zone": "garden", "position": Vector2(1700, 1045), "name": "街区通行证", "action": "查看低资源降级策略"},
	{"id": "garden_memory", "zone": "garden", "position": Vector2(2000, 1045), "name": "静默记忆瓶", "action": "读取保留的工作记忆"}
]

func _ready() -> void:
	z_index = -10
	_build_world_collision()
	_build_labels()
	_build_hud()
	_build_prop_sprites()
	_set_room_mode(false)
	queue_redraw()

func _process(delta: float) -> void:
	_pulse += delta
	if not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group("player") as Node2D
	if is_instance_valid(_player):
		if not _initial_zone_applied:
			_initial_zone_applied = true
			var start_zone := OS.get_environment("CYBERTOWN_START_ZONE")
			if not start_zone.is_empty() and not _find_zone(start_zone).is_empty():
				_teleport_to_zone(start_zone)
		_update_navigation_state()
	queue_redraw()

func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var key_event := event as InputEventKey
	match key_event.keycode:
		KEY_1:
			_teleport_to_zone("lab")
		KEY_2:
			_teleport_to_zone("forum")
		KEY_3:
			_teleport_to_zone("archive")
		KEY_4:
			_teleport_to_zone("relay")
		KEY_5:
			_teleport_to_zone("garden")
		KEY_E, KEY_ENTER:
			# NPC 对话由 player.gd 先处理，避免角色和道具重叠时同时触发两种交互。
			if is_instance_valid(_player) and _player.get("nearby_npc") != null:
				return
			if _room_mode and not _nearby_item_id.is_empty():
				_interact_with_item(_nearby_item_id)
			elif _room_mode and _is_near_exit():
				_teleport_to_hub()
			elif not _nearby_zone_id.is_empty():
				_teleport_to_zone(_nearby_zone_id)
		KEY_H, KEY_0:
			_teleport_to_hub()

func _update_navigation_state() -> void:
	var next_zone := "hub"
	for zone in ZONES:
		var zone_rect: Rect2 = zone["rect"]
		if zone_rect.grow(18.0).has_point(_player.global_position):
			next_zone = str(zone["id"])
			break
	if next_zone != _current_zone_id:
		_current_zone_id = next_zone
		_set_camera_zoom(next_zone)
		_update_status("已进入 " + _zone_name(_current_zone_id) + " · 当前状态可追溯")

	# 街区内优先提示可调查的物品和离开门廊，避免把 E 键误认为快速传送。
	_nearby_item_id = _find_nearby_item()
	if _room_mode and not _nearby_item_id.is_empty():
		_prompt_label.text = "E 调查「%s」   ·   WASD / 方向键行走" % _item_name(_nearby_item_id)
		return
	if _room_mode and _is_near_exit():
		_prompt_label.text = "E 离开「%s」返回中央中枢   ·   H 立即返回" % _zone_name(_current_zone_id)
		return

	var closest_id := ""
	var closest_distance := 100000.0
	for zone in ZONES:
		var distance: float = _player.global_position.distance_to(zone["entry"])
		if distance < closest_distance and distance < 105.0:
			closest_distance = distance
			closest_id = str(zone["id"])
	_nearby_zone_id = closest_id
	if _nearby_zone_id.is_empty():
		_prompt_label.text = "沿着道路前往街区 · 1—5 快速跳转 · H 返回中枢"
	else:
		_prompt_label.text = "E / Enter 进入「%s」   ·   数字键 %s 直接跳转" % [
			_zone_name(_nearby_zone_id), _zone_shortcut(_nearby_zone_id)
		]

func _teleport_to_zone(zone_id: String) -> void:
	var zone := _find_zone(zone_id)
	if zone.is_empty() or not is_instance_valid(_player):
		return
	_player.global_position = zone["inside"]
	_player.velocity = Vector2.ZERO
	_current_zone_id = zone_id
	_nearby_zone_id = ""
	_set_camera_zoom(zone_id)
	_record_interaction("district_enter", {"district": zone_id, "camera": "room"})
	_update_status("已抵达 %s · %s" % [str(zone["name"]), str(zone["purpose"])])

func _teleport_to_hub() -> void:
	if not is_instance_valid(_player):
		return
	_player.global_position = HUB + Vector2(0, 96)
	_player.velocity = Vector2.ZERO
	_current_zone_id = "hub"
	_nearby_zone_id = ""
	_nearby_item_id = ""
	_set_camera_zoom("hub")
	_record_interaction("district_exit", {"district": "hub", "camera": "overview"})
	_update_status("已返回中央治理中枢 · 模型提议 → 后端裁决 → 证据回放")

func _set_camera_zoom(zone_id: String) -> void:
	if not is_instance_valid(_player):
		return
	var camera := _player.get_node_or_null("Camera2D") as Camera2D
	if camera:
		camera.zoom = OVERVIEW_ZOOM if zone_id == "hub" else DISTRICT_ZOOM
		camera.enabled = true
		camera.make_current()
		# 传送到街区时立即同步相机，避免平滑跟随把旧的总览镜头保留在屏幕上。
		camera.position_smoothing_enabled = false
		camera.reset_smoothing()
		if zone_id == "hub":
			camera.limit_left = 0
			camera.limit_top = 0
			camera.limit_right = int(WORLD_SIZE.x)
			camera.limit_bottom = int(WORLD_SIZE.y)
		else:
			var zone := _find_zone(zone_id)
			if not zone.is_empty():
				var rect: Rect2 = zone["rect"]
				# 相机边界锁定在当前建筑周围，防止放大后看到相邻街区。
				camera.limit_left = int(rect.position.x - 18.0)
				camera.limit_top = int(rect.position.y - 18.0)
				camera.limit_right = int(rect.end.x + 18.0)
				camera.limit_bottom = int(rect.end.y + 18.0)
	_set_room_mode(zone_id != "hub")

func _find_zone(zone_id: String) -> Dictionary:
	for zone in ZONES:
		if str(zone["id"]) == zone_id:
			return zone
	return {}

func _zone_name(zone_id: String) -> String:
	if zone_id == "hub":
		return "中央治理中枢"
	var zone := _find_zone(zone_id)
	return str(zone.get("name", "街区"))

func _zone_shortcut(zone_id: String) -> String:
	var shortcuts := {"lab": "1", "forum": "2", "archive": "3", "relay": "4", "garden": "5"}
	return str(shortcuts.get(zone_id, ""))

func _set_room_mode(enabled: bool) -> void:
	_room_mode = enabled
	# 总览文字只服务于路线理解。街区内让背景、角色和物品成为主要信息。
	for decoration in _overview_decorations:
		if is_instance_valid(decoration):
			decoration.visible = not enabled
	# 只保留当前街区的角色，避免放大镜头中出现跨街区的 NPC。
	for npc in get_tree().get_nodes_in_group("npcs"):
		var show_npc := not enabled
		if enabled:
			var zone := _find_zone(_current_zone_id)
			show_npc = not zone.is_empty() and (zone["rect"] as Rect2).grow(42.0).has_point((npc as Node2D).global_position)
		npc.visible = show_npc
		npc.process_mode = Node.PROCESS_MODE_INHERIT if show_npc else Node.PROCESS_MODE_DISABLED
	if is_instance_valid(_route_label):
		_route_label.text = "街区内 · 走到门廊可返回中枢 · E 调查物品"
		_route_label.visible = enabled
	if is_instance_valid(_navigation_panel):
		_navigation_panel.position = Vector2(24, 24) if enabled else Vector2(24, 154)
		_navigation_panel.size = Vector2(360, 128) if enabled else Vector2(390, 154)
	var prop_layer := get_node_or_null("GovernanceProps") as Node2D
	if prop_layer:
		prop_layer.visible = enabled
	# 关系图和世界目录在中枢用于治理观测，进入可玩房间后收起，避免覆盖角色和道具。
	var main_node := get_parent()
	if main_node:
		var ui_layer := main_node.get_node_or_null("UILayer")
		if ui_layer:
			for child in ui_layer.get_children():
				if child.name in ["RelationsPanel", "TownCatalogPanel"]:
					child.visible = not enabled
	if is_instance_valid(_prompt_label) and enabled:
		_prompt_label.text = "WASD / 方向键行走 · E 调查 · 走到门廊离开"

func _find_nearby_item() -> String:
	if not _room_mode or not is_instance_valid(_player):
		return ""
	var nearest_id := ""
	var nearest_distance := 72.0
	for item in INTERACTABLE_ITEMS:
		if str(item["zone"]) != _current_zone_id or _collected_items.get(str(item["id"]), false):
			continue
		var distance: float = _player.global_position.distance_to(item["position"])
		if distance < nearest_distance:
			nearest_distance = distance
			nearest_id = str(item["id"])
	return nearest_id

func _item_name(item_id: String) -> String:
	for item in INTERACTABLE_ITEMS:
		if str(item["id"]) == item_id:
			return str(item["name"])
	return "物品"

func _is_near_exit() -> bool:
	if not _room_mode or not is_instance_valid(_player):
		return false
	var zone := _find_zone(_current_zone_id)
	return not zone.is_empty() and _player.global_position.distance_to(zone["entry"]) < 78.0

func _interact_with_item(item_id: String) -> void:
	for item in INTERACTABLE_ITEMS:
		if str(item["id"]) != item_id:
			continue
		_collected_items[item_id] = true
		var prop_layer := get_node_or_null("GovernanceProps")
		if prop_layer:
			for prop in prop_layer.get_children():
				if str(prop.get_meta("item_id", "")) == item_id:
					prop.visible = false
		_update_status("已调查 %s · %s" % [str(item["name"]), str(item["action"])])
		_record_interaction("item_inspect", {
			"district": _current_zone_id,
			"item_id": item_id,
			"item": str(item["name"]),
			"action": str(item["action"])
		})
		_nearby_item_id = ""
		queue_redraw()
		return

func _record_interaction(kind: String, details: Dictionary) -> void:
	_interaction_sequence += 1
	var payload := {
		"event_id": "scene_%06d" % _interaction_sequence,
		"kind": kind,
		"district": str(details.get("district", _current_zone_id)),
		"timestamp_ms": Time.get_ticks_msec()
	}
	for key in details:
		payload[key] = details[key]
	_interaction_ledger.append(payload)
	if _interaction_ledger.size() > 200:
		_interaction_ledger = _interaction_ledger.slice(-200)
	interaction_recorded.emit(payload)
	if is_instance_valid(_route_label) and _room_mode:
		_route_label.text = "场景证据链 #%06d · %s" % [_interaction_sequence, kind]

func get_interaction_ledger() -> Array[Dictionary]:
	return _interaction_ledger.duplicate(true)

func _build_prop_sprites() -> void:
	var prop_layer := Node2D.new()
	prop_layer.name = "GovernanceProps"
	prop_layer.z_index = 3
	add_child(prop_layer)
	var cell_size := 362.0
	for index in range(INTERACTABLE_ITEMS.size()):
		var item := INTERACTABLE_ITEMS[index]
		var prop := Sprite2D.new()
		prop.name = "Prop_" + str(item["id"])
		prop.texture = GOVERNANCE_PROPS_TEXTURE
		prop.region_enabled = true
		prop.region_rect = Rect2(float(index % 4) * cell_size, float(index / 4) * cell_size, cell_size, cell_size)
		prop.position = item["position"]
		prop.scale = Vector2(0.18, 0.18)
		prop.z_index = 4
		prop.set_meta("item_id", str(item["id"]))
		prop_layer.add_child(prop)

func _draw_current_room() -> void:
	var zone := _find_zone(_current_zone_id)
	if zone.is_empty():
		return
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 先铺一层深色边界，保证房间在放大镜头下具有明确的建筑轮廓。
	draw_rect(Rect2(rect.position - Vector2(28, 28), rect.size + Vector2(56, 56)), Color("#0B1420"), true)
	match _current_zone_id:
		"lab":
			_draw_lab(zone)
		"forum":
			_draw_forum(zone)
		"archive":
			_draw_archive(zone)
		"relay":
			_draw_relay(zone)
		"garden":
			_draw_garden(zone)
	# 门廊采用比地图边界更亮的材质标记，玩家可以沿着真实缺口离开。
	var entry: Vector2 = zone["entry"]
	var side := str(zone["side"])
	var porch_rect := Rect2(entry - Vector2(78, 13), Vector2(156, 26))
	if side == "top":
		porch_rect.position.y = entry.y - 13.0
	draw_rect(porch_rect, Color("#CBA56A"), true)
	draw_rect(porch_rect, Color(accent, 0.95), false, 3.0)
	# 当前街区的门廊方向提示，只有在门附近才会转为离开提示。
	if _is_near_exit():
		draw_arc(entry, 42.0 + sin(_pulse * 2.2) * 2.0, 0, TAU, 24, Color(accent, 0.9), 3.0)

func _draw() -> void:
	if _room_mode:
		_draw_current_room()
		return
	# 城镇地面与网格。
	draw_rect(Rect2(Vector2.ZERO, WORLD_SIZE), Color("#111B2D"), true)
	for x in range(0, 2251, 48):
		draw_line(Vector2(x, 0), Vector2(x, WORLD_SIZE.y), Color(0.35, 0.48, 0.62, 0.10), 1.0)
	for y in range(0, 1301, 48):
		draw_line(Vector2(0, y), Vector2(WORLD_SIZE.x, y), Color(0.35, 0.48, 0.62, 0.10), 1.0)

	# 连续道路网络。每个门廊都与中央中枢共享一个可行走端点。
	var paths: Array[PackedVector2Array] = [
		PackedVector2Array([Vector2(400, 570), Vector2(400, 650), HUB]),
		PackedVector2Array([Vector2(1125, 570), HUB]),
		PackedVector2Array([Vector2(1850, 570), Vector2(1850, 650), HUB]),
		PackedVector2Array([Vector2(400, 735), Vector2(400, 650), HUB]),
		PackedVector2Array([Vector2(1850, 735), Vector2(1850, 650), HUB])
	]
	for path in paths:
		_draw_road(path)

	# 五个具有不同空间结构的街区。
	_draw_lab(ZONES[0])
	_draw_forum(ZONES[1])
	_draw_archive(ZONES[2])
	_draw_relay(ZONES[3])
	_draw_garden(ZONES[4])

	# 中央开放广场与治理中枢。
	draw_circle(HUB, 154.0, Color("#1C3048"))
	draw_circle(HUB, 154.0, Color("#77E6FF"), false, 5.0)
	draw_circle(HUB, 108.0 + sin(_pulse * 2.0) * 4.0, Color(0.26, 0.80, 1.0, 0.18), false, 5.0)
	draw_circle(HUB, 58.0, Color("#315A73"))
	draw_circle(HUB, 58.0, Color("#D8FAFF"), false, 3.0)
	for i in range(5):
		var angle := _pulse * 0.35 + float(i) * TAU / 5.0
		draw_circle(HUB + Vector2(cos(angle), sin(angle)) * 130.0, 7.0, Color("#E5FCFF"))
	# 中枢到街区的导航射线，辅助说明路线关系。
	for zone in ZONES:
		var center: Vector2 = (zone["rect"] as Rect2).get_center()
		draw_dashed_line(HUB, center, Color(zone["accent"], 0.30), 2.0, 12.0)

	# 角色责任色环。
	for npc_name in NPC_MARKERS:
		var marker: Dictionary = NPC_MARKERS[npc_name]
		var p: Vector2 = marker["position"] + Vector2(0, 34)
		draw_circle(p, 28.0, Color(marker["accent"], 0.18))
		draw_arc(p, 28.0 + sin(_pulse * 2.2) * 2.0, 0, TAU, 28, Color(marker["accent"], 0.95), 2.0)

func _draw_road(points: PackedVector2Array) -> void:
	draw_polyline(points, Color("#263D58"), 96.0, true)
	draw_polyline(points, Color("#49647D"), 82.0, true)
	draw_polyline(points, Color("#94B4C8"), 2.0, true)
	for point in points:
		draw_circle(point, 6.0, Color("#E5F6FF"))

func _draw_lab(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 实验室保留原始房间素材作为室内原型，外加清晰的建筑边界和工作区。
	draw_rect(rect.grow(10.0), Color(accent, 0.07), true)
	draw_rect(rect, Color("#163858"), true)
	draw_texture_rect(ROOM_TEXTURE, Rect2(rect.position + Vector2(14, 70), Vector2(rect.size.x - 28, rect.size.y - 88)), false, Color(0.74, 0.88, 1.0, 0.86))
	draw_rect(rect, accent, false, 5.0)
	draw_rect(Rect2(rect.position + Vector2(16, 60), Vector2(rect.size.x - 32, 2)), Color(accent, 0.8), true)
	_draw_window_strip(rect.position + Vector2(30, 78), 8, accent)
	_draw_desk(Vector2(240, 342), accent)
	_draw_desk(Vector2(530, 342), accent)
	_draw_console(Vector2(400, 432), accent, "构建工作台")
	_draw_notice_board(Vector2(165, 198), accent, "任务公告板")
	_draw_item_token(Vector2(278, 468), accent, 0)
	_draw_item_token(Vector2(522, 468), accent, 1)
	_draw_porch(rect, "bottom", accent)

func _draw_forum(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 关系广场是完整的庭院场景，不再用几何图形代替建筑和地面。
	draw_texture_rect(FORUM_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	# 水面只保留轻微动态高光，避免遮住生成素材中的喷泉结构。
	var fountain := Vector2(1125, 293)
	draw_arc(fountain, 39.0 + sin(_pulse * 2.0) * 1.5, 0, TAU, 32, Color(accent, 0.45), 2.0)
	_draw_item_token(Vector2(1125, 438), accent, 2)

func _draw_archive(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 档案馆使用完整阅览室场景，书架、档案柜、修复桌和证据展柜均来自独立素材。
	draw_texture_rect(ARCHIVE_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	draw_circle(Vector2(1960, 405), 18.0 + sin(_pulse * 2.0) * 1.5, Color(accent, 0.20), false, 2.0)
	_draw_item_token(Vector2(1760, 465), accent, 3)
	_draw_item_token(Vector2(1990, 465), accent, 4)

func _draw_relay(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 回放台使用完整控制室场景，服务器墙、回放屏、控制台和审计桌可直接辨认。
	draw_texture_rect(RELAY_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	draw_circle(Vector2(480, 1080), 16.0 + sin(_pulse * 2.0) * 1.5, Color(accent, 0.20), false, 2.0)
	_draw_item_token(Vector2(315, 1110), accent, 5)
	_draw_item_token(Vector2(595, 1110), accent, 6)

func _draw_garden(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 静默花园使用完整户外庭院场景，温室、环形步道、水池、树木、花坛和亭台均已绘制。
	draw_texture_rect(GARDEN_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	draw_arc(Vector2(1850, 1028), 86.0 + sin(_pulse * 1.8) * 1.5, 0, TAU, 32, Color(accent, 0.38), 2.0)
	# 花园保留一个角色精灵作为低资源模式的观察员驻点，使用仓库已有角色图集。
	draw_texture_rect_region(CHARACTER_TEXTURE, Rect2(Vector2(2010, 944), Vector2(48, 70)), Rect2(864, 792, 48, 70), Color.WHITE)
	_draw_item_token(Vector2(1700, 1045), accent, 7)
	_draw_item_token(Vector2(2000, 1045), accent, 8)

func _draw_tile_floor(rect: Rect2, base: Color, tile: Color, cell: Vector2) -> void:
	draw_rect(rect, base, true)
	var columns := int(ceil(rect.size.x / cell.x))
	var rows := int(ceil(rect.size.y / cell.y))
	for row in range(rows):
		for column in range(columns):
			if (row + column) % 2 == 0:
				var tile_rect := Rect2(rect.position + Vector2(column * cell.x, row * cell.y), cell)
				draw_rect(tile_rect, Color(tile, 0.55), true)
	for column in range(columns + 1):
		var x := rect.position.x + column * cell.x
		draw_line(Vector2(x, rect.position.y), Vector2(x, rect.end.y), Color(0.04, 0.08, 0.12, 0.24), 1.0)
	for row in range(rows + 1):
		var y := rect.position.y + row * cell.y
		draw_line(Vector2(rect.position.x, y), Vector2(rect.end.x, y), Color(0.04, 0.08, 0.12, 0.24), 1.0)

func _draw_porch(rect: Rect2, side: String, accent: Color) -> void:
	var center := Vector2(rect.get_center().x, rect.end.y) if side == "bottom" else Vector2(rect.get_center().x, rect.position.y)
	var y_offset := 22.0 if side == "bottom" else -22.0
	var porch := Rect2(center + Vector2(-78, y_offset - 12), Vector2(156, 24))
	draw_rect(porch, Color("#C2A36D"), true)
	draw_rect(porch, Color(accent, 0.95), false, 3.0)
	for x in range(5):
		var px := porch.position.x + 16 + x * 31
		draw_line(Vector2(px, porch.position.y + 4), Vector2(px, porch.end.y - 4), Color("#FFF0BF"), 2.0)

func _draw_window_strip(at: Vector2, count: int, accent: Color) -> void:
	for i in range(count):
		var window_rect := Rect2(at + Vector2(i * 62, 0), Vector2(42, 26))
		draw_rect(window_rect, Color("#D9F6FF", 0.8), true)
		draw_rect(window_rect, Color(accent, 0.85), false, 2.0)

func _draw_desk(at: Vector2, accent: Color) -> void:
	draw_rect(Rect2(at - Vector2(58, 18), Vector2(116, 36)), Color("#263C4B"), true)
	draw_rect(Rect2(at - Vector2(58, 18), Vector2(116, 36)), Color(accent, 0.75), false, 2.0)
	draw_rect(Rect2(at - Vector2(24, 8), Vector2(48, 12)), Color("#D7F3F7"), true)
	draw_line(at + Vector2(-42, 18), at + Vector2(-42, 34), Color("#B6D0D8"), 4.0)
	draw_line(at + Vector2(42, 18), at + Vector2(42, 34), Color("#B6D0D8"), 4.0)

func _draw_console(at: Vector2, accent: Color, _caption: String) -> void:
	draw_rect(Rect2(at - Vector2(66, 24), Vector2(132, 48)), Color("#132531"), true)
	draw_rect(Rect2(at - Vector2(66, 24), Vector2(132, 48)), Color(accent, 0.95), false, 3.0)
	draw_rect(Rect2(at - Vector2(46, 13), Vector2(58, 20)), Color(accent, 0.28), true)
	draw_line(at + Vector2(22, -4), at + Vector2(48, -4), Color("#E5FCFF"), 3.0)
	draw_line(at + Vector2(22, 5), at + Vector2(42, 5), Color("#E5FCFF"), 2.0)
	draw_circle(at + Vector2(51, 9), 4.0, Color("#FFDE82"))

func _draw_notice_board(at: Vector2, accent: Color, _caption: String) -> void:
	draw_rect(Rect2(at - Vector2(55, 36), Vector2(110, 72)), Color("#243846"), true)
	draw_rect(Rect2(at - Vector2(55, 36), Vector2(110, 72)), Color(accent, 0.95), false, 3.0)
	for row in range(3):
		draw_line(at + Vector2(-38, -18 + row * 18), at + Vector2(35, -18 + row * 18), Color("#E1F8FF"), 3.0)
	draw_circle(at + Vector2(38, 22), 5.0, Color("#FFDE82"))

func _draw_item_token(at: Vector2, accent: Color, index: int) -> void:
	if _room_mode:
		return
	if index >= 0 and index < INTERACTABLE_ITEMS.size():
		var item_id := str(INTERACTABLE_ITEMS[index]["id"])
		if _collected_items.get(item_id, false):
			return
	# 物品不是抽象的单色点。底部阴影、实体牌面、边框和状态灯让它在地面上
	# 具有可辨认的像素道具层级，靠近后由 E 键调查。
	draw_ellipse(at + Vector2(0, 10), Vector2(18, 7), Color(0.02, 0.05, 0.08, 0.45))
	var shape := PackedVector2Array([
		at + Vector2(0, -16), at + Vector2(17, -3),
		at + Vector2(13, 14), at + Vector2(-11, 14),
		at + Vector2(-17, -3)
	])
	draw_colored_polygon(shape, Color("#172A37"))
	draw_polyline(PackedVector2Array([shape[0], shape[1], shape[2], shape[3], shape[4], shape[0]]), Color(accent, 0.95), 3.0, true)
	draw_rect(Rect2(at + Vector2(-8, -5), Vector2(16, 10)), Color(accent, 0.32), true)
	draw_line(at + Vector2(-5, -1), at + Vector2(5, -1), Color("#F1FFFF"), 2.0)
	draw_line(at + Vector2(-5, 4), at + Vector2(2, 4), Color("#D8F6FF"), 2.0)
	draw_circle(at + Vector2(11, -10), 4.0, Color("#FFF1A6"))
	if index % 2 == 0:
		draw_line(at + Vector2(-3, 9), at + Vector2(3, 9), Color("#9DF2FF"), 2.0)
	else:
		draw_line(at + Vector2(7, -2), at + Vector2(7, 6), Color("#9DF2FF"), 2.0)

func _draw_kiosk(at: Vector2, accent: Color) -> void:
	draw_rect(Rect2(at - Vector2(48, 34), Vector2(96, 68)), Color("#1F4E45"), true)
	draw_rect(Rect2(at - Vector2(48, 34), Vector2(96, 68)), Color(accent, 0.9), false, 3.0)
	draw_colored_polygon(PackedVector2Array([at + Vector2(-58, -34), at + Vector2(58, -34), at + Vector2(44, -54), at + Vector2(-44, -54)]), Color("#7DE1B6"))
	draw_circle(at + Vector2(0, -8), 14.0, Color("#D3FFF0"))

func _draw_bench(at: Vector2, accent: Color) -> void:
	draw_rect(Rect2(at - Vector2(48, 8), Vector2(96, 16)), Color("#B59662"), true)
	draw_rect(Rect2(at - Vector2(44, -22), Vector2(88, 8)), Color("#D5B878"), true)
	draw_line(at + Vector2(-34, 8), at + Vector2(-34, 25), Color(accent, 0.9), 4.0)
	draw_line(at + Vector2(34, 8), at + Vector2(34, 25), Color(accent, 0.9), 4.0)

func _draw_tree(at: Vector2, accent: Color) -> void:
	draw_rect(Rect2(at + Vector2(-6, 15), Vector2(12, 30)), Color("#76563C"), true)
	draw_circle(at, 30.0, Color("#1B5E56"))
	draw_circle(at + Vector2(-15, 4), 20.0, Color("#2F8D72"))
	draw_circle(at + Vector2(16, 2), 19.0, Color("#45B78B"))
	draw_circle(at + Vector2(0, -15), 6.0, Color(accent, 0.9))

func _draw_flower_bed(at: Vector2, accent: Color) -> void:
	draw_ellipse(at, Vector2(52, 22), Color("#2B6A54"))
	for i in range(6):
		var flower_at := at + Vector2(-34 + i * 14, sin(float(i)) * 6.0)
		draw_circle(flower_at, 5.0, Color("#F1D68B"))
		draw_circle(flower_at + Vector2(5, 0), 4.0, Color(accent, 0.9))

func _draw_pond(at: Vector2, accent: Color) -> void:
	draw_ellipse(at, Vector2(115, 62), Color("#1E6A76"))
	draw_ellipse(at, Vector2(100, 49), Color("#3AB9C2"))
	draw_arc(at, 70.0, 0, TAU, 32, Color(accent, 0.8), 3.0)
	for i in range(3):
		draw_circle(at + Vector2(-42 + i * 42, sin(_pulse + i) * 8), 4.0, Color("#C8FFFF"))

func draw_ellipse(center: Vector2, radius: Vector2, color: Color) -> void:
	var points := PackedVector2Array()
	for i in range(32):
		var angle := TAU * float(i) / 32.0
		points.append(center + Vector2(cos(angle) * radius.x, sin(angle) * radius.y))
	draw_colored_polygon(points, color)

func _build_world_collision() -> void:
	var boundary := StaticBody2D.new()
	boundary.name = "TownBoundary"
	add_child(boundary)
	_add_wall_segment(boundary, Vector2(WORLD_SIZE.x / 2.0, -8), Vector2(WORLD_SIZE.x + 32, 16))
	_add_wall_segment(boundary, Vector2(WORLD_SIZE.x / 2.0, WORLD_SIZE.y + 8), Vector2(WORLD_SIZE.x + 32, 16))
	_add_wall_segment(boundary, Vector2(-8, WORLD_SIZE.y / 2.0), Vector2(16, WORLD_SIZE.y + 32))
	_add_wall_segment(boundary, Vector2(WORLD_SIZE.x + 8, WORLD_SIZE.y / 2.0), Vector2(16, WORLD_SIZE.y + 32))

	for zone in ZONES:
		var body := StaticBody2D.new()
		body.name = "Walls_" + str(zone["id"])
		add_child(body)
		var rect: Rect2 = zone["rect"]
		var side := str(zone["side"])
		if str(zone["id"]) == "forum":
			# 庭院外墙保留四面围合，只在底部门廊处打开入口。
			_add_open_boundary(body, rect, side, rect.get_center().x, 150.0)
			_add_circle_obstacle(body, Vector2(1125, 314), 68.0)
			for kiosk in [
				Rect2(885, 188, 124, 86), Rect2(1241, 188, 124, 86),
				Rect2(885, 374, 124, 86), Rect2(1241, 374, 124, 86)
			]:
				_add_rect_obstacle(body, kiosk)
			for bench_rect in [Rect2(1022, 286, 86, 22), Rect2(1168, 286, 86, 22), Rect2(1022, 402, 86, 22), Rect2(1168, 402, 86, 22)]:
				_add_rect_obstacle(body, bench_rect)
		elif str(zone["id"]) == "garden":
			_add_circle_obstacle(body, Vector2(1850, 1000), 92.0)
			# 温室、记忆亭和四棵大树形成花园中的实体障碍。
			_add_rect_obstacle(body, Rect2(1754, 830, 192, 92))
			_add_rect_obstacle(body, Rect2(1608, 1088, 74, 58))
			for tree_pos in [Vector2(1632, 884), Vector2(2068, 884), Vector2(1632, 1095), Vector2(2068, 1095)]:
				_add_circle_obstacle(body, tree_pos, 30.0)
			_add_open_boundary(body, rect, side, rect.get_center().x, 150.0)
		else:
			_add_open_boundary(body, rect, side, rect.get_center().x, 150.0)
			if str(zone["id"]) == "lab":
				_add_rect_obstacle(body, Rect2(180, 315, 150, 38))
				_add_rect_obstacle(body, Rect2(500, 315, 150, 38))
			elif str(zone["id"]) == "archive":
				# 左侧书架、右侧档案柜、中央修复桌和下方展柜均阻挡行走。
				for shelf in [
					Rect2(1565, 196, 172, 176), Rect2(1565, 389, 172, 92),
					Rect2(1975, 194, 145, 148), Rect2(2030, 365, 115, 106),
					Rect2(1825, 300, 178, 70), Rect2(1832, 404, 118, 62)
				]:
					_add_rect_obstacle(body, shelf)
			elif str(zone["id"]) == "relay":
				# 服务器墙、控制台、回放屏和审计桌对应真实可碰撞设备。
				_add_rect_obstacle(body, Rect2(112, 828, 130, 224))
				_add_rect_obstacle(body, Rect2(305, 864, 210, 58))
				_add_rect_obstacle(body, Rect2(520, 850, 146, 170))
				_add_circle_obstacle(body, Vector2(400, 1060), 72.0)

func _add_open_boundary(body: StaticBody2D, rect: Rect2, side: String, opening_center: float, opening_width: float) -> void:
	var left := rect.position.x
	var right := rect.end.x
	var top := rect.position.y
	var bottom := rect.end.y
	var opening_left := opening_center - opening_width / 2.0
	var opening_right := opening_center + opening_width / 2.0
	_add_wall_segment(body, Vector2((left + right) / 2.0, top), Vector2(rect.size.x, WALL_THICKNESS))
	_add_wall_segment(body, Vector2(left, (top + bottom) / 2.0), Vector2(WALL_THICKNESS, rect.size.y))
	_add_wall_segment(body, Vector2(right, (top + bottom) / 2.0), Vector2(WALL_THICKNESS, rect.size.y))
	if side == "bottom":
		_add_wall_if_positive(body, Vector2((left + opening_left) / 2.0, bottom), Vector2(opening_left - left, WALL_THICKNESS))
		_add_wall_if_positive(body, Vector2((opening_right + right) / 2.0, bottom), Vector2(right - opening_right, WALL_THICKNESS))
	else:
		_add_wall_if_positive(body, Vector2((left + opening_left) / 2.0, top), Vector2(opening_left - left, WALL_THICKNESS))
		_add_wall_if_positive(body, Vector2((opening_right + right) / 2.0, top), Vector2(right - opening_right, WALL_THICKNESS))

func _add_wall_if_positive(parent: StaticBody2D, at: Vector2, size: Vector2) -> void:
	if size.x > 2.0 and size.y > 2.0:
		_add_wall_segment(parent, at, size)

func _add_wall_segment(parent: StaticBody2D, at: Vector2, size: Vector2) -> void:
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = size
	shape.position = at
	shape.shape = rectangle
	parent.add_child(shape)

func _add_rect_obstacle(parent: StaticBody2D, rect: Rect2) -> void:
	_add_wall_segment(parent, rect.get_center(), rect.size)

func _add_circle_obstacle(parent: StaticBody2D, at: Vector2, radius: float) -> void:
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = radius
	shape.position = at
	circle.radius = radius
	shape.shape = circle
	parent.add_child(shape)

func _build_labels() -> void:
	_add_label("晨雾镇 · 五街区可行走治理地图", Vector2(94, 30), 30, Color("#E3F7FF"), 650)
	_add_label("连续道路与门廊相连 · 每个空间对应一层治理职责", Vector2(98, 68), 14, Color("#8CBFD2"), 820)
	for zone in ZONES:
		var rect: Rect2 = zone["rect"]
		var accent: Color = zone["accent"]
		_add_badge("%s  ·  %s" % [str(zone["name"]), str(zone["layer"])], rect.position + Vector2(20, 18), accent)
		_add_label(str(zone["purpose"]), rect.position + Vector2(24, 62), 13, Color(accent, 0.96), 440)
		_add_label("◆ %s     ◆ %s" % [str(zone["props"][0]), str(zone["props"][1])], rect.position + Vector2(24, rect.size.y - 42), 13, accent, 520)
		_add_label("物品 · %s" % "   ".join(PackedStringArray(zone["items"])), rect.position + Vector2(24, rect.size.y - 70), 12, Color("#F3F8FF"), 500)
	_add_label("中央治理中枢", HUB + Vector2(-64, -22), 22, Color("#F0FDFF"), 180)
	_add_label("模型提议 → 后端裁决 → 证据回放", HUB + Vector2(-168, 18), 12, Color("#B8E7F3"), 360)
	for npc_name in NPC_MARKERS:
		var marker: Dictionary = NPC_MARKERS[npc_name]
		_add_label("● " + npc_name, marker["position"] + Vector2(-28, -64), 14, Color("#FFFFFF"), 140)
	_add_label("WASD / 方向键移动 · E / Enter 进门 · 1—5 跳转 · H 回中枢 · M 目录 · R 关系面板", Vector2(96, 1230), 14, Color("#A9C9D9"), 1200)

func _add_label(text_value: String, at: Vector2, font_size: int, color: Color, width: float) -> Label:
	var label := Label.new()
	label.text = text_value
	label.position = at
	label.size = Vector2(width, 34)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_shadow_color", Color(0.01, 0.02, 0.04, 0.94))
	label.add_theme_constant_override("shadow_offset_x", 2)
	label.add_theme_constant_override("shadow_offset_y", 2)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_to_group("map_overview_decor")
	_overview_decorations.append(label)
	add_child(label)
	return label

func _add_badge(text_value: String, at: Vector2, accent: Color) -> PanelContainer:
	_navigation_panel = PanelContainer.new()
	var panel := _navigation_panel
	panel.position = at
	panel.size = Vector2(310, 40)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = Color(accent, 0.92)
	style.border_color = Color(0.96, 0.99, 1.0, 0.92)
	style.set_border_width_all(1)
	style.corner_radius_top_left = 7
	style.corner_radius_top_right = 7
	style.corner_radius_bottom_left = 7
	style.corner_radius_bottom_right = 7
	panel.add_theme_stylebox_override("panel", style)
	panel.add_to_group("map_overview_decor")
	_overview_decorations.append(panel)
	var label := Label.new()
	label.text = "  " + text_value
	label.add_theme_font_size_override("font_size", 16)
	label.add_theme_color_override("font_color", Color("#06111E"))
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	panel.add_child(label)
	add_child(panel)
	return panel

func _build_hud() -> void:
	var canvas := CanvasLayer.new()
	canvas.name = "NavigationHUD"
	canvas.layer = 25
	add_child(canvas)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(root)
	var panel := PanelContainer.new()
	panel.position = Vector2(24, 154)
	panel.size = Vector2(390, 154)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.035, 0.075, 0.13, 0.94)
	style.border_color = Color("#5DA8C4")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 8
	style.corner_radius_top_right = 8
	style.corner_radius_bottom_left = 8
	style.corner_radius_bottom_right = 8
	panel.add_theme_stylebox_override("panel", style)
	root.add_child(panel)
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 14)
	margin.add_theme_constant_override("margin_top", 10)
	margin.add_theme_constant_override("margin_right", 14)
	margin.add_theme_constant_override("margin_bottom", 10)
	panel.add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 5)
	margin.add_child(column)
	var title := Label.new()
	title.text = "街区导航 / 连通状态"
	title.add_theme_font_size_override("font_size", 16)
	title.add_theme_color_override("font_color", Color("#DDF8FF"))
	column.add_child(title)
	_status_label = Label.new()
	_status_label.text = "当前位于中央治理中枢"
	_status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status_label.add_theme_font_size_override("font_size", 13)
	_status_label.add_theme_color_override("font_color", Color("#9EE5F0"))
	column.add_child(_status_label)
	_prompt_label = Label.new()
	_prompt_label.text = "沿着道路前往街区 · 1—5 快速跳转 · H 返回中枢"
	_prompt_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_prompt_label.add_theme_font_size_override("font_size", 12)
	_prompt_label.add_theme_color_override("font_color", Color("#F5D38A"))
	column.add_child(_prompt_label)
	_route_label = Label.new()
	_route_label.text = "路线  中枢 ↔ 实验室 / 广场 / 档案馆 / 回放台 / 花园"
	_route_label.add_theme_font_size_override("font_size", 11)
	_route_label.add_theme_color_override("font_color", Color("#86B7C6"))
	column.add_child(_route_label)

func _update_status(message: String) -> void:
	if is_instance_valid(_status_label):
		_status_label.text = message
