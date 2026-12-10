path = "app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

old_sig = """    fun startAutomation(target: String = "") {
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }"""

new_sig = """    fun startAutomation(action: String = "", query: String = "", skipSearchStep: Boolean = false) {
        val target = query.ifBlank { action }
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }"""

if old_sig in code:
    code = code.replace(old_sig, new_sig)
    with open(path, "w", encoding="utf-8") as f:
        f.write(code)
    print("Updated startAutomation(action, query, skipSearchStep) signature!")
else:
    print("Signature block not found, checking fallback...")
