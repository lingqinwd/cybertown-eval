# NPC脚本
extends CharacterBody2D  # ⭐ 改为CharacterBody2D

const CHARACTER_RENDER_SIZE := Vector2(34.0, 52.0)
# 安全巡游矩形可以是窄走廊（例如桌面之间的木地板），
# 不能因为高度小于旧版经验阈值就退回到出生点附近的无边界漫游。
const MIN_WANDER_REGION_SIZE := Vector2(48.0, 48.0)

# NPC信息
@export var npc_name: String = "张三"
@export var npc_title: String = "Python工程师"

# NPC外观配置
@export var sprite_frames: SpriteFrames = null  # 自定义精灵帧资源

# NPC移动配置 ⭐ 
@export var move_speed: float = 50.0  # 移动速度
@export var wander_enabled: bool = true  # 是否启用巡逻
@export var wander_range: float = 200.0  # 巡逻范围
@export var wander_interval_min: float = 3.0  # 最小巡逻间隔(秒)
@export var wander_interval_max: float = 8.0  # 最大巡逻间隔(秒)

# 当前对话内容(从后端获取)
var current_dialogue: String = ""

# 节点引用
@onready var animated_sprite: AnimatedSprite2D = $AnimatedSprite2D
@onready var interaction_area: Area2D = $InteractionArea
@onready var name_label: Label = $NameLabel
@onready var dialogue_label: Label = $DialogueLabel

# 交互提示 (可选节点,如果不存在也不会报错)
var interaction_hint: Label = null

# 玩家引用
var player: Node = null

# 巡逻相关变量 ⭐ 
var wander_target: Vector2 = Vector2.ZERO  # 巡逻目标位置
var wander_timer: float = 0.0  # 巡逻计时器
var is_wandering: bool = false  # 是否正在巡逻
var is_interacting: bool = false  # 是否正在与玩家交互
var spawn_position: Vector2 = Vector2.ZERO  # 出生位置
var logical_wander_bounds: Rect2 = Rect2()
var wander_bounds: Rect2 = Rect2()
var logical_wander_regions: Array[Rect2] = []
var wander_regions: Array[Rect2] = []
var _active_logical_wander_region: Rect2 = Rect2()
var _active_wander_region: Rect2 = Rect2()
var _room_transform_center := Vector2.ZERO
var _room_transform_scale := 1.0

func _ready():
	# 添加到npcs组 ⭐ 
	add_to_group("npcs")

	# 设置NPC名字
	name_label.text = npc_name

	# 连接交互区域信号
	interaction_area.body_entered.connect(_on_body_entered)
	interaction_area.body_exited.connect(_on_body_exited)

	# 初始化对话标签
	dialogue_label.text = ""
	dialogue_label.visible = false
	_style_dialogue_bubble()

	# 尝试获取交互提示节点 (可选)
	interaction_hint = get_node_or_null("InteractionHint")
	if interaction_hint:
		interaction_hint.text = "按E交互"
		interaction_hint.visible = false
		print("[INFO] NPC交互提示已启用: ", npc_name)
	else:
		print("[WARN] NPC没有InteractionHint节点,交互提示已禁用: ", npc_name)

	# 设置自定义精灵帧 (如果有)
	if sprite_frames != null:
		animated_sprite.sprite_frames = sprite_frames
		print("[INFO] NPC使用自定义精灵: ", npc_name)
	_normalize_character_visual()

	# 播放默认动画
	if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
		animated_sprite.play("idle")

	# 记录出生位置 ⭐ 
	spawn_position = global_position

	# 初始化巡逻计时器 ⭐ 
	if wander_enabled:
		wander_timer = randf_range(wander_interval_min, wander_interval_max)
		choose_new_wander_target()

	Config.log_info("NPC初始化: " + npc_name)

func _normalize_character_visual() -> void:
	var collision_shape := get_node_or_null("CollisionShape2D") as CollisionShape2D
	if collision_shape:
		var collision_rect := collision_shape.shape as RectangleShape2D
		if collision_rect:
			collision_rect.size = CHARACTER_RENDER_SIZE
		collision_shape.position = Vector2.ZERO
	if animated_sprite.sprite_frames == null or not animated_sprite.sprite_frames.has_animation("idle"):
		return
	var texture := animated_sprite.sprite_frames.get_frame_texture("idle", 0)
	if texture == null or texture.get_size().x <= 0.0 or texture.get_size().y <= 0.0:
		return
	animated_sprite.scale = Vector2(
		CHARACTER_RENDER_SIZE.x / texture.get_size().x,
		CHARACTER_RENDER_SIZE.y / texture.get_size().y
	)

