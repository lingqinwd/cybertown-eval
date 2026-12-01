"""晨曦镇 2D 可行走街区地图。

中央中枢连接四个主题街区。地图负责视觉、碰撞和导航交互，
权威世界状态、关系和叙事证据仍由后端裁决。
"""
extends Node2D

signal interaction_recorded(payload: Dictionary)

const FORUM_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/forum_room.png")
const ARCHIVE_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/archive_room.png")
const RELAY_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/relay_room.png")
const GARDEN_ROOM_TEXTURE: Texture2D = preload("res://assets/districts/garden_room.png")
# 四个新增街区使用专门生成的完整场景底图。每张图都包含地面、墙体、门廊和可辨识家具，
# 旧版程序化底图仍保留在仓库中，作为无外部素材时的可复现回退资源。
# v2 底图把地面延展到四条边，镜头放大时仍然是完整可走的场景，
# 不会出现“房间贴图放在黑色画布上”的边缘。
const FORUM_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/forum_room_full.png")
const ARCHIVE_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/archive_room_full.png")
const RELAY_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/relay_room_full.png")
const GARDEN_ROOM_GENERATED_TEXTURE: Texture2D = preload("res://assets/districts/garden_room_full.png")
const GOVERNANCE_PROPS_TEXTURE: Texture2D = preload("res://assets/props/governance_props.png")
const ALIBABA_FONT: Font = preload("res://assets/fonts/AlibabaPuHuiTi-3-65-Medium.ttf")
const TIMES_FONT: Font = preload("res://assets/fonts/Times-New-Roman.ttf")
const FORUM_COLLISION_MASK := "res://assets/collision/forum_collision.png"
const ARCHIVE_COLLISION_MASK := "res://assets/collision/archive_collision.png"
const GARDEN_COLLISION_MASK := "res://assets/collision/garden_collision.png"
const WORLD_SIZE := Vector2(2250.0, 1300.0)
const HUB := Vector2(1125.0, 650.0)
const WALL_THICKNESS := 14.0
const OVERVIEW_ZOOM := Vector2(0.65, 0.65)
# 房间底图在街区逻辑坐标上绘制。恢复接近原版街区的镜头尺度，
# 同时把 480×320 的新底图放大到约 610×410 的可视尺寸，
# 让四个街区都能占满视口，玩家、NPC、道具和碰撞保持同一套变换。
const DISTRICT_ZOOM := Vector2(1.95, 1.95)
const ROOM_SCALE := 1.27

const ZONES: Array[Dictionary] = [
	{
		"id": "forum", "name": "关系广场", "layer": "NPC 关系证据",
		"purpose": "协作事件与关系变化", "rect": Rect2(300, 190, 480, 320),
		# 出生点放在喷泉下方通往门廊的中央石路，避开水池碰撞区。
		"entry": Vector2(540, 538), "inside": Vector2(540, 420), "side": "bottom",
		"accent": Color("#53D88A"), "props": ["关系信标", "城镇时钟"],
		"items": ["关系设计稿"], "route_to": ["archive", "relay"]
	},
	{
		"id": "archive", "name": "记忆档案馆", "layer": "可信记忆账本",
		"purpose": "来源、可信度与生命周期", "rect": Rect2(1450, 190, 480, 320),
		# 中央展示柜属于红色碰撞区域，出生点放到下方连续木地板，
		# 避免进入档案馆后卡在玻璃展台里。
		"entry": Vector2(1690, 538), "inside": Vector2(1690, 430), "side": "bottom",
		"accent": Color("#C58CFF"), "props": ["记忆档案架", "记忆校正桌"],
		"items": ["记忆校正印", "档案登记册"], "route_to": ["forum", "garden"]
	},
	{
		"id": "relay", "name": "证据回放台", "layer": "跨算力回放审计",
		"purpose": "H100、本地与云端裁决对照", "rect": Rect2(300, 770, 480, 320),
		"entry": Vector2(540, 748), "inside": Vector2(540, 870), "side": "top",
		"accent": Color("#FFB44D"), "props": ["证据回放台", "链哈希灯"],
		"items": ["证据索引牌", "链哈希灯"], "route_to": ["forum", "garden"]
	},
	{
		"id": "garden", "name": "静默花园", "layer": "低资源降级运行",
		"purpose": "保留工作记忆与可用对话", "rect": Rect2(1450, 770, 480, 320),
		# 中枢北侧道路靠近花园门廊；进入街区后落在用户标出的绿色入口框内。
		# 出生点落在温室下方的中央石路，避开温室墙体、池塘和踏石。
		"entry": Vector2(1690, 748), "inside": Vector2(1690, 870), "side": "top",
		"accent": Color("#52D6D0"), "props": ["静默长椅", "信号池"],
		"items": ["街区通行证", "静默记忆瓶"], "route_to": ["archive", "relay"]
	}
]

const NPC_MARKERS: Dictionary = {
	# 四个角色各自绑定一个街区，出生点都落在底图内侧的连续地面上。
	"张三": {"position": Vector2(1865, 995), "accent": Color("#52D6D0"), "zone": "garden"},
	"李四": {"position": Vector2(610, 410), "accent": Color("#53D88A"), "zone": "forum"},
	"王五": {"position": Vector2(1655, 410), "accent": Color("#C58CFF"), "zone": "archive"},
	"赵六": {"position": Vector2(710, 1000), "accent": Color("#FFB44D"), "zone": "relay"}
}

var _pulse := 0.0
var _player: Node2D
var _nearby_zone_id := ""
var _current_zone_id := "hub"
var _status_label: Label
var _prompt_label: Label
var _route_label: Label
var _navigation_panel: PanelContainer
var _hud_panel: Panel
var _hud_title: Label
var _initial_zone_applied := false
var _room_mode := false
var _room_transform_zone_id := ""
var _room_transform_center := Vector2.ZERO
var _nearby_item_id := ""
var _collected_items: Dictionary = {}
var _interaction_ledger: Array[Dictionary] = []
var _interaction_sequence := 0
var _api_client: Node = null

# 这些节点是场景总览信息。进入街区后隐藏，避免文字面板遮挡可行走的房间。
var _overview_decorations: Array[CanvasItem] = []

# 物品是地图中的真实交互点。视觉由场景底图和动态索引牌共同呈现，状态由这里记录。
const INTERACTABLE_ITEMS: Array[Dictionary] = [
	{"id": "forum_design", "zone": "forum", "position": Vector2(680, 410), "name": "关系设计稿", "action": "查看关系事件的来源标记"},
	# 一个道具放在中央工作桌前沿，一个道具放在展示柜前的开放地面，
	# 两处都能从可行走地面靠近并按 E 调查。
	{"id": "archive_seal", "zone": "archive", "position": Vector2(1777, 340), "name": "记忆校正印", "action": "检查记忆来源和可信度"},
	{"id": "archive_register", "zone": "archive", "position": Vector2(1810, 415), "name": "档案登记册", "action": "查看证据生命周期"},
	{"id": "relay_index", "zone": "relay", "position": Vector2(480, 1020), "name": "证据索引牌", "action": "对照 H100、本地和云端回放"},
	{"id": "relay_hash", "zone": "relay", "position": Vector2(730, 1020), "name": "链哈希灯", "action": "验证叙事证据链的连续性"},
	{"id": "garden_pass", "zone": "garden", "position": Vector2(1585, 965), "name": "街区通行证", "action": "查看低资源降级策略"},
	{"id": "garden_memory", "zone": "garden", "position": Vector2(1865, 965), "name": "静默记忆瓶", "action": "读取保留的工作记忆"}
]

