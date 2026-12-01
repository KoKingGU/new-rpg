extends SceneTree
## Автопроверка для сборки на GitHub: сцена запускается, игрок ходит, здоровье считается.
## Запуск: godot --headless --path . --fixed-fps 60 --script res://tests/smoke.gd

var _failed := false


func _initialize() -> void:
	_run()


func _run() -> void:
	var main: Node = (load("res://game/world/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	await process_frame
	var player: Node2D = main.get_node("Objects/Player")

	_check(main.get_node("Objects").get_child_count() > 10, "на доске стиля нет предметов")
	_check(main.get_node("Objects").y_sort_enabled, "не включена сортировка по высоте")
	var start := player.global_position
	Input.action_press("move_right")
	for i in 30:
		await physics_frame
	Input.action_release("move_right")
	_check(player.global_position.x > start.x + 5.0, "игрок не пошёл вправо")

	var health: Node = player.get_node("Health")
	health.damage(30.0)
	_check(is_equal_approx(health.current, 70.0), "урон посчитан неверно")
	health.heal(500.0)
	_check(is_equal_approx(health.current, health.max_health), "лечение выше максимума")
	health.damage(1000.0)
	_check(health.is_dead(), "здоровье не дошло до нуля")

	print("SMOKE OK" if not _failed else "SMOKE FAILED")
	quit(1 if _failed else 0)


func _check(ok: bool, message: String) -> void:
	if not ok:
		_failed = true
		push_error("ПРОВЕРКА НЕ ПРОЙДЕНА: " + message)
