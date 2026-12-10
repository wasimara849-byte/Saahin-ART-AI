path = "app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

compat_methods = r'''
    fun startAutomation(target: String = "") {
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }

    fun performScreenCommand(command: String, arg: String = "") {
        val c = command.lowercase().trim()
        val a = arg.trim()
        when {
            c.contains("scroll_up") || c == "up" -> performScroll("up")
            c.contains("scroll_down") || c == "down" -> performScroll("down")
            c.contains("forward") || c.contains("seek_forward") -> seekVideoSeconds(a.toIntOrNull() ?: 10, true)
            c.contains("back") && c.contains("seek") -> seekVideoSeconds(a.toIntOrNull() ?: 10, false)
            c.contains("zoom_in") -> performPinchZoom(true)
            c.contains("zoom_out") -> performPinchZoom(false)
            c == "back" || c == "home" || c == "recents" || c == "notifications" -> performNavAction(c)
            c.contains("quality") -> setVideoQuality(a.ifEmpty { "720p" })
            c.contains("tap") && a.contains(",") -> {
                val p = a.split(",")
                if (p.size == 2) tapAt(p[0].toFloatOrNull() ?: 500f, p[1].toFloatOrNull() ?: 500f)
            }
            a.isNotEmpty() -> tapNodeByText(a)
            else -> tapNodeByText(command)
        }
    }
'''

if "fun startAutomation" not in code:
    idx = code.rfind("}")
    code = code[:idx] + compat_methods + "\n}\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(code)
    print("Added startAutomation & performScreenCommand compatibility methods!")
else:
    print("Methods already exist.")