func _ready() -> void:
	z_index = -10
	_api_client = get_node_or_null("/root/APIClient")
	if is_instance_valid(_api_client) and _api_client.has_signal("world_action_received"):
		_api_client.world_action_received.connect(_on_world_action_received)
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
	# API 状态更新是异步的，NPC 可能在本节点处理后重新写入对话标签。
	# 每帧同步一次显示策略，保证房间内地板、家具和行走路径始终清晰。
	_sync_room_dialogue_visibility()
	queue_redraw()

func _sync_room_dialogue_visibility() -> void:
	for npc in get_tree().get_nodes_in_group("npcs"):
		var dialogue_label := npc.get_node_or_null("DialogueLabel") as Label
		if dialogue_label == null:
			continue
		var has_dialogue := not str(npc.get("current_dialogue")).is_empty()
		if _room_mode:
			# 只显示当前街区角色的后端气泡；NPC 节点在切区时已经按街区过滤。
			var show_bubble: bool = bool(npc.visible) and has_dialogue
			npc.set_meta("cybertown_hide_dialogue", not show_bubble)
			dialogue_label.visible = show_bubble
		else:
			npc.set_meta("cybertown_hide_dialogue", false)
			dialogue_label.visible = has_dialogue

func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var key_event := event as InputEventKey
	match key_event.keycode:
		KEY_1:
			_teleport_to_zone("forum")
		KEY_2:
			_teleport_to_zone("archive")
		KEY_3:
			_teleport_to_zone("relay")
		KEY_4:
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
		KEY_M:
			var main_for_catalog := get_parent()
			if main_for_catalog and main_for_catalog.has_method("_toggle_catalog_panel"):
				main_for_catalog._toggle_catalog_panel()
		KEY_R:
			var main_for_relations := get_parent()
			if main_for_relations and main_for_relations.has_method("_toggle_relations_panel"):
				main_for_relations._toggle_relations_panel()
		KEY_H, KEY_0:
			if _room_mode:
				_teleport_to_hub()
			else:
				var main_node := get_parent()
				if main_node and main_node.has_method("_toggle_town_overview"):
					main_node._toggle_town_overview()

func _update_navigation_state() -> void:
	# 中枢的绿色入口是实际传送触发区。玩家从道路走进入口时，
	# 直接执行与数字快捷键相同的街区传送，不再要求额外按 E。
	# E 仍保留作靠近入口时的手动备用触发，方便键盘操作和无障碍测试。
	if not _room_mode and is_instance_valid(_player):
		var auto_entry_zone := ""
		var auto_entry_distance := 100000.0
		for zone in ZONES:
			var distance_to_entry: float = _logical_player_position().distance_to(zone["entry"])
			if distance_to_entry < 70.0 and distance_to_entry < auto_entry_distance:
				auto_entry_zone = str(zone["id"])
				auto_entry_distance = distance_to_entry
		if not auto_entry_zone.is_empty():
			_teleport_to_zone(auto_entry_zone)
			return

	var next_zone := "hub"
	for zone in ZONES:
		var zone_rect: Rect2 = zone["rect"]
		if zone_rect.grow(18.0).has_point(_logical_player_position()):
			next_zone = str(zone["id"])
			break
	if next_zone != _current_zone_id:
		_current_zone_id = next_zone
		_set_camera_zoom(next_zone)
		_update_status("已进入 " + _zone_name(_current_zone_id) + " · 当前状态可追溯")

	# 房间内走回绿色门廊时自动回到中枢，与从中枢进入街区保持对称。
	if _room_mode and _is_near_exit():
		_teleport_to_hub()
		return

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
		var distance: float = _logical_player_position().distance_to(zone["entry"])
		if distance < closest_distance and distance < 105.0:
			closest_distance = distance
			closest_id = str(zone["id"])
	_nearby_zone_id = closest_id
	if _nearby_zone_id.is_empty():
		_prompt_label.text = "沿着道路前往街区 · 1—4 快速跳转 · H 返回中枢"
	else:
		_prompt_label.text = "走进入口自动进入「%s」   ·   E / Enter 备用   ·   数字键 %s 直接跳转" % [
			_zone_name(_nearby_zone_id), _zone_shortcut(_nearby_zone_id)
		]

func _teleport_to_zone(zone_id: String) -> void:
	var zone := _find_zone(zone_id)
	if zone.is_empty() or not is_instance_valid(_player):
		return
	var main_node := get_parent()
	if main_node and main_node.has_method("_close_town_overview"):
		main_node._close_town_overview()
	if _room_mode:
		_set_room_mode(false)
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
	if _room_mode:
		_set_room_mode(false)
	_player.global_position = HUB + Vector2(0, 135)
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
	# 先切换房间变换，再计算相机边界；否则第一帧会短暂显示旧总览坐标。
	_set_room_mode(zone_id != "hub")
	var camera := _player.get_node_or_null("Camera2D") as Camera2D
	if camera:
		camera.zoom = OVERVIEW_ZOOM if zone_id == "hub" else DISTRICT_ZOOM
		# 玩家站在机器人下方时，镜头仍以中枢中心取景，四个街区可以完整留在视野内。
		camera.position = Vector2(0, -135) if zone_id == "hub" else Vector2.ZERO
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
				var room_rect := _room_world_rect(zone["rect"] as Rect2)
				# 相机边界锁定在放大后的当前房间周围，避免出现黑边或相邻街区。
				camera.limit_left = int(room_rect.position.x - 12.0)
				camera.limit_top = int(room_rect.position.y - 12.0)
				camera.limit_right = int(room_rect.end.x + 12.0)
				camera.limit_bottom = int(room_rect.end.y + 12.0)
	_apply_hud_theme(zone_id)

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
	var shortcuts := {"forum": "1", "archive": "2", "relay": "3", "garden": "4"}
	return str(shortcuts.get(zone_id, ""))

func _room_world_rect(rect: Rect2) -> Rect2:
	if _room_transform_zone_id.is_empty():
		return rect
	var center := _room_transform_center
	return Rect2(center + (rect.position - center) * ROOM_SCALE, rect.size * ROOM_SCALE)

func _logical_to_room(point: Vector2) -> Vector2:
	if _room_transform_zone_id.is_empty():
		return point
	return _room_transform_center + (point - _room_transform_center) * ROOM_SCALE

func _room_to_logical(point: Vector2) -> Vector2:
	if _room_transform_zone_id.is_empty():
		return point
	return _room_transform_center + (point - _room_transform_center) / ROOM_SCALE

func _logical_player_position() -> Vector2:
	if not is_instance_valid(_player):
		return Vector2.ZERO
	return _room_to_logical(_player.global_position)

