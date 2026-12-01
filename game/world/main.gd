extends Node2D
## Доска стиля: один участок мира в нужном виде (сверху-сбоку), в палитре игры.
## Здесь проверяется, как выглядят земля, объекты с высотой, тени, свет и камера.
## Графика рисуется скриптом tools/make_style_board.py.

const Const := preload("res://game/core/constants.gd")
const PLAYER: PackedScene = preload("res://game/actors/player/player.tscn")

const GROUND: Texture2D = preload("res://assets/style_board/ground.png")
const TREES: Array[Texture2D] = [
	preload("res://assets/style_board/tree_0.png"),
	preload("res://assets/style_board/tree_1.png"),
	preload("res://assets/style_board/tree_2.png"),
]
const BUSHES: Array[Texture2D] = [
	preload("res://assets/style_board/bush_0.png"),
	preload("res://assets/style_board/bush_1.png"),
]
const ROCKS: Array[Texture2D] = [
	preload("res://assets/style_board/rock_0.png"),
	preload("res://assets/style_board/rock_1.png"),
]
const WALL: Texture2D = preload("res://assets/style_board/wall.png")
const SHADOW_TREE: Texture2D = preload("res://assets/style_board/shadow_tree.png")
const SHADOW_SMALL: Texture2D = preload("res://assets/style_board/shadow_small.png")
const SHADOW_WALL: Texture2D = preload("res://assets/style_board/shadow_wall.png")

## Размер участка мира в пикселях арта (равен размеру ground.png).
const WORLD := Vector2(800.0, 450.0)

var _shadows: Node2D
var _objects: Node2D


func _ready() -> void:
	var ground := Sprite2D.new()
	ground.texture = GROUND
	ground.centered = false
	add_child(ground)

	# Тени лежат под всеми предметами; предметы сортируются по высоте на экране (Y-sort).
	_shadows = Node2D.new()
	_shadows.name = "Shadows"
	add_child(_shadows)
	_objects = Node2D.new()
	_objects.name = "Objects"
	_objects.y_sort_enabled = true
	add_child(_objects)

	_place_props()

	var player := PLAYER.instantiate()
	player.name = "Player"
	_objects.add_child(player)
	player.position = Vector2(520.0, 380.0)
	var camera := Camera2D.new()
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = int(WORLD.x)
	camera.limit_bottom = int(WORLD.y)
	player.add_child(camera)
	player.add_child(_make_light())

	# Общий приглушённый свет сцены и тёплое пятно света вокруг героя.
	var ambient := CanvasModulate.new()
	ambient.color = Color(0.80, 0.82, 0.94)
	add_child(ambient)
	_add_overlay()


func _place_props() -> void:
	var trees := [
		[0, Vector2(70, 120)], [1, Vector2(150, 80)], [2, Vector2(40, 260)], [0, Vector2(110, 360)],
		[1, Vector2(250, 410)], [2, Vector2(650, 90)], [0, Vector2(740, 160)], [1, Vector2(720, 330)],
		[2, Vector2(600, 430)], [0, Vector2(330, 60)], [1, Vector2(450, 100)], [2, Vector2(255, 220)],
	]
	for t in trees:
		_add_prop(TREES[t[0]], t[1], SHADOW_TREE, Vector2(3, -4), 4.0)
	var bushes := [[0, Vector2(200, 160)], [1, Vector2(580, 220)], [0, Vector2(90, 205)], [1, Vector2(690, 410)]]
	for b in bushes:
		_add_prop(BUSHES[b[0]], b[1], SHADOW_SMALL, Vector2(2, -2), 6.0)
	var rocks := [[0, Vector2(300, 300)], [1, Vector2(560, 120)], [0, Vector2(380, 200)]]
	for r in rocks:
		_add_prop(ROCKS[r[0]], r[1], SHADOW_SMALL, Vector2(2, -2), 8.0)
	_add_wall(Vector2(400.0, 330.0))


func _add_prop(texture: Texture2D, base: Vector2, shadow: Texture2D, shadow_shift: Vector2, radius: float) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.centered = false
	sprite.offset = Vector2(-texture.get_width() / 2.0, -texture.get_height())
	sprite.position = base
	_objects.add_child(sprite)
	var body := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = radius
	shape.shape = circle
	shape.position = Vector2(0.0, -radius * 0.6)
	body.add_child(shape)
	sprite.add_child(body)
	_add_shadow(shadow, base + shadow_shift)


func _add_wall(base: Vector2) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = WALL
	sprite.centered = false
	sprite.offset = Vector2(-WALL.get_width() / 2.0, -WALL.get_height())
	sprite.position = base
	_objects.add_child(sprite)
	# Занимает только нижнюю полосу: героя можно обойти сзади и пройти спереди.
	var body := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(WALL.get_width(), 14.0)
	shape.shape = rect
	shape.position = Vector2(0.0, -7.0)
	body.add_child(shape)
	sprite.add_child(body)
	_add_shadow(SHADOW_WALL, base + Vector2(2, 2))


func _add_shadow(texture: Texture2D, at: Vector2) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.position = at
	_shadows.add_child(sprite)


func _make_light() -> PointLight2D:
	var gradient := Gradient.new()
	gradient.set_color(0, Color(1.0, 1.0, 1.0, 1.0))
	gradient.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.width = 256
	texture.height = 256
	var light := PointLight2D.new()
	light.texture = texture
	light.texture_scale = 1.1
	light.energy = 0.55
	light.color = Color(1.0, 0.86, 0.66)
	light.position = Vector2(0.0, -10.0)
	return light


## Виньетка (тёмные углы) и метка версии сборки поверх игры.
func _add_overlay() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 5
	add_child(layer)

	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.62, 1.0])
	gradient.colors = PackedColorArray([
		Color(0.04, 0.03, 0.09, 0.0),
		Color(0.04, 0.03, 0.09, 0.0),
		Color(0.04, 0.03, 0.09, 0.6),
	])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.width = 256
	texture.height = 144
	var vignette := TextureRect.new()
	vignette.texture = texture
	vignette.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vignette.stretch_mode = TextureRect.STRETCH_SCALE
	vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(vignette)

	var version := Label.new()
	version.text = str(ProjectSettings.get_setting("application/config/version", "локальная сборка"))
	version.position = Vector2(4.0, Const.VIEW.y - 18.0)
	layer.add_child(version)
