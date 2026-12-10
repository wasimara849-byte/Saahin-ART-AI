import re

# 1. Inspect exact startAutomation calls in MainActivity.kt and SaahinBackgroundService.kt
files = [
    "app/src/main/java/com/wasim/saahinai/MainActivity.kt",
    "app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt"
]

for fp in files:
    with open(fp, "r", encoding="utf-8") as f:
        lines = f.readlines()
    print(f"=== {fp} ===")
    for idx, line in enumerate(lines, 1):
        if "startAutomation" in line:
            start = max(0, idx - 2)
            end = min(len(lines), idx + 4)
            print("".join(f"{i+1}: {lines[i]}" for i in range(start, end)))

# 2. Add comprehensive overloads covering all positional & named argument combinations
acc_path = "app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt"
with open(acc_path, "r", encoding="utf-8") as f:
    acc = f.read()

# Remove previous startAutomation overloads cleanly
acc = re.sub(r'\n\s*fun startAutomation\([^)]*\)\s*\{[^}]*\}', '', acc)

all_overloads = r'''
    fun startAutomation(
        action: String = "",
        query: String = "",
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { action }
        if (target.isNotBlank()) tapNodeByText(target)
    }

    fun startAutomation(
        action: String,
        query: String,
        commentText: String,
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { commentText.ifBlank { action } }
        if (target.isNotBlank()) tapNodeByText(target)
    }

    fun startAutomation(
        appPackage: String,
        action: String,
        query: String,
        commentText: String,
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { commentText.ifBlank { action } }
        if (target.isNotBlank()) tapNodeByText(target)
    }

    fun startAutomation(
        appPackage: String,
        action: String,
        query: String,
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { action }
        if (target.isNotBlank()) tapNodeByText(target)
    }
'''

idx = acc.rfind("}")
acc = acc[:idx] + all_overloads + "\n}\n"
with open(acc_path, "w", encoding="utf-8") as f:
    f.write(acc)

print("All startAutomation overloads synced!")