func _npc_logical_position(npc: Node2D) -> Vector2:
	if _room_mode and npc.has_meta("cybertown_logical_position"):
		return npc.get_meta("cybertown_logical_position")
	return npc.global_position

func _apply_room_transform() -> void:
	if _current_zone_id == "hub" or not is_instance_valid(_player):
		return
	var zone := _find_zone(_current_zone_id)
	if zone.is_empty():
		return
	_room_transform_zone_id = _current_zone_id
	_room_transform_center = (zone["rect"] as Rect2).get_center()
	# 地图的可视层、墙体、道具和地板一起缩放，保持碰撞与纹理同一坐标系。
	position = _room_transform_center * (1.0 - ROOM_SCALE)
	scale = Vector2(ROOM_SCALE, ROOM_SCALE)
	_player.global_position = _logical_to_room(_player.global_position)
	# map 节点在房间模式下按 ROOM_SCALE 放大，玩家的速度同步放大，
	# 这样换算回逻辑坐标后仍保持原版小镇的移动速度和跟随手感。
	_player.set_meta("cybertown_room_scale", ROOM_SCALE)
	for npc in get_tree().get_nodes_in_group("npcs"):
		var npc_node := npc as Node2D
		if npc_node:
			# 中枢返回或重新进入街区时，以街区标记作为 NPC 的权威逻辑出生点。
			# 这样后端状态刷新、上一街区的巡逻位置都不会把李四带到地图外。
			var marker_name := str(npc_node.get("npc_name"))
			var marker: Dictionary = NPC_MARKERS.get(marker_name, {})
			var logical_position: Vector2 = marker.get("position", npc_node.global_position)
			if npc_node.has_method("set_room_transform"):
				npc_node.set_room_transform(_room_transform_center, ROOM_SCALE)
			npc_node.set_meta("cybertown_logical_position", logical_position)
			npc_node.global_position = _logical_to_room(logical_position)

func _restore_room_transform() -> void:
	if _room_transform_zone_id.is_empty():
		return
	if is_instance_valid(_player):
		_player.global_position = _room_to_logical(_player.global_position)
		_player.remove_meta("cybertown_room_scale")
	for npc in get_tree().get_nodes_in_group("npcs"):
		var npc_node := npc as Node2D
		if npc_node and npc_node.has_meta("cybertown_logical_position"):
			npc_node.global_position = npc_node.get_meta("cybertown_logical_position")
			npc_node.remove_meta("cybertown_logical_position")
			if npc_node.has_method("clear_room_transform"):
				npc_node.clear_room_transform()
		npc.set_meta("cybertown_hide_dialogue", false)
	position = Vector2.ZERO
	scale = Vector2.ONE
	_room_transform_zone_id = ""
	_room_transform_center = Vector2.ZERO

func _set_room_mode(enabled: bool) -> void:
	if enabled and not _room_mode:
		_apply_room_transform()
	elif not enabled and _room_mode:
		_restore_room_transform()
	_room_mode = enabled
	var use_floor_point := enabled and _current_zone_id in ["forum", "archive"]
	if is_instance_valid(_player) and _player.has_method("set_floor_point_collision"):
		_player.set_floor_point_collision(use_floor_point)
	# 总览文字只服务于路线理解。街区内让背景、角色和物品成为主要信息。
	for decoration in _overview_decorations:
		if is_instance_valid(decoration):
			decoration.visible = not enabled
	# 只保留当前街区的角色，避免放大镜头中出现跨街区的 NPC。
	# 当前街区的后端气泡仍然保留，玩家能看到 NPC 的自主叙事；
	# 隐藏跨街区角色的气泡，避免信息越界和画面拥挤。
	for npc in get_tree().get_nodes_in_group("npcs"):
		var show_npc := not enabled
		if enabled:
			var zone := _find_zone(_current_zone_id)
			show_npc = not zone.is_empty() and (zone["rect"] as Rect2).grow(42.0).has_point(_npc_logical_position(npc as Node2D))
		if _player is PhysicsBody2D and npc is PhysicsBody2D:
			if use_floor_point:
				_player.add_collision_exception_with(npc)
			elif npc in _player.get_collision_exceptions():
				_player.remove_collision_exception_with(npc)
		npc.visible = show_npc
		npc.process_mode = Node.PROCESS_MODE_INHERIT if show_npc else Node.PROCESS_MODE_DISABLED
		npc.set_meta("cybertown_hide_dialogue", enabled and not show_npc)
		# 当前街区保留短气泡，跨街区角色保持安静；完整交流仍通过 E 对话面板完成。
		var dialogue_label := npc.get_node_or_null("DialogueLabel") as Label
		if dialogue_label:
			var dialogue_value := str(npc.get("current_dialogue"))
			dialogue_label.visible = show_npc and not dialogue_value.is_empty()
	if is_instance_valid(_route_label):
		_route_label.text = "街区内 · 走到门廊可返回中枢 · E 调查物品"
		_route_label.visible = enabled
	if is_instance_valid(_hud_panel):
		_hud_panel.position = Vector2(28, 28) if enabled else Vector2(470, 26)
		_hud_panel.size = Vector2(410, 132) if enabled else Vector2(390, 128)
	var prop_layer := get_node_or_null("GovernanceProps") as Node2D
	if prop_layer:
		prop_layer.visible = enabled
		# 关系图和世界目录在中枢由 R/M 显式控制；进入可玩房间后强制收起，
		# 返回中枢时不要把玩家主动关闭的面板重新打开。
	var main_node := get_parent()
	if main_node:
		var ui_layer := main_node.get_node_or_null("UILayer")
		if ui_layer:
			for child in ui_layer.get_children():
					if enabled and child.name in ["RelationsPanel", "TownCatalogPanel"]:
						child.visible = false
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
		var distance: float = _logical_player_position().distance_to(item["position"])
		if distance < nearest_distance:
			nearest_distance = distance
			nearest_id = str(item["id"])
	return nearest_id

func _item_name(item_id: String) -> String:
	for item in INTERACTABLE_ITEMS:
		if str(item["id"]) == item_id:
			return str(item["name"])
	return "物品"

func _item_position(item_id: String) -> Vector2:
	for item in INTERACTABLE_ITEMS:
		if str(item["id"]) == item_id:
			return item["position"] as Vector2
	return Vector2.ZERO

func _item_zone(item_id: String) -> String:
	for item in INTERACTABLE_ITEMS:
		if str(item["id"]) == item_id:
			return str(item["zone"])
	return ""

func _is_near_exit() -> bool:
	if not _room_mode or not is_instance_valid(_player):
		return false
	var zone := _find_zone(_current_zone_id)
	return not zone.is_empty() and _logical_player_position().distance_to(zone["entry"]) < 78.0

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
		# 本地先完成调查反馈，后端异步写入权威动作与证据链；
		# 后端暂不可用时仍可继续探索，不让网络状态阻断玩法。
		if is_instance_valid(_api_client) and _api_client.has_method("inspect_scene_item"):
			_api_client.inspect_scene_item(item_id, _current_zone_id, str(item["action"]))
		_nearby_item_id = ""
		queue_redraw()
		return

