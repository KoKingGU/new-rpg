extends Node
## Здоровье. Один компонент для игрока, врагов и боссов: персонаж сам ничего не считает,
## он только слушает сигналы и решает, как выглядеть.

signal changed(current: float, maximum: float)
signal died

@export var max_health := 100.0

var current := 0.0


func _ready() -> void:
	current = max_health


func damage(amount: float) -> void:
	if current <= 0.0:
		return
	current = maxf(current - amount, 0.0)
	changed.emit(current, max_health)
	if current <= 0.0:
		died.emit()


func heal(amount: float) -> void:
	if current <= 0.0:
		return
	current = minf(current + amount, max_health)
	changed.emit(current, max_health)


func is_dead() -> bool:
	return current <= 0.0
