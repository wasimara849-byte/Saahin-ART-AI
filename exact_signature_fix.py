acc_path = "app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt"
with open(acc_path, "r", encoding="utf-8") as f:
    code = f.read()

old_vararg = """    // Universal legacy startAutomation compatibility (accepts any positional or named call pattern)
    fun startAutomation(vararg args: Any?) {
        val target = args.filterIsInstance<String>().lastOrNull { it.isNotBlank() } ?: ""
        if (target.isNotBlank()) tapNodeByText(target)
    }"""

exact_overload = """    // Exact 5-parameter legacy compatibility matching MainActivity & SaahinBackgroundService
    fun startAutomation(
        packageName: String = "",
        query: String = "",
        shouldPlay: Boolean = true,
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { packageName }
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }"""

if old_vararg in code:
    code = code.replace(old_vararg, exact_overload)
    with open(acc_path, "w", encoding="utf-8") as f:
        f.write(code)
    print("Exact 5-parameter startAutomation signature applied!")
else:
    print("Block not found.")