func _on_world_action_received(item_id: String, verdict: Dictionary) -> void:
	if item_id.is_empty():
		return
	var accepted := bool(verdict.get("accepted", false))
	_record_interaction("item_verdict", {
		# 回包可能在玩家已经走出街区后到达；以道具白名单中的真实街区为准，
		# 避免把异步裁决错误归到玩家当前所在的位置。
		"district": _item_zone(item_id) if not _item_zone(item_id).is_empty() else _current_zone_id,
		"item_id": item_id,
		"accepted": accepted,
		"code": str(verdict.get("code", "unknown")),
		"trace_id": str(verdict.get("trace_id", "")),
		"decision_id": str(verdict.get("decision_id", "")),
	})
	if is_instance_valid(_route_label) and _room_mode:
		_route_label.text = "调查已写入后端证据链" if accepted else "调查已记录 · 后端稍后同步"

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
		_route_label.text = "互动已记录 · 当前状态已更新"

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
		# 精灵表每格约 362px，按小型地面道具渲染，避免盖住角色和道路。
		prop.scale = Vector2(0.065, 0.065)
		prop.z_index = 4
		prop.set_meta("item_id", str(item["id"]))
		prop_layer.add_child(prop)

func _draw_current_room() -> void:
	var zone := _find_zone(_current_zone_id)
	if zone.is_empty():
		return
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 镜头边缘使用连续的地面底层。它覆盖房间素材外的透明边缘，
	# 让玩家看到的是可继续行走的门廊地面，而不是黑色或空白画布。
	var underlay := _room_underlay_color(_current_zone_id)
	var underlay_rect := Rect2(rect.position - Vector2(220, 220), rect.size + Vector2(440, 440))
	draw_rect(underlay_rect, underlay, true)
	_draw_tile_floor(underlay_rect, underlay.lightened(0.05), underlay.lightened(0.12), Vector2(32, 32))
	match _current_zone_id:
		"forum":
			_draw_forum(zone)
		"archive":
			_draw_archive(zone)
		"relay":
			_draw_relay(zone)
		"garden":
			_draw_garden(zone)
	# 底图本身已经包含门廊和台阶；这里只保留一条很轻的离开提示，
	# 避免在真实素材上再叠加醒目的蓝色几何框。
	if _is_near_exit():
		var entry: Vector2 = zone["entry"]
		draw_arc(entry, 34.0 + sin(_pulse * 2.2) * 2.0, 0, TAU, 24, Color(accent, 0.75), 2.0)

func _room_underlay_color(zone_id: String) -> Color:
	match zone_id:
		"forum":
			return Color("#71806F")
		"archive":
			return Color("#8C5A45")
		"relay":
			return Color("#59636A")
		"garden":
			return Color("#4E895D")
	return Color("#526070")

func _draw() -> void:
	if _room_mode:
		_draw_current_room()
		return
	# 中枢使用深靛宇宙广场作为底色。星点、柔和星云和轨道线让四个明亮街区
	# 像悬浮在同一片世界中，同时把旧版规则棋盘格完全移除。
	_draw_cosmic_background()

	# 四条道路使用各自的弧线通道，彼此留出清晰间距，并准确落到四个门廊入口。
	var paths: Array[Dictionary] = [
		{"points": _curve_points(Vector2(540, 538), Vector2(540, 570), Vector2(790, 602), Vector2(1012, 588)), "accent": Color("#56D6A0")},
		{"points": _curve_points(Vector2(1690, 538), Vector2(1690, 570), Vector2(1460, 602), Vector2(1238, 588)), "accent": Color("#B99BFF")},
		{"points": _curve_points(Vector2(540, 748), Vector2(540, 716), Vector2(790, 698), Vector2(1012, 712)), "accent": Color("#FFB969")},
		{"points": _curve_points(Vector2(1690, 748), Vector2(1690, 716), Vector2(1460, 698), Vector2(1238, 712)), "accent": Color("#57D7D0")}
	]
	for route in paths:
		_draw_road(route["points"], route["accent"])
	_draw_central_concourse()

	# 四个具有不同空间结构的街区。
	_draw_forum(ZONES[0])
	_draw_archive(ZONES[1])
	_draw_relay(ZONES[2])
	_draw_garden(ZONES[3])
	_draw_entry_bridges()

	_draw_central_bot()

	# 角色责任色环。
	for npc_name in NPC_MARKERS:
		var marker: Dictionary = NPC_MARKERS[npc_name]
		var p: Vector2 = marker["position"] + Vector2(0, 34)
		draw_circle(p, 26.0, Color(marker["accent"], 0.16))
		draw_arc(p, 26.0 + sin(_pulse * 2.2) * 2.0, 0, TAU, 28, Color(marker["accent"], 0.92), 2.0)

func _draw_cosmic_background() -> void:
	draw_rect(Rect2(Vector2.ZERO, WORLD_SIZE), Color("#070B1B"), true)
	draw_rect(Rect2(Vector2(28, 28), WORLD_SIZE - Vector2(56, 56)), Color("#0D1730"), true)
	# 叠加几层低透明度星云，让中心区域有空间深度又不抢街区的可读性。
	for layer in range(7):
		var radius := 460.0 + float(layer) * 88.0
		draw_circle(Vector2(520, 580), radius, Color(0.18, 0.25, 0.62, 0.038 - float(layer) * 0.0045))
	for layer in range(6):
		var radius := 380.0 + float(layer) * 92.0
		draw_circle(Vector2(1710, 760), radius, Color(0.35, 0.18, 0.58, 0.034 - float(layer) * 0.004))
	# 中央加入低对比度的蓝紫色光晕和青色粒子带，把四个街区自然收拢到同一座中枢。
	for layer in range(5):
		var center_radius := 220.0 + float(layer) * 58.0
		draw_circle(HUB, center_radius, Color(0.16, 0.34, 0.70, 0.028 - float(layer) * 0.004))
	_draw_nebula_ribbon(Vector2(1125, 650), 350.0, Color("#6D7BFF"), -0.7)
	# 固定种子的星点，避免每帧随机跳动；大小和亮度随时间轻微呼吸。
	for index in range(118):
		var x := float((index * 139 + 73) % 2140 + 55)
		var y := float((index * 83 + 41) % 1190 + 55)
		var twinkle := 0.42 + 0.30 * sin(_pulse * 1.3 + float(index) * 0.71)
		var star_color := Color("#CDEBFF") if index % 3 else Color("#D7C8FF")
		draw_circle(Vector2(x, y), 1.2 + float(index % 3) * 0.7, Color(star_color, twinkle))
	# 中枢轨道光带与流动星云，给道路和机器人留出一个有层次的视觉焦点。
	draw_arc(HUB, 236.0 + sin(_pulse * 0.22) * 5.0, -0.22, PI * 0.92, 64, Color("#4C72C7", 0.44), 3.0)
	draw_arc(HUB, 278.0, PI * 1.10, TAU * 1.72, 64, Color("#A66BF0", 0.34), 2.0)
	draw_arc(HUB, 320.0, 0.1, PI * 0.78, 64, Color("#47D7D1", 0.28), 2.0)
	_draw_nebula_ribbon(Vector2(640, 730), 330.0, Color("#5B7CFF"), 0.2)
	_draw_nebula_ribbon(Vector2(1560, 520), 290.0, Color("#C56AFF"), 2.2)
	_draw_nebula_ribbon(Vector2(1100, 960), 260.0, Color("#44D6D1"), 1.1)
	# 连接星点形成几组简洁星座，避免背景只剩单调纯色。
	var constellations := [
		PackedVector2Array([Vector2(820, 360), Vector2(900, 300), Vector2(980, 335), Vector2(1045, 260)]),
		PackedVector2Array([Vector2(1170, 910), Vector2(1240, 850), Vector2(1325, 890), Vector2(1400, 820)])
	]
	for constellation in constellations:
		draw_polyline(constellation, Color("#9CB7FF", 0.20), 1.5, true)
		for point in constellation:
			draw_circle(point, 3.0, Color("#DDF5FF", 0.72))
	draw_rect(Rect2(Vector2(48, 48), WORLD_SIZE - Vector2(96, 96)), Color("#6E8CD3", 0.45), false, 2.0)

