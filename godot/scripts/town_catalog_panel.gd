"""晨雾镇目录面板：把治理对象以可读的世界元素呈现给玩家。"""
extends Control

var _panel: PanelContainer
var _summary: Label
var _districts: VBoxContainer

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_panel()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_M:
		_panel.visible = not _panel.visible

func _build_panel() -> void:
	_panel = PanelContainer.new()
	_panel.position = Vector2(24, 24)
	_panel.size = Vector2(360, 250)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_panel)

	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 16)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_right", 16)
	margin.add_theme_constant_override("margin_bottom", 12)
	_panel.add_child(margin)

	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	margin.add_child(column)

	var title := Label.new()
	title.text = "晨雾镇协作中枢"
	title.add_theme_font_size_override("font_size", 20)
	column.add_child(title)

	_summary = Label.new()
	_summary.text = "目录正在同步"
	_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_summary.add_theme_color_override("font_color", Color("#5c6b7a"))
	column.add_child(_summary)

	_districts = VBoxContainer.new()
	_districts.add_theme_constant_override("separation", 2)
	column.add_child(_districts)

	var hint := Label.new()
	hint.text = "M  显示或隐藏街区与道具目录"
	hint.add_theme_font_size_override("font_size", 11)
	hint.add_theme_color_override("font_color", Color("#7b8794"))
	column.add_child(hint)

func set_catalog(catalog: Dictionary) -> void:
	var map_data: Dictionary = catalog.get("map", {})
	var districts: Array = map_data.get("districts", [])
	_summary.text = "%s  ·  %d 个街区  ·  目录 %s" % [
		str(catalog.get("tagline", "可验证的叙事世界")),
		districts.size(),
		str(catalog.get("catalog_hash", "未知摘要")).substr(0, 8)
	]
	for child in _districts.get_children():
		child.queue_free()
	for district_value in districts:
		if not (district_value is Dictionary):
			continue
		var district: Dictionary = district_value
		var line := Label.new()
		line.text = "· %s  %s" % [str(district.get("name", "未命名")), str(district.get("purpose", ""))]
		line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		line.add_theme_font_size_override("font_size", 12)
		_districts.add_child(line)
