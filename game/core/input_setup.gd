extends RefCounted
## Клавиши и кнопки геймпада. Работает и при русской раскладке (physical_keycode).
## Подключение: const InputSetup := preload("res://game/core/input_setup.gd")

static func setup() -> void:
	_add("move_left", [KEY_A, KEY_LEFT], JOY_BUTTON_DPAD_LEFT, JOY_AXIS_LEFT_X, -1.0)
	_add("move_right", [KEY_D, KEY_RIGHT], JOY_BUTTON_DPAD_RIGHT, JOY_AXIS_LEFT_X, 1.0)
	_add("move_up", [KEY_W, KEY_UP], JOY_BUTTON_DPAD_UP, JOY_AXIS_LEFT_Y, -1.0)
	_add("move_down", [KEY_S, KEY_DOWN], JOY_BUTTON_DPAD_DOWN, JOY_AXIS_LEFT_Y, 1.0)
	_add("attack", [KEY_J], JOY_BUTTON_X)
	_add("dodge", [KEY_SPACE], JOY_BUTTON_B)
	_add("interact", [KEY_E], JOY_BUTTON_Y)
	_add("menu", [KEY_ESCAPE], JOY_BUTTON_START)


static func _add(action: String, keys: Array, button: int = -1, axis: int = -1, axis_value: float = 0.0) -> void:
	if InputMap.has_action(action):
		return
	InputMap.add_action(action, 0.2)
	for key in keys:
		var key_event := InputEventKey.new()
		key_event.physical_keycode = key
		InputMap.action_add_event(action, key_event)
	if button >= 0:
		var button_event := InputEventJoypadButton.new()
		button_event.button_index = button as JoyButton
		InputMap.action_add_event(action, button_event)
	if axis >= 0:
		var motion := InputEventJoypadMotion.new()
		motion.axis = axis as JoyAxis
		motion.axis_value = axis_value
		InputMap.action_add_event(action, motion)