func _draw_nebula_ribbon(center: Vector2, radius: float, color: Color, phase: float) -> void:
	for strip in range(3):
		var points := PackedVector2Array()
		for index in range(30):
			var t := float(index) / 29.0
			var angle := phase + t * PI * 1.1 + float(strip) * 0.08
			var distance := radius * (0.55 + t * 0.45)
			var point := center + Vector2(cos(angle), sin(angle)) * distance
			point += Vector2(0, sin(t * PI * 3.0 + _pulse * 0.18 + float(strip)) * 16.0)
			points.append(point)
		draw_polyline(points, Color(color, 0.10 - float(strip) * 0.018), 18.0 - float(strip) * 4.0, true)

func _curve_points(start: Vector2, control_a: Vector2, control_b: Vector2, finish: Vector2) -> PackedVector2Array:
	var points := PackedVector2Array()
	for index in range(25):
		var t := float(index) / 24.0
		var u := 1.0 - t
		var point := u * u * u * start + 3.0 * u * u * t * control_a + 3.0 * u * t * t * control_b + t * t * t * finish
		points.append(point)
	return points

func _draw_road(points: PackedVector2Array, accent: Color) -> void:
	# 道路改为轻薄的玻璃光轨，避免大面积灰色板状路面切断中枢空间。
	draw_polyline(points, Color(accent, 0.12), 66.0, true)
	draw_polyline(points, Color("#0A1429", 0.92), 52.0, true)
	draw_polyline(points, Color("#1B3150", 0.96), 40.0, true)
	draw_polyline(points, Color(accent, 0.48), 2.0, true)
	draw_polyline(points, Color("#E7F7FF", 0.28), 1.0, true)
	for segment_index in range(points.size() - 1):
		var start := points[segment_index]
		var finish := points[segment_index + 1]
		draw_dashed_line(start, finish, Color(accent, 0.76), 2.0, 28.0)
		var length := start.distance_to(finish)
		var steps := maxi(1, int(length / 110.0))
		for step in range(1, steps):
			var point := start.lerp(finish, float(step) / float(steps))
			draw_circle(point, 3.0, Color(accent, 0.58))
			draw_circle(point, 1.2, Color("#F7FBFF", 0.9))
	for point in points:
		if point == points[0] or point == points[points.size() - 1]:
			draw_circle(point, 10.0, Color("#0D162C", 0.90))
			draw_circle(point, 6.0, Color(accent, 0.82))
			draw_circle(point, 2.5, Color("#F7FBFF", 0.96))

func _draw_entry_bridges() -> void:
	# 门廊台阶属于街区素材，补上最后一小段透明步道，确保道路视觉上真正落到入口内侧。
	for zone in ZONES:
		var entry: Vector2 = zone["entry"]
		var direction := Vector2(0, -1) if str(zone["side"]) == "bottom" else Vector2(0, 1)
		var inner := entry + direction * 26.0
		var accent: Color = zone["accent"]
		draw_polyline(PackedVector2Array([entry, inner]), Color(accent, 0.12), 66.0, true)
		draw_polyline(PackedVector2Array([entry, inner]), Color("#0A1429", 0.92), 52.0, true)
		draw_polyline(PackedVector2Array([entry, inner]), Color("#1B3150", 0.96), 40.0, true)
		draw_line(entry, inner, Color(accent, 0.78), 2.0)
		draw_circle(inner, 7.0, Color(accent, 0.78))
		draw_circle(inner, 2.5, Color("#FFFFFF", 0.96))

func _draw_central_concourse() -> void:
	# 四条步道在机器人周围汇入细轨道线，保持圆球本体干净，不制造厚重圆环。
	draw_arc(HUB, 112.0 + sin(_pulse * 0.5) * 2.0, 0.0, TAU, 64, Color("#DDE7E5", 0.25), 2.0)
	draw_arc(HUB, 132.0, 0.0, TAU, 64, Color("#6AC9D8", 0.18), 1.5)
	for point in [HUB + Vector2(-112, -52), HUB + Vector2(112, -52), HUB + Vector2(112, 52), HUB + Vector2(-112, 52)]:
		draw_circle(point, 8.0, Color("#0F182D", 0.92))
		draw_circle(point, 5.0, Color("#F5D58E", 0.85))

