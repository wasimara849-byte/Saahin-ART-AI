import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Upgrade SaahinAccessibilityService.kt with Polling Retry Loop for Universal Search & Auto-Play
acc_service = r'''package com.wasim.saahinai

import android.accessibilityservice.AccessibilityService
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class SaahinAccessibilityService : AccessibilityService() {

    companion object {
        var instance: SaahinAccessibilityService? = null
        var pendingSearchQuery: String = ""
        var pendingShouldPlay: Boolean = false
        var targetPackage: String = ""
        private var stage = 0 // 0=idle, 1=find_search_icon, 2=type_query, 3=click_first_result
        private var attempts = 0
    }

    private val handler = Handler(Looper.getMainLooper())

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    fun startAutomation(pkg: String, query: String, shouldPlay: Boolean, skipSearchStep: Boolean = false) {
        targetPackage = pkg
        pendingSearchQuery = query
        pendingShouldPlay = shouldPlay
        stage = if (skipSearchStep) 3 else 1
        attempts = 0
        handler.removeCallbacksAndMessages(null)
        handler.postDelayed({ runAutomationStep() }, 1200)
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (stage > 0 && event?.packageName?.toString() == targetPackage) {
            // Event triggered while target app is active
        }
    }

    private fun runAutomationStep() {
        if (stage == 0 || attempts > 14) {
            stage = 0
            return
        }
        attempts++
        val root = rootInActiveWindow
        if (root == null) {
            handler.postDelayed({ runAutomationStep() }, 600)
            return
        }

        when (stage) {
            1 -> {
                // Find editable input directly or click Search icon/tab first
                val editBox = findEditableNode(root)
                if (editBox != null) {
                    stage = 2
                    handler.postDelayed({ runAutomationStep() }, 300)
                    return
                }
                if (clickSearchTrigger(root)) {
                    stage = 2
                    handler.postDelayed({ runAutomationStep() }, 850)
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 600)
            }
            2 -> {
                val editBox = findEditableNode(root)
                if (editBox != null) {
                    editBox.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
                    editBox.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                    val args = Bundle().apply {
                        putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, pendingSearchQuery)
                    }
                    editBox.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
                    // Trigger IME Search / Enter action
                    editBox.performAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_IME_ENTER.id)
                    stage = if (pendingShouldPlay) 3 else 0
                    attempts = 0
                    if (stage == 3) handler.postDelayed({ runAutomationStep() }, 1500)
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 600)
            }
            3 -> {
                if (clickFirstPlayableResult(root, pendingSearchQuery)) {
                    stage = 0
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 700)
            }
        }
    }

    private fun findEditableNode(root: AccessibilityNodeInfo): AccessibilityNodeInfo? {
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            if (node.isEditable && node.isVisibleToUser) return node
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return null
    }

    private fun clickSearchTrigger(root: AccessibilityNodeInfo): Boolean {
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            val desc = (node.contentDescription?.toString() ?: "").lowercase()
            val txt = (node.text?.toString() ?: "").lowercase()
            if ((desc.contains("search") || desc.contains("explore") || txt == "search") && node.isVisibleToUser) {
                var clickable: AccessibilityNodeInfo? = node
                while (clickable != null) {
                    if (clickable.isClickable) return clickable.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                    clickable = clickable.parent
                }
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return false
    }

    private fun clickFirstPlayableResult(root: AccessibilityNodeInfo, query: String): Boolean {
        val keywords = query.lowercase().split(" ").filter { it.length > 2 }
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            if (node.isEditable) continue
            val desc = (node.contentDescription?.toString() ?: "").lowercase()
            val txt = (node.text?.toString() ?: "").lowercase()
            val combined = "$desc $txt"

            val isVideoCard = desc.contains("minute") || desc.contains("second") || desc.contains("views") || desc.contains("ago") || desc.contains("play") || desc.contains("reel")
            val matchesQuery = keywords.isNotEmpty() && keywords.any { combined.contains(it) } && combined.length > 15

            if ((isVideoCard || matchesQuery) && node.isVisibleToUser) {
                var clickable: AccessibilityNodeInfo? = node
                while (clickable != null) {
                    if (clickable.isClickable) return clickable.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                    clickable = clickable.parent
                }
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return false
    }

    fun clickByText(targetText: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val nodes = root.findAccessibilityNodeInfosByText(targetText)
        for (node in nodes) {
            var current: AccessibilityNodeInfo? = node
            while (current != null) {
                if (current.isClickable) return current.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                current = current.parent
            }
        }
        return false
    }

    override fun onInterrupt() {}
    override fun onDestroy() {
        super.onDestroy()
        instance = null
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt", acc_service)

# 2. Update SaahinBackgroundService.kt with SEARCH_IN_APP & clean Activity flags
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

old_prompt_actions = """   - YouTube par koi video/song chalane ke liye: [ACTION:PLAY_YOUTUBE|search_query]
   - Koi allowed app kholne ke liye: [ACTION:OPEN_APP|package_name]"""

new_prompt_actions = """   - YouTube par koi video/song search karke play karne ke liye: [ACTION:PLAY_YOUTUBE|search_query]
   - Kisi bhi allowed app (Instagram, Chrome, Spotify, etc.) ko kholkar usme search ya video play karne ke liye: [ACTION:SEARCH_IN_APP|package_name|search_query|true] (sirf search ke liye false likho)
   - Koi allowed app kholne ke liye: [ACTION:OPEN_APP|package_name]"""

bg = bg.replace(old_prompt_actions, new_prompt_actions)

old_yt_handler = """        if (cmd == "PLAY_YOUTUBE") {
            SaahinAccessibilityService.pendingAutoPlayYouTube = true
            val encoded = URLEncoder.encode(param, "UTF-8")
            val ytIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                setPackage("com.google.android.youtube")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            try { startActivity(ytIntent) }
            catch (_: Exception) {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                })
            }
        } else if (cmd == "OPEN_APP") {"""

new_yt_handler = """        if (cmd == "PLAY_YOUTUBE") {
            val encoded = URLEncoder.encode(param, "UTF-8")
            val ytIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                setPackage("com.google.android.youtube")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            }
            try {
                startActivity(ytIntent)
                SaahinAccessibilityService.instance?.startAutomation("com.google.android.youtube", param, true, skipSearchStep = true)
            } catch (_: Exception) {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                })
            }
        } else if (cmd == "SEARCH_IN_APP" && parts.size >= 3) {
            val query = parts[2].trim()
            val shouldPlay = parts.getOrNull(3)?.trim()?.equals("true", true) ?: true
            packageManager.getLaunchIntentForPackage(param)?.let {
                it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
                startActivity(it)
                SaahinAccessibilityService.instance?.startAutomation(param, query, shouldPlay, skipSearchStep = false)
            }
        } else if (cmd == "OPEN_APP") {"""

bg = bg.replace(old_yt_handler, new_yt_handler)
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

# 3. Update MainActivity.kt & index.html for Universal App Search + Play
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

old_ma_yt = """        @JavascriptInterface
        fun playYouTube(query: String) {
            SaahinAccessibilityService.pendingAutoPlayYouTube = true
            val encoded = URLEncoder.encode(query, "UTF-8")
            val ytIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                setPackage("com.google.android.youtube")
            }
            try { startActivity(ytIntent) }
            catch (_: Exception) {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")))
            }
        }"""

new_ma_yt = """        @JavascriptInterface
        fun playYouTube(query: String) {
            val encoded = URLEncoder.encode(query, "UTF-8")
            val ytIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                setPackage("com.google.android.youtube")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            }
            try {
                startActivity(ytIntent)
                SaahinAccessibilityService.instance?.startAutomation("com.google.android.youtube", query, true, skipSearchStep = true)
            } catch (_: Exception) {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")))
            }
        }

        @JavascriptInterface
        fun searchInApp(packageName: String, query: String, shouldPlay: Boolean) {
            packageManager.getLaunchIntentForPackage(packageName)?.let {
                it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
                startActivity(it)
                SaahinAccessibilityService.instance?.startAutomation(packageName, query, shouldPlay, skipSearchStep = false)
            }
        }"""

ma = ma.replace(old_ma_yt, new_ma_yt)
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace(
    "6. Actions: [ACTION:PLAY_YOUTUBE|search_query], [ACTION:OPEN_APP|package_name], [ACTION:CALL|phone_number], [ACTION:CLICK|button_text], [ACTION:TORCH|ON] ya [ACTION:TORCH|OFF]",
    "6. Actions: [ACTION:PLAY_YOUTUBE|search_query], [ACTION:SEARCH_IN_APP|package_name|search_query|true], [ACTION:OPEN_APP|package_name], [ACTION:CALL|phone_number], [ACTION:CLICK|button_text], [ACTION:TORCH|ON] ya [ACTION:TORCH|OFF]"
)
html = html.replace(
    "if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param.trim());",
    "if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param.trim());\n  else if (cmd === 'SEARCH_IN_APP') { const p = match[1].split('|'); AndroidBridge.searchInApp(p[1].trim(), (p[2]||'').trim(), (p[3]||'true').trim()==='true'); }"
)
write_file("app/src/main/assets/index.html", html)

print("✅ Universal In-App Search & Auto-Play Engine updated!")
