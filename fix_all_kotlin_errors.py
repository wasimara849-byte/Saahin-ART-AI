# 1. Add CameraX dependencies back to app/build.gradle
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()

camerax_deps = """    implementation 'androidx.camera:camera-core:1.3.1'
    implementation 'androidx.camera:camera-camera2:1.3.1'
    implementation 'androidx.camera:camera-lifecycle:1.3.1'
    implementation 'androidx.camera:camera-view:1.3.1'"""

if "camera-core" not in gradle:
    gradle = gradle.replace(
        "    implementation 'androidx.webkit:webkit:1.10.0'",
        "    implementation 'androidx.webkit:webkit:1.10.0'\n" + camerax_deps
    )
    with open("app/build.gradle", "w", encoding="utf-8") as f:
        f.write(gradle)
    print("CameraX dependencies restored in app/build.gradle!")

# 2. Add readFullScreenText, clickByText, and overloaded startAutomation to SaahinAccessibilityService.kt
acc_path = "app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt"
with open(acc_path, "r", encoding="utf-8") as f:
    acc = f.read()

# Replace startAutomation block with full legacy-compatible overloads
old_start_auto = """    fun startAutomation(action: String = "", query: String = "", skipSearchStep: Boolean = false) {
        val target = query.ifBlank { action }
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }"""

new_compat_block = """    fun startAutomation(
        action: String = "",
        query: String = "",
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { action }
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }

    fun startAutomation(
        action: String,
        query: String,
        commentText: String,
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        val target = query.ifBlank { commentText.ifBlank { action } }
        if (target.isNotBlank()) {
            tapNodeByText(target)
        }
    }

    fun clickByText(query: String): Boolean {
        return tapNodeByText(query)
    }

    fun readFullScreenText(): String {
        val root = rootInActiveWindow ?: return ""
        val sb = StringBuilder()
        fun traverse(node: AccessibilityNodeInfo?) {
            if (node == null) return
            node.text?.toString()?.trim()?.takeIf { it.isNotEmpty() }?.let {
                sb.append(it).append(" ")
            }
            node.contentDescription?.toString()?.trim()?.takeIf { it.isNotEmpty() }?.let {
                sb.append(it).append(" ")
            }
            for (i in 0 until node.childCount) {
                traverse(node.getChild(i))
            }
        }
        traverse(root)
        return sb.toString().trim()
    }"""

if old_start_auto in acc:
    acc = acc.replace(old_start_auto, new_compat_block)
elif "fun readFullScreenText" not in acc:
    idx = acc.rfind("}")
    acc = acc[:idx] + new_compat_block + "\n}\n"

with open(acc_path, "w", encoding="utf-8") as f:
    f.write(acc)
print("SaahinAccessibilityService compatibility methods updated!")