func _draw_central_bot() -> void:
	# 圆球机器人取代旧的环形中枢。表情按状态循环，保持中心位置有生命感。
	var state_index := int(_pulse / 2.8) % 6
	for radius in [118.0, 100.0, 88.0]:
		var alpha := 0.012 if radius > 100.0 else 0.022
		draw_circle(HUB, radius + sin(_pulse * 1.2) * 1.5, Color(0.30, 0.72, 0.88, alpha))
	draw_arc(HUB, 85.0 + sin(_pulse * 1.6) * 1.5, 0.0, TAU, 48, Color("#E9C778", 0.70), 2.0)
	draw_circle(HUB, 74.0, Color("#05070D"))
	draw_circle(HUB, 70.0, Color("#10131B"))
	draw_arc(HUB, 70.0, 0.0, TAU, 48, Color("#BFCBD4", 0.78), 1.5)
	# 顶部与底部的小光点强化圆球机器人识别，使用金色和青色作为状态灯。
	draw_circle(HUB + Vector2(0, -78), 4.0, Color("#FFE09A", 0.94))
	draw_circle(HUB + Vector2(0, 78), 3.5, Color("#77E6DF", 0.88))
	match state_index:
		0:
			_draw_bot_eye(HUB + Vector2(-27, -13), Vector2(10, 21), -0.18, Color("#FFFDF4"))
			_draw_bot_eye(HUB + Vector2(27, -13), Vector2(10, 21), 0.18, Color("#FFFDF4"))
			draw_arc(HUB + Vector2(0, 20), 17.0, 0.18, PI - 0.18, 20, Color("#FFFDF4"), 3.0)
		1:
			_draw_bot_eye(HUB + Vector2(-27, -15), Vector2(10, 14), 0.0, Color("#9DE9E3"))
			_draw_bot_eye(HUB + Vector2(27, -15), Vector2(10, 14), 0.0, Color("#9DE9E3"))
			draw_line(HUB + Vector2(-17, 24), HUB + Vector2(17, 24), Color("#D9FBFF"), 3.0)
			for index in range(3):
				draw_circle(HUB + Vector2(-10 + index * 10, 10), 2.2, Color("#55D8FF"))
		2:
			_draw_bot_eye(HUB + Vector2(-27, -13), Vector2(10, 18), -0.10, Color("#FFFFFF"))
			draw_circle(HUB + Vector2(27, -13), 9.0, Color("#D9F3EA"))
			draw_circle(HUB + Vector2(27, -13), 3.0, Color("#182138"))
			draw_arc(HUB + Vector2(2, 22), 13.0, 0.2, PI - 0.2, 18, Color("#D9FBFF"), 3.0)
		3:
			_draw_bot_eye(HUB + Vector2(-27, -13), Vector2(11, 18), 0.0, Color("#FFFFFF"))
			_draw_bot_eye(HUB + Vector2(27, -13), Vector2(11, 18), 0.0, Color("#FFFFFF"))
			draw_arc(HUB + Vector2(0, 16), 22.0, 0.12, PI - 0.12, 24, Color("#FFFDF4"), 4.0)
		4:
			draw_circle(HUB + Vector2(-27, -13), 11.0, Color("#FFFDF4"))
			draw_circle(HUB + Vector2(27, -13), 11.0, Color("#FFFDF4"))
			draw_circle(HUB + Vector2(-27, -13), 3.0, Color("#1B2840"))
			draw_circle(HUB + Vector2(27, -13), 3.0, Color("#1B2840"))
			draw_circle(HUB + Vector2(0, 24), 8.0, Color("#FFFFFF"), false, 3.0)
		5:
			draw_line(HUB + Vector2(-39, -12), HUB + Vector2(-16, -8), Color("#FFFDF4"), 4.0)
			draw_line(HUB + Vector2(16, -8), HUB + Vector2(39, -12), Color("#FFFDF4"), 4.0)
	draw_circle(HUB + Vector2(0, -52), 3.0, Color("#DDF9FF", 0.86))

func _draw_bot_eye(center: Vector2, radius: Vector2, rotation: float, color: Color) -> void:
	var points := PackedVector2Array()
	for index in range(20):
		var angle := TAU * float(index) / 20.0
		var local := Vector2(cos(angle) * radius.x, sin(angle) * radius.y).rotated(rotation)
		points.append(center + local)
	draw_colored_polygon(points, color)

