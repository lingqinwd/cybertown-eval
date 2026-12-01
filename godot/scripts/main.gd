# 主场景脚本
extends Node2D

# NPC节点引用
@onready var npc_zhang: Node2D = $NPCs/NPC_Zhang
@onready var npc_li: Node2D = $NPCs/NPC_Li
@onready var npc_wang: Node2D = $NPCs/NPC_Wang
@onready var npc_zhao: Node2D = $NPCs/NPC_Zhao

# API客户端
var api_client: Node = null
var catalog_panel: Control = null
var relations_panel: Control = null
var expanded_map: Node2D = null
var overview_panel: Control = null

# NPC状态更新计时器
var status_update_timer: float = 0.0

func _ready():
	print("[INFO] 主场景初始化")
	_disable_legacy_collisions()
	
	# 关系面板（右上角，按 R 显示/隐藏）。只读 /relations/graph，不影响对话逻辑
	# 必须挂在 CanvasLayer 下：Control 直接挂 Node2D 时锚点相对零尺寸父矩形，会被推出屏幕
	var ui_layer := CanvasLayer.new()
	ui_layer.name = "UILayer"
	ui_layer.layer = 10
	add_child(ui_layer)

	var panel_script: GDScript = load("res://scripts/relations_panel.gd")
	if panel_script:
		relations_panel = panel_script.new()
		relations_panel.name = "RelationsPanel"
		relations_panel.visible = false
		ui_layer.add_child(relations_panel)
	else:
		print("[WARN] 关系面板脚本未找到")

	var catalog_panel_script: GDScript = load("res://scripts/town_catalog_panel.gd")
	if catalog_panel_script:
		catalog_panel = catalog_panel_script.new()
		catalog_panel.name = "TownCatalogPanel"
		catalog_panel.visible = false
		ui_layer.add_child(catalog_panel)
	else:
		print("[WARN] 世界目录面板脚本未找到")

	# 扩展运行地图把四个主题街区真正绘制成可移动的独立空间。
	# 现有街区底图、碰撞遮罩和入口作为冻结基线，只重做中枢与交互层。
	var map_script: GDScript = load("res://scripts/room_district_map.gd")
	if map_script:
		print("[INFO] 运行地图脚本: ", map_script.resource_path)
		expanded_map = map_script.new()
		expanded_map.name = "ExpandedTownMap"
		add_child(expanded_map)
		move_child(expanded_map, 0)
		_configure_npc_roaming()
	else:
		print("[WARN] 扩展运行地图脚本未找到")

	var overview_script: GDScript = load("res://scripts/town_overview_panel.gd")
	if overview_script:
		var overview_layer := CanvasLayer.new()
		overview_layer.name = "OverviewLayer"
		overview_layer.layer = 60
		add_child(overview_layer)
		overview_panel = overview_script.new()
		overview_panel.name = "TownOverviewPanel"
		overview_layer.add_child(overview_panel)
		overview_panel.set_map(expanded_map)
		overview_panel.zone_requested.connect(_on_overview_zone_requested)

	# 自动化截图（仅当设置了 CYBERTOWN_SHOT 时启用）：导出视口图像后退出
	if not OS.get_environment("CYBERTOWN_SHOT").is_empty():
		if not OS.get_environment("CYBERTOWN_CLEAN_SHOT").is_empty():
			ui_layer.visible = false
		_auto_screenshot()

	# 获取API客户端
	api_client = get_node_or_null("/root/APIClient")
	if api_client:
		api_client.npc_status_received.connect(_on_npc_status_received)
		if catalog_panel and api_client.has_signal("world_catalog_received"):
			api_client.world_catalog_received.connect(catalog_panel.set_catalog)
		
		# 立即获取一次NPC状态
		api_client.get_npc_status()
		api_client.get_world_catalog()
	else:
		print("[ERROR] API客户端未找到")

func _disable_legacy_collisions() -> void:
	# 原始场景的墙体节点保留作兼容参考，但不能与新地图的门廊碰撞重复。
	var legacy_walls := get_node_or_null("Walls")
	if legacy_walls == null:
		return
	legacy_walls.visible = false
	legacy_walls.process_mode = Node.PROCESS_MODE_DISABLED
	for node in legacy_walls.find_children("*", "CollisionShape2D", true, false):
		var shape := node as CollisionShape2D
		if shape:
			shape.set_deferred("disabled", true)

