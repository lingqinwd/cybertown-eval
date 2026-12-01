# 对话UI脚本
extends CanvasLayer

# 节点引用
@onready var panel: Panel = $Panel
@onready var npc_name_label: Label = $Panel/NPCName
@onready var npc_title_label: Label = $Panel/NPCTitle
@onready var dialogue_text: RichTextLabel = $Panel/DialogueText
@onready var player_input: LineEdit = $Panel/PlayerInput
@onready var send_button: Button = $Panel/SendButton
@onready var close_button: Button = $Panel/CloseButton

# 当前对话的NPC
var current_npc_name: String = ""

# API客户端引用
var api_client: Node = null

func _ready():
	# 添加到对话系统组
	add_to_group("dialogue_system")

	# 初始隐藏
	visible = false

	# 连接按钮信号
	send_button.pressed.connect(_on_send_button_pressed)
	close_button.pressed.connect(_on_close_button_pressed)
	player_input.text_submitted.connect(_on_text_submitted)
	_style_dialogue_view()

	# 获取API客户端
	api_client = get_node_or_null("/root/APIClient")
	if api_client:
		api_client.chat_response_received.connect(_on_chat_response_received)
		api_client.chat_metrics_received.connect(_on_chat_metrics_received)
		api_client.chat_error.connect(_on_chat_error)

	print("[INFO] 对话UI初始化完成")

func _style_dialogue_view() -> void:
	"""统一对话层的视觉层级，让输入和叙事文本在任何街区都清晰可读。"""
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color(0.018, 0.045, 0.085, 0.97)
	panel_style.border_color = Color("#63D9E3")
	panel_style.set_border_width_all(1)
	panel_style.corner_radius_top_left = 16
	panel_style.corner_radius_top_right = 16
	panel_style.shadow_color = Color(0.0, 0.0, 0.0, 0.42)
	panel_style.shadow_size = 16
	panel.add_theme_stylebox_override("panel", panel_style)
	npc_name_label.add_theme_color_override("font_color", Color("#F0FDFF"))
	npc_name_label.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.75))
	npc_name_label.add_theme_constant_override("shadow_offset_x", 2)
	npc_name_label.add_theme_constant_override("shadow_offset_y", 2)
	npc_title_label.add_theme_color_override("font_color", Color("#8FD6E2"))
	dialogue_text.add_theme_color_override("default_color", Color("#E4F6FA"))
	dialogue_text.add_theme_font_size_override("normal_font_size", 16)
	dialogue_text.add_theme_constant_override("line_separation", 4)
	# 对话区保持无滚动条布局；历史内容仍保留在 RichTextLabel 中，
	# 避免默认滚动条主题把整块叙事区域覆盖成浅灰色。
	dialogue_text.scroll_active = false
	dialogue_text.scroll_following = true
	# RichTextLabel 默认主题会绘制浅灰底，三个主题槽统一成深色叙事底。
	var transcript_style := StyleBoxFlat.new()
	transcript_style.bg_color = Color(0.025, 0.065, 0.11, 0.92)
	transcript_style.border_color = Color(0.25, 0.55, 0.64, 0.36)
	transcript_style.set_border_width_all(1)
	transcript_style.corner_radius_top_left = 9
	transcript_style.corner_radius_top_right = 9
	transcript_style.corner_radius_bottom_left = 9
	transcript_style.corner_radius_bottom_right = 9
	dialogue_text.add_theme_stylebox_override("normal", transcript_style)
	dialogue_text.add_theme_stylebox_override("background", transcript_style)
	dialogue_text.add_theme_stylebox_override("fill", transcript_style)
	dialogue_text.add_theme_stylebox_override("focus", transcript_style)
	dialogue_text.focus_mode = Control.FOCUS_NONE
	dialogue_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	player_input.add_theme_font_size_override("font_size", 14)
	player_input.add_theme_color_override("font_color", Color("#EAFBFF"))
	player_input.add_theme_color_override("font_placeholder_color", Color("#7D9EAA"))
	player_input.add_theme_stylebox_override("normal", _field_style(Color(0.03, 0.09, 0.14, 0.96), Color("#3A7287")))
	player_input.add_theme_stylebox_override("focus", _field_style(Color(0.04, 0.12, 0.17, 0.99), Color("#63D9E3")))
	_style_dialogue_button(send_button, Color("#15465B"), Color("#63D9E3"), Color("#1D6680"))
	_style_dialogue_button(close_button, Color("#202F43"), Color("#7696A7"), Color("#31475D"))

