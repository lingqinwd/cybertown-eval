"""晨曦镇高级中枢总览。

H 键在中枢打开这一层。它只展示玩家需要的街区、路线和当前活跃状态，
日志、证据链和后端调试信息继续保留在服务端，不直接占用游戏画面。
"""
extends Control

signal zone_requested(zone_id: String)

const ALIBABA_FONT: Font = preload("res://assets/fonts/AlibabaPuHuiTi-3-65-Medium.ttf")
const TIMES_FONT: Font = preload("res://assets/fonts/Times-New-Roman.ttf")

const PANEL_MARGIN := 76.0
const CARD_ACCENTS := {
	"forum": Color("#56D6A0"),
	"archive": Color("#B99BFF"),
	"relay": Color("#FFB969"),
	"garden": Color("#57D7D0")
}
const CARD_TITLES := {
	"forum": "关系广场",
	"archive": "记忆档案馆",
	"relay": "证据回放台",
	"garden": "静默花园"
}
const CARD_SUBTITLES := {
	"forum": "关系 · 事件 · 协作",
	"archive": "来源 · 可信度 · 记忆",
	"relay": "算力 · 回放 · 审计",
	"garden": "降级 · 保留 · 对话"
}
const CARD_BADGES := {
	"forum": "● RELATION LOOP",
	"archive": "◇ MEMORY LEDGER",
	"relay": "◆ TRACE REPLAY",
	"garden": "✦ QUIET RUNTIME"
}
const CARD_METRICS := {
	"forum": "1 位居民   ·   2 个地标",
	"archive": "1 位居民   ·   2 个地标",
	"relay": "1 位居民   ·   2 个地标",
	"garden": "1 位居民   ·   2 个地标"
}
const CARD_TEXTURES := {
	"forum": preload("res://assets/districts/forum_room_full.png"),
	"archive": preload("res://assets/districts/archive_room_full.png"),
	"relay": preload("res://assets/districts/relay_room_full.png"),
	"garden": preload("res://assets/districts/garden_room_full.png")
}

var _map: Node
var _card_row: HBoxContainer
var _status_label: Label
var _hint_label: Label
var _panel: PanelContainer

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_build_view()

func set_map(map_node: Node) -> void:
	_map = map_node
	_update_status()

func toggle() -> void:
	visible = not visible
	if visible:
		_update_status()
		queue_redraw()

func close() -> void:
	visible = false

func _process(_delta: float) -> void:
	if visible:
		_update_status()
		queue_redraw()

func _build_view() -> void:
	var veil := ColorRect.new()
	# 总览不再用厚重的深蓝遮罩压暗地图。暖灰青的半透明层保留空间层次，
	# 同时让四个街区底图和中枢道路仍然清楚可见。
	veil.color = Color(0.30, 0.39, 0.38, 0.30)
	veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(veil)

	_panel = PanelContainer.new()
	_panel.position = Vector2(PANEL_MARGIN, 44)
	_panel.size = Vector2(1128, 632)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.add_theme_stylebox_override("panel", _panel_style())
	add_child(_panel)

	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 34)
	margin.add_theme_constant_override("margin_top", 28)
	margin.add_theme_constant_override("margin_right", 34)
	margin.add_theme_constant_override("margin_bottom", 22)
	_panel.add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	margin.add_child(column)

	var eyebrow := Label.new()
	eyebrow.text = "MISTLINE TOWN  /  TOWN OVERVIEW"
	eyebrow.add_theme_font_override("font", TIMES_FONT)
	eyebrow.add_theme_font_size_override("font_size", 11)
	eyebrow.add_theme_color_override("font_color", Color("#76BFE0"))
	column.add_child(eyebrow)

	var title := Label.new()
	title.text = "晨曦镇 · 叙事中枢"
	title.add_theme_font_override("font", ALIBABA_FONT)
	title.add_theme_color_override("font_outline_color", Color("#1C274A", 0.92))
	title.add_theme_constant_override("outline_size", 2)
	title.add_theme_font_size_override("font_size", 30)
	title.add_theme_color_override("font_color", Color("#EFFBFF"))
	column.add_child(title)

	var subtitle := Label.new()
	subtitle.text = "四个街区共享同一套世界状态，居民会记住你，也会改变彼此的关系。"
	subtitle.add_theme_font_override("font", ALIBABA_FONT)
	subtitle.add_theme_font_size_override("font_size", 14)
	subtitle.add_theme_color_override("font_color", Color("#A6C9D9"))
	column.add_child(subtitle)

	_status_label = Label.new()
	_status_label.text = "当前状态同步中"
	_status_label.add_theme_font_override("font", ALIBABA_FONT)
	_status_label.add_theme_font_size_override("font_size", 12)
	_status_label.add_theme_color_override("font_color", Color("#74E0CE"))
	column.add_child(_status_label)

	_card_row = HBoxContainer.new()
	_card_row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_card_row.add_theme_constant_override("separation", 14)
	column.add_child(_card_row)

	for zone_id in ["forum", "archive", "relay", "garden"]:
		_card_row.add_child(_make_zone_card(str(zone_id)))

	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 18)
	column.add_child(footer)
	_hint_label = Label.new()
	_hint_label.text = "H 关闭总览   ·   点击卡片或按数字键进入街区   ·   WASD 返回探索"
	_hint_label.add_theme_font_override("font", ALIBABA_FONT)
	_hint_label.add_theme_font_size_override("font_size", 12)
	_hint_label.add_theme_color_override("font_color", Color("#9BB7C8"))
	footer.add_child(_hint_label)
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	footer.add_child(spacer)
	var close_button := Button.new()
	close_button.text = "关闭  H"
	close_button.add_theme_font_override("font", ALIBABA_FONT)
	close_button.custom_minimum_size = Vector2(110, 34)
	close_button.add_theme_font_size_override("font_size", 12)
	close_button.add_theme_stylebox_override("normal", _button_style(Color("#17314A"), Color("#5F9DB7")))
	close_button.add_theme_stylebox_override("hover", _button_style(Color("#244A62"), Color("#8DE5E8")))
	close_button.pressed.connect(close)
	footer.add_child(close_button)

