extends RefCounted
## Единые правила стиля и размеров. Меняются здесь и в DESIGN.md, а не «по месту».
## Подключение: const Const := preload("res://game/core/constants.gd")

## Виртуальное разрешение игры (см. project.godot). Окно 1280x720 — ровно ×2.
const VIEW := Vector2i(640, 360)
## Размер клетки карты в пикселях арта.
const TILE := 16
## Рост персонажа в пикселях арта (все персонажи и враги считаются от него).
const CHARACTER_HEIGHT := 32
