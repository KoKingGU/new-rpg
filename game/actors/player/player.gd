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
	draw_circle(Vector2.ZERO, 6.0, Color(0.84, 0.66, 0.29))