func _make_zone_card(zone_id: String) -> Button:
	var button := Button.new()
	button.name = "ZoneCard_" + zone_id
	button.text = ""
	button.tooltip_text = "%s · %s · 点击进入" % [CARD_TITLES[zone_id], CARD_SUBTITLES[zone_id]]
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.size_flags_vertical = Control.SIZE_EXPAND_FILL
	button.custom_minimum_size = Vector2(246, 300)
	button.add_theme_stylebox_override("normal", _button_style(Color(0.06, 0.10, 0.20, 0.78), Color(CARD_ACCENTS[zone_id], 0.62)))
	button.add_theme_stylebox_override("hover", _button_style(Color(0.10, 0.18, 0.32, 0.90), CARD_ACCENTS[zone_id]))
	button.add_theme_stylebox_override("pressed", _button_style(Color(0.10, 0.23, 0.30, 1.0), CARD_ACCENTS[zone_id]))
	# 用街区底图做卡片的视觉锚点，玩家在总览中能直接识别四种空间气质。
	var preview := TextureRect.new()
	preview.texture = CARD_TEXTURES[zone_id]
	preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	preview.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	preview.offset_left = 12.0
	preview.offset_top = 12.0
	preview.offset_right = -12.0
	preview.offset_bottom = 116.0
	preview.modulate = Color(1.0, 1.0, 1.0, 0.86)
	preview.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(preview)
	var preview_tint := ColorRect.new()
	preview_tint.color = Color(CARD_ACCENTS[zone_id], 0.16)
	preview_tint.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	preview_tint.offset_left = 12.0
	preview_tint.offset_top = 12.0
	preview_tint.offset_right = -12.0
	preview_tint.offset_bottom = 116.0
	preview_tint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(preview_tint)
	var content := VBoxContainer.new()
	content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	content.offset_left = 16.0
	content.offset_top = 128.0
	content.offset_right = -14.0
	content.offset_bottom = -14.0
	content.add_theme_constant_override("separation", 5)
	content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(content)
	var badge := Label.new()
	badge.text = CARD_BADGES[zone_id]
	badge.add_theme_font_override("font", TIMES_FONT)
	badge.add_theme_font_size_override("font_size", 10)
	badge.add_theme_color_override("font_color", CARD_ACCENTS[zone_id].lightened(0.18))
	content.add_child(badge)
	var title := Label.new()
	title.text = CARD_TITLES[zone_id]
	title.add_theme_font_override("font", ALIBABA_FONT)
	title.add_theme_color_override("font_outline_color", Color("#101A32", 0.92))
	title.add_theme_constant_override("outline_size", 1)
	title.add_theme_font_size_override("font_size", 18)
	title.add_theme_color_override("font_color", Color("#EFFBFF"))
	content.add_child(title)
	var subtitle := Label.new()
	subtitle.text = CARD_SUBTITLES[zone_id]
	subtitle.add_theme_font_override("font", ALIBABA_FONT)
	subtitle.add_theme_font_size_override("font_size", 12)
	subtitle.add_theme_color_override("font_color", Color("#B9D4E0"))
	content.add_child(subtitle)
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(spacer)
	var metrics := Label.new()
	metrics.text = CARD_METRICS[zone_id]
	metrics.add_theme_font_override("font", ALIBABA_FONT)
	metrics.add_theme_font_size_override("font_size", 11)
	metrics.add_theme_color_override("font_color", Color("#A9C9D9"))
	content.add_child(metrics)
	var enter_hint := Label.new()
	enter_hint.text = "进入街区  →"
	enter_hint.add_theme_font_override("font", ALIBABA_FONT)
	enter_hint.add_theme_font_size_override("font_size", 13)
	enter_hint.add_theme_color_override("font_color", Color(CARD_ACCENTS[zone_id], 0.95))
	content.add_child(enter_hint)
	button.pressed.connect(func() -> void: zone_requested.emit(zone_id))
	return button

func _update_status() -> void:
	if _status_label == null:
		return
	if not is_instance_valid(_map):
		_status_label.text = "世界状态同步中 · 中枢可探索"
		return
	var zone_id := str(_map.get("_current_zone_id"))
	var zone_name := "中央中枢"
	if zone_id != "hub" and _map.has_method("_zone_name"):
		zone_name = str(_map.call("_zone_name", zone_id))
	_status_label.text = "当前所在：%s   ·   角色、道具和关系状态持续同步" % zone_name

func _panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.055, 0.085, 0.17, 0.84)
	style.border_color = Color("#9AAEFF")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 22
	style.corner_radius_top_right = 22
	style.corner_radius_bottom_left = 22
	style.corner_radius_bottom_right = 22
	style.shadow_color = Color(0.01, 0.02, 0.08, 0.52)
	style.shadow_size = 18
	return style

func _button_style(background: Color, border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = background
	style.border_color = border
	style.set_border_width_all(1)
	style.corner_radius_top_left = 12
	style.corner_radius_top_right = 12
	style.corner_radius_bottom_left = 12
	style.corner_radius_bottom_right = 12
	style.shadow_color = Color(0.01, 0.02, 0.08, 0.36)
	style.shadow_size = 7
	style.content_margin_left = 12
	style.content_margin_right = 12
	style.content_margin_top = 14
	style.content_margin_bottom = 12
	return style
