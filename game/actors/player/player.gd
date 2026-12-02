extends CharacterBody2D
## Игрок. Пока умеет только ходить — остальное добавляется по ROADMAP.md.
## Когда появится бой, он живёт в отдельных компонентах (game/components), а не в этом файле.

const InputSetup := preload("res://game/core/input_setup.gd")

const SPEED := 90.0

@onready var health: Node = $Health


func _ready() -> void:
	InputSetup.setup()


func _physics_process(_delta: float) -> void:
	var direction := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	velocity = direction * SPEED
	move_and_slide()


func _draw() -> void:
	# Временная картинка: заменить спрайтом, когда будет выбран стиль (DESIGN.md).
	# Тень под ногами и тело над землёй дают ощущение высоты в виде сверху-сбоку.
	var shadow := PackedVector2Array()
	for i in 16:
		var angle := TAU * i / 16.0
		shadow.append(Vector2(cos(angle) * 7.0, sin(angle) * 3.0))
	draw_colored_polygon(shadow, Color(0.04, 0.03, 0.09, 0.4))
	draw_circle(Vector2(0.0, -14.0), 9.0, Color(0.84, 0.66, 0.29))