func _style_dialogue_bubble() -> void:
	var bubble := StyleBoxFlat.new()
	bubble.bg_color = Color(0.025, 0.075, 0.12, 0.96)
	bubble.border_color = Color(0.48, 0.86, 0.88, 0.86)
	bubble.set_border_width_all(1)
	bubble.corner_radius_top_left = 9
	bubble.corner_radius_top_right = 9
	bubble.corner_radius_bottom_left = 9
	bubble.corner_radius_bottom_right = 9
	bubble.content_margin_left = 10.0
	bubble.content_margin_right = 10.0
	bubble.content_margin_top = 7.0
	bubble.content_margin_bottom = 7.0
	dialogue_label.add_theme_stylebox_override("normal", bubble)
	dialogue_label.add_theme_color_override("font_color", Color("#ECFBFF"))
	dialogue_label.add_theme_color_override("font_outline_color", Color(0.01, 0.03, 0.06, 0.9))
	dialogue_label.add_theme_constant_override("outline_size", 3)
	dialogue_label.add_theme_font_size_override("font_size", 13)
	dialogue_label.position = Vector2(26, -62)
	dialogue_label.size = Vector2(190, 62)

func set_wander_bounds(bounds: Rect2) -> void:
	"""给 NPC 绑定所属街区，巡逻目标永远在这个矩形内。"""
	logical_wander_bounds = bounds
	wander_bounds = bounds
	logical_wander_regions = []
	wander_regions = []
	spawn_position = global_position
	if wander_enabled:
		choose_new_wander_target()

func set_wander_regions(regions: Array) -> void:
	"""给 NPC 绑定所属街区的可行走子区域，避开底图中的桌面、花坛和机柜。"""
	logical_wander_regions.clear()
	wander_regions.clear()
	for value in regions:
		if not value is Rect2:
			continue
		var region := value as Rect2
		if region.size.x >= MIN_WANDER_REGION_SIZE.x and region.size.y >= MIN_WANDER_REGION_SIZE.y:
			logical_wander_regions.append(region)
	if logical_wander_regions.is_empty():
		set_wander_bounds(logical_wander_bounds)
		return
	wander_regions = logical_wander_regions.duplicate()
	# 角色在自己的安全子区域内巡游。跨区域直线移动很容易穿过
	# 喷泉、圆桌或池塘等视觉中心，因此固定到离出生点最近的一块
	# 连续地面；这样既保留自主移动，也不会跨越装饰碰撞体。
	_active_logical_wander_region = _nearest_wander_region(logical_wander_regions, spawn_position)
	_active_wander_region = _active_logical_wander_region
	# 区域配置发生在 _ready 后，出生点保持场景中明确设定的位置。
	if wander_enabled:
		choose_new_wander_target()

func _nearest_wander_region(regions: Array[Rect2], point: Vector2) -> Rect2:
	if regions.is_empty():
		return Rect2()
	var nearest := regions[0]
	var nearest_distance := point.distance_squared_to(nearest.get_center())
	for region in regions:
		var distance := point.distance_squared_to(region.get_center())
		if distance < nearest_distance:
			nearest = region
			nearest_distance = distance
	return nearest

func set_room_transform(center: Vector2, room_scale: float) -> void:
	_room_transform_center = center
	_room_transform_scale = room_scale
	wander_bounds = _logical_rect_to_world(logical_wander_bounds)
	wander_regions = []
	for region in logical_wander_regions:
		wander_regions.append(_logical_rect_to_world(region))
	_active_wander_region = _logical_rect_to_world(_active_logical_wander_region)
	choose_new_wander_target()

func clear_room_transform() -> void:
	_room_transform_center = Vector2.ZERO
	_room_transform_scale = 1.0
	wander_bounds = logical_wander_bounds
	wander_regions = logical_wander_regions.duplicate()
	_active_wander_region = _active_logical_wander_region
	choose_new_wander_target()

func _logical_to_world(point: Vector2) -> Vector2:
	if is_zero_approx(_room_transform_scale - 1.0):
		return point
	return _room_transform_center + (point - _room_transform_center) * _room_transform_scale

func _logical_rect_to_world(rect: Rect2) -> Rect2:
	if rect == Rect2() or is_zero_approx(_room_transform_scale - 1.0):
		return rect
	return Rect2(
		_logical_to_world(rect.position),
		rect.size * _room_transform_scale
	)

func _on_body_entered(body: Node2D):
	"""玩家进入交互范围"""
	print("[DEBUG] NPC ", npc_name, " 检测到物体进入: ", body.name, " 是否在player组: ", body.is_in_group("player"))

	if body.is_in_group("player"):
		player = body
		print("[INFO] ✅ 玩家进入NPC范围: ", npc_name)

		if player.has_method("set_nearby_npc"):
			player.set_nearby_npc(self)
		else:
			print("[ERROR] 玩家没有set_nearby_npc方法!")

		# 显示提示
		show_interaction_hint()

func _on_body_exited(body: Node2D):
	"""玩家离开交互范围"""
	print("[DEBUG] NPC ", npc_name, " 检测到物体离开: ", body.name)

	if body.is_in_group("player"):
		print("[INFO] ❌ 玩家离开NPC范围: ", npc_name)

		if player != null and player.has_method("set_nearby_npc"):
			player.set_nearby_npc(null)
		player = null

		# 隐藏提示
		hide_interaction_hint()

