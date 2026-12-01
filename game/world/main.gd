extends Node2D
## Стартовая сцена: пока комната с игроком. Версия сборки видна внизу — по ней отличают предпросмотры.

const Const := preload("res://game/core/constants.gd")
const PLAYER: PackedScene = preload("res://game/actors/player/player.tscn")


func _ready() -> void:
	var player := PLAYER.instantiate()
	player.name = "Player"
	add_child(player)
	player.position = Vector2(Const.VIEW) / 2.0
	var camera := Camera2D.new()
	player.add_child(camera)

	var version := Label.new()
	version.text = str(ProjectSettings.get_setting("application/config/version", "локальная сборка"))
	version.position = Vector2(4.0, Const.VIEW.y - 18.0)
	add_child(version)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, Vector2(Const.VIEW)), Color(0.17, 0.23, 0.16))
