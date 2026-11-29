extends SceneTree

var _failures: Array[String] = []

func _init() -> void:
	var map: Node = load("res://scripts/room_district_map.gd").new()
	var player: CharacterBody2D = CharacterBody2D.new()
	player.add_to_group("player")
	root.add_child(map)
	root.add_child(player)
	await process_frame
	await process_frame
	_check_zone_layout(map)
	await _check_zone_teleports(map, player)
	_check_shortcuts(map, player)
	_check_collision_groups(map)
	await _check_room_interactions(map)
	await _check_walkable_door_and_wall(map, player)
	if _failures.is_empty():
		print("[PASS] navigation_map_check: 五个街区、入口跳转和碰撞结构均可用")
		quit(0)
	else:
		for failure in _failures:
			push_error("[FAIL] " + failure)
		quit(1)

func _check_zone_layout(map: Node) -> void:
	var ids := ["lab", "forum", "archive", "relay", "garden"]
	var centers := {}
	for zone_id in ids:
		var zone: Dictionary = map.call("_find_zone", zone_id)
		if zone.is_empty():
			_failures.append("缺少街区 " + zone_id)
			continue
		centers[zone_id] = (zone["rect"] as Rect2).get_center()
		if str(zone.get("purpose", "")).is_empty():
			_failures.append("街区没有用途描述 " + zone_id)
	if centers.size() != ids.size():
		return
	if centers["lab"] == centers["forum"] or centers["forum"] == centers["archive"]:
		_failures.append("街区中心重合，地图结构没有区分")

func _check_zone_teleports(map: Node, player: Node2D) -> void:
	var ids := ["lab", "forum", "archive", "relay", "garden"]
	for zone_id in ids:
		map.call("_teleport_to_zone", zone_id)
		await process_frame
		var zone: Dictionary = map.call("_find_zone", zone_id)
		if player.global_position.distance_to(zone["inside"]) > 0.1:
			_failures.append("跳转位置不匹配 " + zone_id)
	map.call("_teleport_to_hub")
	await process_frame
	if player.global_position.distance_to(Vector2(1125.0, 746.0)) > 0.1:
		_failures.append("返回中央中枢的位置不匹配")

func _check_collision_groups(map: Node) -> void:
	for zone_id in ["lab", "forum", "archive", "relay", "garden"]:
		var walls := map.get_node_or_null("Walls_" + zone_id)
		if walls == null or walls.get_child_count() == 0:
			_failures.append("街区没有碰撞结构 " + zone_id)

func _check_room_interactions(map: Node) -> void:
	var props := map.get_node_or_null("GovernanceProps")
	if props == null or props.get_child_count() != 9:
		_failures.append("治理物品没有作为独立可交互精灵挂载")
	map.call("_teleport_to_zone", "lab")
	await process_frame
	if not bool(map.get("_room_mode")):
		_failures.append("进入街区后没有切换到室内尺度")
	map.call("_interact_with_item", "lab_review")
	var collected: Dictionary = map.get("_collected_items")
	if not collected.get("lab_review", false):
		_failures.append("治理物品调查没有写入本地交互状态")
	var ledger: Array = map.call("get_interaction_ledger")
	if not ledger.any(func(event): return event.get("kind") == "item_inspect" and event.get("item_id") == "lab_review"):
		_failures.append("街区交互没有留下可回查的场景证据")

func _check_shortcuts(map: Node, player: CharacterBody2D) -> void:
	for pair in [[KEY_1, Vector2(400, 455)], [KEY_2, Vector2(1125, 432)], [KEY_3, Vector2(1850, 455)], [KEY_4, Vector2(400, 860)], [KEY_5, Vector2(1850, 860)]]:
		var event := InputEventKey.new()
		event.keycode = pair[0]
		event.pressed = true
		map.call("_unhandled_input", event)
		if player.global_position.distance_to(pair[1]) > 0.1:
			_failures.append("数字快捷键没有跳转到目标街区")

func _check_walkable_door_and_wall(map: Node, player: CharacterBody2D) -> void:
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = Vector2(43, 68)
	shape.shape = rectangle
	player.add_child(shape)
	player.global_position = Vector2(400, 620)
	await physics_frame
	player.velocity = Vector2(0, -160)
	for _step in range(60):
		player.move_and_slide()
		await physics_frame
	if player.global_position.y > 470.0:
		_failures.append("实验室门廊被碰撞体封死")
	player.global_position = Vector2(140, 250)
	await physics_frame
	player.velocity = Vector2(-100, 0)
	for _step in range(30):
		player.move_and_slide()
		await physics_frame
	if player.global_position.x < 120.0:
		_failures.append("实验室左侧墙体没有阻挡玩家")