func show_interaction_hint():
	"""显示交互提示"""
	if interaction_hint:
		interaction_hint.visible = true
		print("[INFO] 显示交互提示: ", npc_name)

func hide_interaction_hint():
	"""隐藏交互提示"""
	if interaction_hint:
		interaction_hint.visible = false
		print("[INFO] 隐藏交互提示: ", npc_name)

func update_dialogue(dialogue: String):
	"""更新NPC对话内容"""
	current_dialogue = dialogue
	dialogue_label.text = dialogue
	# 房间模式使用原版小镇的独立 HUD，不把后端长叙事直接铺在地板上。
	# 地图脚本通过 metadata 控制这一显示策略，异步 API 更新也不会重新覆盖场景。
	dialogue_label.visible = not bool(get_meta("cybertown_hide_dialogue", false))

	# 10秒后隐藏对话 (增加显示时间)
	await get_tree().create_timer(10.0).timeout
	if not bool(get_meta("cybertown_hide_dialogue", false)):
		dialogue_label.visible = false

func get_npc_name() -> String:
	return npc_name

func get_npc_title() -> String:
	return npc_title

# ⭐ 物理更新 - 处理移动
func _physics_process(delta: float):
	"""物理更新 - 处理移动"""
	# 如果正在与玩家交互,停止移动
	if is_interacting:
		velocity = Vector2.ZERO
		move_and_slide()
		# 播放idle动画
		if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")
		return

	# 如果未启用巡逻,不移动
	if not wander_enabled:
		return

	# 更新巡逻计时器
	wander_timer -= delta

	# 如果计时器结束,选择新目标并开始移动
	if wander_timer <= 0:
		choose_new_wander_target()
		wander_timer = randf_range(wander_interval_min, wander_interval_max)

	# 如果正在巡逻,移动到目标
	if is_wandering:
		# 检查是否到达目标
		if global_position.distance_to(wander_target) < 10:
			# 到达目标,停止移动
			is_wandering = false
			velocity = Vector2.ZERO
			move_and_slide()
			# 播放idle动画
			if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
				animated_sprite.play("idle")
		else:
			# 继续移动到目标
			var direction = (wander_target - global_position).normalized()
			velocity = direction * move_speed * _room_transform_scale
			move_and_slide()
			if get_slide_collision_count() > 0:
				is_wandering = false
			# 更新动画
			update_animation(direction)
	else:
		# 停止移动
		velocity = Vector2.ZERO
		move_and_slide()
		# 播放idle动画
		if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")

# ⭐ 选择新的巡逻目标
func choose_new_wander_target():
	"""选择新的巡逻目标"""
	var center := spawn_position
	var bounds := _active_wander_region if _active_wander_region != Rect2() else wander_bounds
	if bounds != Rect2():
		# 目标点按角色碰撞盒留出边距，保证角色完整落在已确认的地板走廊内。
		# 若走廊比角色略窄，退化为走廊中心，而不是穿出碰撞边界。
		var half_extent := CHARACTER_RENDER_SIZE * 0.5 * _room_transform_scale + Vector2(4.0, 4.0)
		var safe := Rect2(bounds.position + half_extent, bounds.size - half_extent * 2.0)
		if safe.size.x <= 0.0 or safe.size.y <= 0.0:
			wander_target = bounds.get_center()
		else:
			wander_target = Vector2(
				randf_range(safe.position.x, safe.end.x),
				randf_range(safe.position.y, safe.end.y)
			)
	else:
		# 未配置街区时仍保留旧版的出生点附近巡逻回退。
		var offset = Vector2(
			randf_range(-wander_range, wander_range),
			randf_range(-wander_range, wander_range)
		)
		wander_target = center + offset
	is_wandering = true

	Config.log_info("NPC %s 选择新目标: %s" % [npc_name, wander_target])

# ⭐ 更新动画
func update_animation(direction: Vector2):
	"""更新动画"""
	if animated_sprite.sprite_frames == null:
		return

	if direction.length() > 0:
		# 移动动画
		if abs(direction.x) > abs(direction.y):
			# 左右移动
			if direction.x > 0:
				if animated_sprite.sprite_frames.has_animation("walk_right"):
					animated_sprite.play("walk_right")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
					animated_sprite.flip_h = false
			else:
				if animated_sprite.sprite_frames.has_animation("walk_left"):
					animated_sprite.play("walk_left")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
					animated_sprite.flip_h = true
		else:
			# 上下移动
			if direction.y > 0:
				if animated_sprite.sprite_frames.has_animation("walk_down"):
					animated_sprite.play("walk_down")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
			else:
				if animated_sprite.sprite_frames.has_animation("walk_up"):
					animated_sprite.play("walk_up")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
	else:
		# 静止动画
		if animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")

# ⭐ 设置交互状态
func set_interacting(interacting: bool):
	"""设置交互状态"""
	is_interacting = interacting
	if interacting:
		Config.log_info("NPC %s 进入交互状态,停止移动" % npc_name)
	else:
		Config.log_info("NPC %s 退出交互状态,恢复移动" % npc_name)