func _field_style(background: Color, border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = background
	style.border_color = border
	style.set_border_width_all(1)
	style.corner_radius_top_left = 9
	style.corner_radius_top_right = 9
	style.corner_radius_bottom_left = 9
	style.corner_radius_bottom_right = 9
	style.content_margin_left = 12
	style.content_margin_right = 12
	return style

func _style_dialogue_button(button: Button, background: Color, border: Color, hover: Color) -> void:
	button.add_theme_font_size_override("font_size", 14)
	button.add_theme_color_override("font_color", Color("#EAFBFF"))
	button.add_theme_stylebox_override("normal", _field_style(background, border))
	button.add_theme_stylebox_override("hover", _field_style(hover, Color("#A7F1F3")))
	button.add_theme_stylebox_override("pressed", _field_style(Color("#0D2A38"), Color("#D2FFFF")))

# ⭐ 处理对话框快捷键
func _input(event: InputEvent):
	# 如果对话框不可见,不处理
	if not visible:
		return

	if event is InputEventKey and event.pressed and not event.echo:
		# ESC键 - 关闭对话框 
		if event.keycode == KEY_ESCAPE:
			hide_dialogue()
			get_viewport().set_input_as_handled()
			print("[DEBUG] ESC键关闭对话框")
			return

		# 回车键 - 发送消息 (仅当输入框有焦点时) 
		# 注意: LineEdit的text_submitted信号已经处理了回车,这里只是额外保险
		if event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER:
			# 如果输入框有焦点,让LineEdit自己处理
			if player_input.has_focus():
				return
			# 否则手动发送
			send_message()
			get_viewport().set_input_as_handled()
			print("[DEBUG] 回车键发送消息")
			return

		# 屏蔽移动键和交互键,防止触发游戏操作 ⭐ WASD键
		if event.keycode in [KEY_E, KEY_SPACE, KEY_W, KEY_A, KEY_S, KEY_D]:
			get_viewport().set_input_as_handled()
			# 只在第一次屏蔽时打印,避免刷屏
			match event.keycode:
				KEY_E:
					print("[DEBUG] 对话框中屏蔽了E键输入")
				KEY_SPACE:
					print("[DEBUG] 对话框中屏蔽了空格键输入")
				KEY_W:
					print("[DEBUG] 对话框中屏蔽了W键输入")
				KEY_A:
					print("[DEBUG] 对话框中屏蔽了A键输入")
				KEY_S:
					print("[DEBUG] 对话框中屏蔽了S键输入")
				KEY_D:
					print("[DEBUG] 对话框中屏蔽了D键输入")

func start_dialogue(npc_name: String):
	"""开始与NPC对话"""
	current_npc_name = npc_name

	# 通知NPC进入交互状态 (停止移动) 
	var npc = get_npc_by_name(npc_name)
	if npc and npc.has_method("set_interacting"):
		npc.set_interacting(true)

	# 设置NPC信息
	npc_name_label.text = npc_name
	npc_title_label.text = Config.NPC_TITLES.get(npc_name, "")

	# 清空对话内容
	dialogue_text.clear()
	dialogue_text.append_text("[color=#9BB9C7]与 " + npc_name + " 的对话开始…[/color]\n")

	# 清空输入框
	player_input.text = ""

	# 显示对话框
	show_dialogue()
	# 可见状态切换后再次应用，避免主题焦点状态覆盖叙事底色。
	_style_dialogue_view()

	# 延迟到当前 E 交互事件完成后再聚焦输入框，避免打开对话的快捷键
	# 被 LineEdit 当成玩家消息首字母写进去。
	call_deferred("_focus_input_after_open")

	print("[INFO] 开始对话: ", npc_name)

func _focus_input_after_open() -> void:
	if not visible:
		return
	player_input.text = ""
	player_input.grab_focus()
	player_input.caret_column = player_input.text.length()

func show_dialogue():
	"""显示对话框"""
	visible = true

	# 通知玩家进入交互状态 (禁用移动)
	var player = get_tree().get_first_node_in_group("player")
	if player and player.has_method("set_interacting"):
		player.set_interacting(true)

func hide_dialogue():
	"""隐藏对话框"""
	visible = false

	# 通知NPC退出交互状态 (恢复移动) 
	if current_npc_name != "":
		var npc = get_npc_by_name(current_npc_name)
		if npc and npc.has_method("set_interacting"):
			npc.set_interacting(false)

	current_npc_name = ""

	# 通知玩家退出交互状态 (启用移动)
	var player = get_tree().get_first_node_in_group("player")
	if player and player.has_method("set_interacting"):
		player.set_interacting(false)

func _on_send_button_pressed():
	"""发送按钮点击"""
	send_message()

func _on_text_submitted(_text: String):
	"""输入框回车"""
	send_message()

func send_message():
	"""发送消息"""
	var message = player_input.text.strip_edges()
	
	if message.is_empty():
		return
	
	if current_npc_name.is_empty():
		print("[ERROR] 没有选择NPC")
		return
	
	# 显示玩家消息
	dialogue_text.append_text("\n[color=cyan]玩家:[/color] " + message + "\n")
	
	# 清空输入框
	player_input.text = ""
	
	# 显示等待提示
	dialogue_text.append_text("[color=#9BB9C7]等待回复…[/color]\n")
	
	# 发送API请求
	if api_client:
		api_client.send_chat(current_npc_name, message)
	else:
		print("[ERROR] API客户端未找到")

func _on_chat_response_received(npc_name: String, message: String):
	"""收到NPC回复"""
	if npc_name != current_npc_name:
		return
	
	# 移除"等待回复..."
	var text = dialogue_text.get_parsed_text()
	if text.ends_with("等待回复…\n") or text.ends_with("等待回复...\n"):
		# 清除最后一行
		dialogue_text.clear()
		var lines = text.split("\n")
		for i in range(lines.size() - 2):
			dialogue_text.append_text(lines[i] + "\n")
	
	# 显示NPC回复
	dialogue_text.append_text("[color=yellow]" + npc_name + ":[/color] " + message + "\n")
	
	# 滚动到底部
	dialogue_text.scroll_to_line(dialogue_text.get_line_count() - 1)

func _on_chat_error(error_message: String):
	"""对话错误"""
	dialogue_text.append_text("[color=red]错误: " + error_message + "[/color]\n")

func _on_chat_metrics_received(metrics: Dictionary) -> void:
	var latency_ms := int(metrics.get("latency_ms", 0))
	if latency_ms > 0:
		dialogue_text.append_text("[color=gray]本轮响应耗时：%d ms[/color]\n" % latency_ms)

func _on_close_button_pressed():
	"""关闭按钮点击"""
	hide_dialogue()

# ⭐ 根据名字获取NPC节点
func get_npc_by_name(npc_name: String) -> Node:
	"""根据名字获取NPC节点"""
	var npcs = get_tree().get_nodes_in_group("npcs")
	for npc in npcs:
		if npc.npc_name == npc_name:
			return npc
	return null