func _draw_forum(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 关系广场是完整的庭院场景，不再用几何图形代替建筑和地面。
	draw_texture_rect(FORUM_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	# 水面只保留总览中的轻微动态高光，房间内不覆盖真实喷泉素材。
	if not _room_mode:
		var fountain := rect.get_center()
		draw_arc(fountain, 39.0 + sin(_pulse * 2.0) * 1.5, 0, TAU, 32, Color(accent, 0.45), 2.0)
	_draw_item_token(_item_position("forum_design"), accent, 2)

func _draw_archive(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 档案馆使用完整阅览室场景，书架、档案柜、修复桌和证据展柜均来自独立素材。
	draw_texture_rect(ARCHIVE_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	if not _room_mode:
		draw_circle(rect.get_center() + Vector2(190, 55), 18.0 + sin(_pulse * 2.0) * 1.5, Color(accent, 0.20), false, 2.0)
	_draw_item_token(_item_position("archive_seal"), accent, 3)
	_draw_item_token(_item_position("archive_register"), accent, 4)

func _draw_relay(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 回放台使用完整控制室场景，服务器墙、回放屏、控制台和审计桌可直接辨认。
	draw_texture_rect(RELAY_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	if not _room_mode:
		draw_circle(rect.get_center() + Vector2(-120, 120), 16.0 + sin(_pulse * 2.0) * 1.5, Color(accent, 0.20), false, 2.0)
	_draw_item_token(_item_position("relay_index"), accent, 5)
	_draw_item_token(_item_position("relay_hash"), accent, 6)

func _draw_garden(zone: Dictionary) -> void:
	var rect: Rect2 = zone["rect"]
	var accent: Color = zone["accent"]
	# 静默花园使用完整户外庭院场景，温室、环形步道、水池、树木、花坛和亭台均已绘制。
	draw_texture_rect(GARDEN_ROOM_GENERATED_TEXTURE, rect, false, Color.WHITE)
	if not _room_mode:
		draw_arc(rect.get_center() + Vector2(0, 55), 86.0 + sin(_pulse * 1.8) * 1.5, 0, TAU, 32, Color(accent, 0.38), 2.0)
	_draw_item_token(_item_position("garden_pass"), accent, 7)
	_draw_item_token(_item_position("garden_memory"), accent, 8)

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

func _draw_porch(rect: Rect2, side: String, accent: Color, opening_center: float = -1.0) -> void:
	var center_x := rect.get_center().x if opening_center < 0.0 else opening_center
	var center := Vector2(center_x, rect.end.y) if side == "bottom" else Vector2(center_x, rect.position.y)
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
		var zone_id := str(zone["id"])
		var body := StaticBody2D.new()
		body.name = "Walls_" + zone_id
		add_child(body)
		var rect: Rect2 = zone["rect"]
		var side := str(zone["side"])
		var opening_width := 150.0
		var opening_center := float((zone["entry"] as Vector2).x)

		# 三张最新标注图直接作为权威碰撞来源：透明遮罩中不透明的红框
		# 才会生成碰撞多边形，所有未标红的地板保持可走。这里不再叠加
		# 旧的整段外墙或 visual boundary，避免把绿色通道/地板误封。
		match zone_id:
			"forum":
				_add_bitmap_collision(body, FORUM_COLLISION_MASK, rect)
				continue
			"archive":
				_add_bitmap_collision(body, ARCHIVE_COLLISION_MASK, rect)
				continue
			"garden":
				_add_bitmap_collision(body, GARDEN_COLLISION_MASK, rect)
				continue
			"relay":
				# 回放台继续使用已验证的逐框碰撞；绿色通道和桌面椭圆
				# 不创建碰撞，保证从入口到桌边可以连续行走。
				var relay_origin := Vector2(95, 785)
				var relay_scale := Vector2(rect.size.x / 610.0, rect.size.y / 410.0)
				for equipment in [
					Rect2(101, 799, 257, 53), Rect2(470, 799, 232, 27),
					Rect2(475, 835, 216, 24), Rect2(686, 824, 14, 340),
					Rect2(124, 843, 111, 258),
					Rect2(528, 868, 156, 195), Rect2(603, 1067, 68, 34),
					Rect2(304, 902, 176, 30), Rect2(308, 934, 179, 38),
					Rect2(306, 962, 37, 62), Rect2(450, 975, 43, 49),
					Rect2(386, 1046, 29, 16), Rect2(329, 1085, 27, 39),
					Rect2(449, 1087, 22, 36), Rect2(385, 1130, 33, 32),
					Rect2(101, 1166, 245, 17), Rect2(453, 1166, 248, 17),
					Rect2(117, 1097, 47, 37), Rect2(117, 1133, 21, 13),
					Rect2(659, 1111, 21, 31)
				]:
					var scaled_position: Vector2 = rect.position + (equipment.position - relay_origin) * relay_scale
					var scaled_size: Vector2 = equipment.size * relay_scale
					_add_rect_obstacle(body, Rect2(scaled_position, scaled_size))
				continue

		# 保留未使用遮罩街区的外墙门廊结构作为安全回退。
		_add_open_boundary(body, rect, side, opening_center, opening_width)
		for furniture in [
			Rect2(125, 160, 323, 11), Rect2(483, 160, 188, 11),
			Rect2(447, 175, 39, 11), Rect2(114, 165, 11, 271),
			Rect2(674, 168, 11, 271), Rect2(125, 247, 353, 42),
			Rect2(450, 305, 137, 38), Rect2(626, 306, 49, 36)
		]:
			_add_rect_obstacle(body, furniture)
		_add_visual_boundary(body, rect, side, opening_center, opening_width, _visual_wall_inset(zone_id))

func _add_bitmap_collision(body: StaticBody2D, mask_path: String, rect: Rect2) -> void:
	"""Convert a red-box alpha mask into room-space collision polygons."""
	# 通过 Godot 导入器读取 res:// 纹理，兼容编辑器和导出包；
	# 直接 Image.load_from_file 会在导出检查时产生资源警告。
	var mask_texture := load(mask_path) as Texture2D
	var image: Image = mask_texture.get_image() if mask_texture != null else null
	if image == null or image.is_empty():
		push_warning("无法加载街区碰撞遮罩: " + mask_path)
		return
	var bitmap := BitMap.new()
	bitmap.create_from_image_alpha(image, 0.5)
	var image_size := image.get_size()
	var source_rect := Rect2i(Vector2i.ZERO, image_size)
	var pixel_to_room := Vector2(
		rect.size.x / float(image_size.x),
		rect.size.y / float(image_size.y)
	)
	if mask_path in [FORUM_COLLISION_MASK, ARCHIVE_COLLISION_MASK]:
		_add_solid_pixel_runs(body, bitmap, rect.position, pixel_to_room)
		return
	for source_polygon in bitmap.opaque_to_polygons(source_rect, 2.0):
		if source_polygon.size() < 3:
			continue
		var room_polygon := PackedVector2Array()
		for point in source_polygon:
			room_polygon.append(rect.position + Vector2(point.x * pixel_to_room.x, point.y * pixel_to_room.y))
		var collision := CollisionPolygon2D.new()
		collision.polygon = room_polygon
		body.add_child(collision)

# 相邻行中起止相同的红色像素段合并成矩形，保留凹角、孔洞和单像素通道。
func _add_solid_pixel_runs(body: StaticBody2D, bitmap: BitMap, origin: Vector2, pixel_size: Vector2) -> void:
	var size_px := bitmap.get_size()
	var active := {}
	for y in range(size_px.y + 1):
		var next := {}
		var x := 0
		while y < size_px.y and x < size_px.x:
			if not bitmap.get_bit(x, y):
				x += 1
				continue
			var left := x
			x += 1
			while x < size_px.x and bitmap.get_bit(x, y):
				x += 1
			var span := Vector2i(left, x)
			next[span] = active.get(span, y)
		for span: Vector2i in active:
			if not next.has(span):
				var top: int = active[span]
				var corner := origin + Vector2(span.x, top) * pixel_size
				var extent := Vector2(span.y - span.x, y - top) * pixel_size
				_add_rect_obstacle(body, Rect2(corner, extent))
		active = next

func _add_open_boundary(body: StaticBody2D, rect: Rect2, side: String, opening_center: float, opening_width: float) -> void:
	var left := rect.position.x
	var right := rect.end.x
	var top := rect.position.y
	var bottom := rect.end.y
	var opening_left := opening_center - opening_width / 2.0
	var opening_right := opening_center + opening_width / 2.0
	_add_wall_segment(body, Vector2(left, (top + bottom) / 2.0), Vector2(WALL_THICKNESS, rect.size.y))
	_add_wall_segment(body, Vector2(right, (top + bottom) / 2.0), Vector2(WALL_THICKNESS, rect.size.y))
	if side == "bottom":
		# 底部门廊打开，顶部保持完整外墙。
		_add_wall_segment(body, Vector2((left + right) / 2.0, top), Vector2(rect.size.x, WALL_THICKNESS))
		_add_wall_if_positive(body, Vector2((left + opening_left) / 2.0, bottom), Vector2(opening_left - left, WALL_THICKNESS))
		_add_wall_if_positive(body, Vector2((opening_right + right) / 2.0, bottom), Vector2(right - opening_right, WALL_THICKNESS))
	else:
		# 顶部门廊打开，底部保持完整外墙。
		_add_wall_segment(body, Vector2((left + right) / 2.0, bottom), Vector2(rect.size.x, WALL_THICKNESS))
		_add_wall_if_positive(body, Vector2((left + opening_left) / 2.0, top), Vector2(opening_left - left, WALL_THICKNESS))
		_add_wall_if_positive(body, Vector2((opening_right + right) / 2.0, top), Vector2(right - opening_right, WALL_THICKNESS))

func _visual_wall_inset(zone_id: String) -> float:
	match zone_id:
		"forum", "archive":
			return 72.0
		"relay", "garden":
			return 42.0
	return 32.0

func _add_visual_boundary(body: StaticBody2D, rect: Rect2, side: String, opening_center: float, opening_width: float, inset: float) -> void:
	var left := rect.position.x
	var right := rect.end.x
	var boundary_y := rect.end.y - inset if side == "bottom" else rect.position.y + inset
	var opening_left := opening_center - opening_width / 2.0
	var opening_right := opening_center + opening_width / 2.0
	_add_wall_if_positive(body, Vector2((left + opening_left) / 2.0, boundary_y), Vector2(opening_left - left, WALL_THICKNESS))
	_add_wall_if_positive(body, Vector2((opening_right + right) / 2.0, boundary_y), Vector2(right - opening_right, WALL_THICKNESS))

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

func _add_ellipse_obstacle(parent: StaticBody2D, at: Vector2, radii: Vector2) -> void:
	"""Add an ellipse footprint without turning the surrounding floor into a wall."""
	var shape := CollisionPolygon2D.new()
	var points := PackedVector2Array()
	for index in range(32):
		var angle := TAU * float(index) / 32.0
		points.append(Vector2(cos(angle) * radii.x, sin(angle) * radii.y))
	shape.position = at
	shape.polygon = points
	parent.add_child(shape)

func _build_labels() -> void:
	_add_label("晨曦镇 · AI 叙事中枢", Vector2(94, 30), 30, Color("#E3F7FF"), 650)
	_add_label("四个可探索街区 · 角色、记忆与关系在同一世界中生长", Vector2(98, 68), 14, Color("#8CBFD2"), 820)
	for zone in ZONES:
		var rect: Rect2 = zone["rect"]
		var accent: Color = zone["accent"]
		_add_badge(str(zone["name"]), rect.position + Vector2(20, 18), accent)
		_add_label(str(zone["purpose"]), rect.position + Vector2(24, 64), 13, Color(accent, 0.96), 440)
	_add_label("中枢 AI", HUB + Vector2(-42, -116), 16, Color("#F4DCA1"), 120)
	_add_label("WASD 移动  ·  走进入口自动进入  ·  H 总览  ·  E 互动", Vector2(96, 1230), 14, Color("#A9C9D9"), 1200)
	for npc_name in NPC_MARKERS:
		var marker: Dictionary = NPC_MARKERS[npc_name]
		_add_label("● " + npc_name, marker["position"] + Vector2(-28, -64), 14, Color("#FFFFFF"), 140)

func _add_label(text_value: String, at: Vector2, font_size: int, color: Color, width: float) -> Label:
	var label := Label.new()
	label.text = text_value
	label.position = at
	label.size = Vector2(width, 34)
	label.add_theme_font_override("font", ALIBABA_FONT)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_shadow_color", Color(0.01, 0.02, 0.04, 0.94))
	label.add_theme_constant_override("shadow_offset_x", 2)
	label.add_theme_constant_override("shadow_offset_y", 2)
	if font_size >= 20:
		label.add_theme_color_override("font_outline_color", Color(color, 0.48))
		label.add_theme_constant_override("outline_size", 1)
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
	label.add_theme_font_override("font", ALIBABA_FONT)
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
	var panel := Panel.new()
	_hud_panel = panel
	panel.position = Vector2(460, 26)
	panel.size = Vector2(360, 118)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.025, 0.05, 0.12, 0.64)
	style.border_color = Color("#9BB5FF", 0.82)
	style.set_border_width_all(1)
	style.corner_radius_top_left = 18
	style.corner_radius_top_right = 18
	style.corner_radius_bottom_left = 18
	style.corner_radius_bottom_right = 18
	style.shadow_color = Color(0.01, 0.02, 0.08, 0.64)
	style.shadow_size = 24
	panel.add_theme_stylebox_override("panel", style)
	root.add_child(panel)
	var sheen := ColorRect.new()
	sheen.position = Vector2(18, 8)
	sheen.size = Vector2(184, 2)
	sheen.color = Color("#DCE6FF", 0.76)
	sheen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(sheen)
	var edge := ColorRect.new()
	edge.position = Vector2(350, 20)
	edge.size = Vector2(1, 70)
	edge.color = Color("#7FE4DD", 0.34)
	edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(edge)
	var base_line := ColorRect.new()
	base_line.position = Vector2(18, 106)
	base_line.size = Vector2(324, 1)
	base_line.color = Color("#86A5DC", 0.22)
	base_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(base_line)
	var accent_dot := ColorRect.new()
	accent_dot.position = Vector2(18, 16)
	accent_dot.size = Vector2(7, 7)
	accent_dot.color = Color("#7FE4DD", 0.92)
	accent_dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(accent_dot)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 30)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_right", 18)
	margin.add_theme_constant_override("margin_bottom", 9)
	panel.add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 3)
	margin.add_child(column)
	var title := Label.new()
	title.text = "晨曦镇 · 街区导航"
	title.add_theme_font_override("font", ALIBABA_FONT)
	title.add_theme_font_size_override("font_size", 17)
	title.add_theme_color_override("font_color", Color("#F3F8E8"))
	title.add_theme_color_override("font_outline_color", Color("#2A315C", 0.85))
	title.add_theme_constant_override("outline_size", 1)
	_hud_title = title
	column.add_child(title)
	_status_label = Label.new()
	_status_label.text = "当前位于中央治理中枢"
	_status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status_label.add_theme_font_override("font", ALIBABA_FONT)
	_status_label.add_theme_font_size_override("font_size", 13)
	_status_label.add_theme_color_override("font_color", Color("#C4E4D6"))
	column.add_child(_status_label)
	_prompt_label = Label.new()
	_prompt_label.text = "WASD / 方向键行走   ·   走进入口自动进入   ·   E 互动"
	_prompt_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_prompt_label.add_theme_font_override("font", ALIBABA_FONT)
	_prompt_label.add_theme_font_size_override("font_size", 12)
	_prompt_label.add_theme_color_override("font_color", Color("#F2D89A"))
	column.add_child(_prompt_label)
	_route_label = Label.new()
	_route_label.text = "四区入口已连通   ·   1—4 快速跳转   ·   H 返回中枢"
	_route_label.add_theme_font_override("font", ALIBABA_FONT)
	_route_label.add_theme_font_size_override("font_size", 11)
	_route_label.add_theme_color_override("font_color", Color("#A4C7B8"))
	column.add_child(_route_label)
	_apply_hud_theme("hub")

func _apply_hud_theme(zone_id: String) -> void:
	if not is_instance_valid(_hud_panel):
		return
	var accent := Color("#90A6FF")
	var background := Color(0.025, 0.05, 0.12, 0.64)
	var title_text := "晨曦镇 · 中枢导航"
	match zone_id:
		"forum":
			accent = Color("#53D88A")
			background = Color(0.05, 0.16, 0.13, 0.76)
			title_text = "关系广场 · 互动导航"
		"archive":
			accent = Color("#C58CFF")
			background = Color(0.12, 0.08, 0.18, 0.76)
			title_text = "记忆档案馆 · 互动导航"
		"relay":
			accent = Color("#FFB44D")
			background = Color(0.17, 0.11, 0.06, 0.76)
			title_text = "证据回放台 · 互动导航"
		"garden":
			accent = Color("#52D6D0")
			background = Color(0.04, 0.15, 0.16, 0.76)
			title_text = "静默花园 · 互动导航"
	var style := StyleBoxFlat.new()
	style.bg_color = background
	style.border_color = Color(accent, 0.9)
	style.set_border_width_all(1)
	style.corner_radius_top_left = 18
	style.corner_radius_top_right = 18
	style.corner_radius_bottom_left = 18
	style.corner_radius_bottom_right = 18
	style.shadow_color = Color(0.01, 0.02, 0.08, 0.64)
	style.shadow_size = 24
	_hud_panel.add_theme_stylebox_override("panel", style)
	if is_instance_valid(_hud_title):
		_hud_title.text = title_text
		_hud_title.add_theme_font_override("font", ALIBABA_FONT)
		_hud_title.add_theme_color_override("font_color", Color(accent.lightened(0.25), 1.0))
	if is_instance_valid(_status_label):
		_status_label.add_theme_color_override("font_color", Color(accent.lightened(0.22), 1.0))
	if is_instance_valid(_prompt_label):
		_prompt_label.add_theme_color_override("font_color", Color("#F4D48B"))
	if is_instance_valid(_route_label):
		_route_label.add_theme_color_override("font_color", Color(accent, 0.72))

func _update_status(message: String) -> void:
	if is_instance_valid(_status_label):
		_status_label.text = message