func _configure_npc_roaming() -> void:
	if not is_instance_valid(expanded_map):
		return
	var assignments := {
		"NPC_Zhang": "garden",
		"NPC_Li": "forum",
		"NPC_Wang": "archive",
		"NPC_Zhao": "relay"
	}
	# 这些区域是逻辑坐标中的地面走廊，不覆盖喷泉、桌面、花坛、
	# 服务器机柜等静态碰撞体。NPC 仍受 CharacterBody2D 碰撞约束，
	# 但目标采样先避开明显不可站立的装饰，减少“站在家具里”的视觉错位。
	var safe_regions := {
		"NPC_Zhang": [
			# 花园右侧连续石路；避开池塘踏石、中央温室和两侧树冠。
			Rect2(1828, 948, 76, 66)
		],
		"NPC_Li": [
			# 入口上方的中央石路，避开喷泉、花坛和底部门廊屋顶。
			Rect2(552, 372, 116, 54)
		],
		"NPC_Wang": [
			# 档案馆左桌与中央展柜之间的连续木地板，避开两张桌面。
			Rect2(1628, 388, 96, 50)
		],
		"NPC_Zhao": [
			# 回放台右下侧地板，避开中央控制台、圆桌和右侧机柜。
			Rect2(680, 960, 110, 62)
		]
	}
	for node_name in assignments:
		var npc := get_node_or_null("NPCs/" + str(node_name))
		if npc == null or not npc.has_method("set_wander_regions"):
			continue
		npc.set_wander_regions(safe_regions.get(node_name, []))

func _toggle_town_overview() -> void:
	if is_instance_valid(overview_panel) and overview_panel.has_method("toggle"):
		overview_panel.toggle()

func _close_town_overview() -> void:
	if is_instance_valid(overview_panel) and overview_panel.has_method("close"):
		overview_panel.close()

func _toggle_relations_panel() -> void:
	if is_instance_valid(relations_panel):
		relations_panel.visible = not relations_panel.visible
	if is_instance_valid(catalog_panel) and relations_panel.visible:
		catalog_panel.visible = false

func _toggle_catalog_panel() -> void:
	if is_instance_valid(catalog_panel):
		catalog_panel.visible = not catalog_panel.visible
	if is_instance_valid(relations_panel) and catalog_panel.visible:
		relations_panel.visible = false

func _on_overview_zone_requested(zone_id: String) -> void:
	if is_instance_valid(overview_panel) and overview_panel.has_method("close"):
		overview_panel.close()
	if is_instance_valid(expanded_map):
		expanded_map.call("_teleport_to_zone", zone_id)

func _process(delta: float):
	# 定时更新NPC状态
	status_update_timer += delta
	if status_update_timer >= Config.NPC_STATUS_UPDATE_INTERVAL:
		status_update_timer = 0.0
		if api_client:
			api_client.get_npc_status()

func _on_npc_status_received(dialogues: Dictionary):
	"""收到NPC状态更新"""
	print("[INFO] 更新NPC状态: ", dialogues)
	
	# 更新各个NPC的对话
	for npc_name in dialogues:
		var dialogue = dialogues[npc_name]
		update_npc_dialogue(npc_name, dialogue)

func update_npc_dialogue(npc_name: String, dialogue: String):
	"""更新指定NPC的对话"""
	var npc_node = get_npc_node(npc_name)
	if npc_node and npc_node.has_method("update_dialogue"):
		npc_node.update_dialogue(dialogue)

func get_npc_node(npc_name: String) -> Node2D:
	"""根据名字获取NPC节点"""
	match npc_name:
		"张三":
			return npc_zhang
		"李四":
			return npc_li
		"王五":
			return npc_wang
		"赵六":
			return npc_zhao
		_:
			return null


func _auto_screenshot() -> void:
	"""等 8 秒（让面板拉到数据 / 走完失败分支）后导出视口图像，然后退出。仅自动化验证用。"""
	await get_tree().create_timer(8.0).timeout
	var image: Image = get_viewport().get_texture().get_image()
	if image == null:
		print("[ERROR] 取不到视口图像")
		get_tree().quit(1)
		return
	var path: String = OS.get_environment("CYBERTOWN_SHOT")
	var err: int = image.save_png(path)
	print("[INFO] 自动截图 %s  err=%d  %dx%d"
		% [path, err, image.get_width(), image.get_height()])
	get_tree().quit(0)
