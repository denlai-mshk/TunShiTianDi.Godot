class_name ZhScript
extends RefCounted
## 运行时简繁转换（查表 + 内存缓存）。关闭时零开销，开启后每句仅转换一次。

const MAP_PATH := "res://assets/resources/Localization/zh_tc_map.json"
const MAX_CACHE_ENTRIES := 4096

static var _loaded := false
static var _exact: Dictionary = {}
static var _phrases: Array = []
static var _chars: Dictionary = {}
static var _cache: Dictionary = {}


static func _ensure_loaded() -> void:
	if _loaded:
		return
	_loaded = true
	if not FileAccess.file_exists(MAP_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MAP_PATH))
	if not (parsed is Dictionary):
		return
	var exact_data = parsed.get("exact")
	if exact_data is Dictionary:
		_exact = exact_data
	var phrase_data = parsed.get("phrases")
	if phrase_data is Array:
		_phrases = phrase_data
	var char_data = parsed.get("chars")
	if char_data is Dictionary:
		_chars = char_data


static func clear_cache() -> void:
	_cache.clear()


static func translate(text: String) -> String:
	if text.is_empty() or not GameplaySettings.traditional_chinese():
		return text
	return to_traditional(text)


static func to_traditional(text: String) -> String:
	if text.is_empty():
		return text
	_ensure_loaded()
	if _cache.has(text):
		return _cache[text]
	var result: String
	if _exact.has(text):
		result = _exact[text]
	else:
		result = _convert_fallback(text)
	if _cache.size() >= MAX_CACHE_ENTRIES:
		_cache.clear()
	_cache[text] = result
	return result


static func _convert_fallback(text: String) -> String:
	var res := text
	var tokens: Array = []
	for pair in _phrases:
		var sc: String = pair[0]
		if res.contains(sc):
			var marker := String.chr(0xE000 + tokens.size())
			res = res.replace(sc, marker)
			tokens.append([marker, pair[1]])
	var buf := PackedStringArray()
	buf.resize(res.length())
	for i in res.length():
		var ch := res.substr(i, 1)
		buf[i] = _chars.get(ch, ch)
	var joined := "".join(buf)
	for tok in tokens:
		joined = joined.replace(tok[0], tok[1])
	return joined
