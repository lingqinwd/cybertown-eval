"""晨曦镇目录面板：把治理对象以可读的世界元素呈现给玩家。"""
extends Control

var _panel: PanelContainer
var _summary: Label
var _districts: VBoxContainer
var _assets: Label
var _district_scroll: ScrollContainer

const LANDMARK_LABELS := {
	"relation_beacon": "关系信标",
	"town_clock": "城镇时钟",
	"memory_shelf": "记忆档案架",
	"correction_desk": "记忆校正桌",
	"evidence_console": "证据回放台",
	"hash_lantern": "链哈希灯",
	"quiet_bench": "静默长椅",
	"signal_pool": "信号池"
}

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_panel()

func _unhandled_input(_event: InputEvent) -> void:
	# M 键由主地图统一路由，避免面板显示状态被同一事件切换两次。
	return

func _build_panel() -> void:
	_panel = PanelContainer.new()
	_panel.position = Vector2(776, 24)
	_panel.size = Vector2(480, 600)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.add_theme_stylebox_override("panel", _panel_style())
	add_child(_panel)

	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 18)
	margin.add_theme_constant_override("margin_top", 16)
	margin.add_theme_constant_override("margin_right", 18)
	margin.add_theme_constant_override("margin_bottom", 16)
	_panel.add_child(margin)

	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	margin.add_child(column)

	var title := Label.new()
	title.text = "世界目录 · 协作中枢"
	title.add_theme_font_size_override("font_size", 20)
	title.add_theme_color_override("font_color", Color("#E8FBFF"))
	column.add_child(title)

	_summary = Label.new()
	_summary.text = "目录正在同步"
	_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_summary.add_theme_color_override("font_color", Color("#9EE5F0"))
	_summary.add_theme_font_size_override("font_size", 12)
	column.add_child(_summary)

	_assets = Label.new()
	_assets.text = "治理对象正在同步"
	_assets.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_assets.add_theme_color_override("font_color", Color("#B7D0DB"))
	_assets.add_theme_font_size_override("font_size", 12)
	column.add_child(_assets)

	_district_scroll = ScrollContainer.new()
	_district_scroll.custom_minimum_size = Vector2(0, 420)
	_district_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_district_scroll.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(_district_scroll)

	_districts = VBoxContainer.new()
	_districts.add_theme_constant_override("separation", 8)
	_districts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_district_scroll.add_child(_districts)

	var hint := Label.new()
	hint.text = "M  关闭目录  ·  H 打开四街区总览"
	hint.add_theme_font_size_override("font_size", 11)
	hint.add_theme_color_override("font_color", Color("#86B7C6"))
	column.add_child(hint)

func set_catalog(catalog: Dictionary) -> void:
	var map_data: Dictionary = catalog.get("map", {})
	var districts: Array = map_data.get("districts", [])
	var props: Array = catalog.get("props", [])
	var items: Array = catalog.get("items", [])
	_summary.text = "%s  ·  %d 个街区  ·  世界状态已同步" % [
		str(catalog.get("tagline", "可验证的叙事世界")), districts.size()
	]
	_assets.text = "治理道具 %d 件  ·  互动物品 %d 类  ·  居民 %d 位" % [
		props.size(), items.size(), (catalog.get("npc_profiles", {}) as Dictionary).size()
	]
	for child in _districts.get_children():
		child.queue_free()
	for district_value in districts:
		if not (district_value is Dictionary):
			continue
		var district: Dictionary = district_value
		var district_panel := PanelContainer.new()
		district_panel.custom_minimum_size = Vector2(0, 88)
		district_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		district_panel.add_theme_stylebox_override("panel", _district_style())
		_districts.add_child(district_panel)
		var district_margin := MarginContainer.new()
		district_margin.add_theme_constant_override("margin_left", 12)
		district_margin.add_theme_constant_override("margin_top", 9)
		district_margin.add_theme_constant_override("margin_right", 12)
		district_margin.add_theme_constant_override("margin_bottom", 9)
		district_panel.add_child(district_margin)
		var line := Label.new()
		var landmarks: Array = district.get("landmarks", [])
		var landmark_names := PackedStringArray()
		for landmark in landmarks:
			landmark_names.append(str(LANDMARK_LABELS.get(str(landmark), str(landmark))))
		line.text = "· %s\n  %s\n  地标：%s" % [
			str(district.get("name", "未命名")),
			str(district.get("purpose", "")),
			"、".join(landmark_names),
		]
		line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_theme_font_size_override("font_size", 12)
		line.add_theme_color_override("font_color", Color("#E5F8FF"))
		district_margin.add_child(line)

func _panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.025, 0.075, 0.12, 0.97)
	style.border_color = Color("#5DA8C4")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 16
	style.corner_radius_top_right = 16
	style.corner_radius_bottom_left = 16
	style.corner_radius_bottom_right = 16
	style.shadow_color = Color(0.0, 0.0, 0.0, 0.36)
	style.shadow_size = 16
	return style

func _district_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.14, 0.20, 0.82)
	style.border_color = Color(0.36, 0.67, 0.76, 0.28)
	style.set_border_width_all(1)
	style.corner_radius_top_left = 9
	style.corner_radius_top_right = 9
	style.corner_radius_bottom_left = 9
	style.corner_radius_bottom_right = 9
	return style
