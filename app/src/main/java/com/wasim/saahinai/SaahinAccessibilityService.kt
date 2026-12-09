package com.wasim.saahinai

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.graphics.Path
import android.graphics.Rect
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
        var pendingPostActions: List<String> = emptyList()
        var targetPackage: String = ""
        private var stage = 0
        private var attempts = 0
    }

    private val handler = Handler(Looper.getMainLooper())

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    fun getActiveAppRoot(): AccessibilityNodeInfo? {
        for (win in windows) {
            val r = win.root ?: continue
            val pkg = r.packageName?.toString() ?: ""
            if (pkg != packageName && pkg != "com.android.systemui" && r.childCount > 0) {
                return r
            }
        }
        return rootInActiveWindow
    }

    fun readFullScreenText(): String {
        val root = getActiveAppRoot() ?: return ""
        val sb = StringBuilder()
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        var count = 0
        while (queue.isNotEmpty() && count < 80) {
            val node = queue.removeFirst()
            if (node.isVisibleToUser) {
                val t = node.text?.toString()?.trim()
                val d = node.contentDescription?.toString()?.trim()
                if (!t.isNullOrEmpty() && t.length > 2) {
                    sb.append(t).append(" | ")
                    count++
                } else if (!d.isNullOrEmpty() && d.length > 8) {
                    sb.append(d).append(" | ")
                    count++
                }
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return sb.toString().take(2200)
    }

    private fun pasteTextIntoNode(node: AccessibilityNodeInfo, text: String): Boolean {
        val cb = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        cb.setPrimaryClip(ClipData.newPlainText("SaahinInput", text))
        node.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
        node.performAction(AccessibilityNodeInfo.ACTION_CLICK)
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
        }
        val setOk = node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
        if (!setOk) {
            return node.performAction(AccessibilityNodeInfo.ACTION_PASTE)
        }
        return true
    }

    fun startAutomation(
        pkg: String,
        query: String,
        shouldPlay: Boolean,
        skipSearchStep: Boolean = false,
        postActions: List<String> = emptyList()
    ) {
        targetPackage = pkg
        pendingSearchQuery = query
        pendingShouldPlay = shouldPlay
        pendingPostActions = postActions
        stage = if (skipSearchStep) 3 else 1
        attempts = 0
        handler.removeCallbacksAndMessages(null)
        handler.postDelayed({ runAutomationStep() }, 1800)
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}

    private fun runAutomationStep() {
        if (stage == 0 || attempts > 16) {
            stage = 0
            return
        }
        attempts++
        val root = getActiveAppRoot()
        if (root == null) {
            handler.postDelayed({ runAutomationStep() }, 600)
            return
        }

        when (stage) {
            1 -> {
                val editBox = findEditableNode(root)
                if (editBox != null) {
                    stage = 2
                    handler.postDelayed({ runAutomationStep() }, 300)
                    return
                }
                if (clickSearchTrigger(root)) {
                    stage = 2
                    handler.postDelayed({ runAutomationStep() }, 950)
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 600)
            }
            2 -> {
                val editBox = findEditableNode(root)
                if (editBox != null) {
                    pasteTextIntoNode(editBox, pendingSearchQuery)
                    editBox.performAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_IME_ENTER.id)
                    stage = if (pendingShouldPlay) 3 else 0
                    attempts = 0
                    if (stage == 3) handler.postDelayed({ runAutomationStep() }, 2000)
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 600)
            }
            3 -> {
                if (clickOrTapFirstVideo(root)) {
                    stage = 0
                    runPostActionsChain()
                    return
                }
                if (attempts >= 5) {
                    val dm = resources.displayMetrics
                    tapAtCoordinates(dm.widthPixels * 0.5f, dm.heightPixels * 0.35f)
                    stage = 0
                    runPostActionsChain()
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 800)
            }
        }
    }

    private fun runPostActionsChain() {
        if (pendingPostActions.isNotEmpty()) {
            var delay = 3600L
            for (act in pendingPostActions) {
                handler.postDelayed({ performScreenCommand(act, "") }, delay)
                delay += 1600L
            }
        }
    }

    private fun tapAtCoordinates(x: Float, y: Float): Boolean {
        val path = Path().apply { moveTo(x, y) }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, 75))
            .build()
        return dispatchGesture(gesture, null, null)
    }

    fun performScreenCommand(action: String, param: String = ""): Boolean {
        val root = getActiveAppRoot() ?: return false
        val pkg = root.packageName?.toString() ?: ""
        val dm = resources.displayMetrics

        return when (action.uppercase()) {
            "SCROLL_DOWN", "SCROLL" -> swipeScreen(down = true)
            "SCROLL_UP" -> swipeScreen(down = false)
            "BACK" -> performGlobalAction(GLOBAL_ACTION_BACK)
            "HOME" -> performGlobalAction(GLOBAL_ACTION_HOME)
            "SCREENSHOT" -> if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.P) performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT) else false
            "LIKE" -> {
                val found = clickSocialNode(root, listOf("like", "like this video", "pasand"), listOf("like_button", "row_feed_button_like", "like"))
                if (!found && pkg.contains("instagram")) {
                    tapAtCoordinates(dm.widthPixels * 0.5f, dm.heightPixels * 0.45f)
                    handler.postDelayed({ tapAtCoordinates(dm.widthPixels * 0.5f, dm.heightPixels * 0.45f) }, 90)
                    true
                } else found
            }
            "SUBSCRIBE" -> clickSocialNode(root, listOf("subscribe", "follow"), listOf("subscribe_button", "follow_button", "subscribe"))
            "SHARE" -> clickSocialNode(root, listOf("share", "send"), listOf("share_button", "row_feed_button_share", "share"))
            "REPOST" -> {
                if (clickSocialNode(root, listOf("repost", "remix"), listOf("repost_button"))) {
                    handler.postDelayed({
                        getActiveAppRoot()?.let { r -> clickSocialNode(r, listOf("repost", "confirm"), emptyList()) }
                    }, 900)
                    true
                } else false
            }
            "TYPE_TEXT" -> {
                val edit = findEditableNode(root)
                if (edit != null && param.isNotEmpty()) pasteTextIntoNode(edit, param) else false
            }
            "COMMENT" -> {
                // Step 1: Try opening Comments section (works for both Shorts & Normal YouTube videos)
                var opened = clickSocialNode(root, listOf("comments", "comment", "add a comment"), listOf("comment_button", "row_feed_button_comment", "comments_entry_point"))
                if (!opened) {
                    // Scroll slightly down on YouTube watch page to reveal Comments bar
                    swipeScreen(down = true)
                }
                if (param.isNotEmpty()) {
                    handler.postDelayed({
                        val r2 = getActiveAppRoot() ?: return@postDelayed
                        clickSocialNode(r2, listOf("comments", "add a comment", "add a public comment", "write a comment"), listOf("comments_entry_point"))
                        handler.postDelayed({
                            val r3 = getActiveAppRoot() ?: return@postDelayed
                            var edit = findEditableNode(r3)
                            if (edit == null) {
                                clickSocialNode(r3, listOf("add a comment", "add a public comment"), emptyList())
                            }
                            handler.postDelayed({
                                val r4 = getActiveAppRoot() ?: return@postDelayed
                                edit = findEditableNode(r4)
                                if (edit != null) {
                                    pasteTextIntoNode(edit!!, param)
                                    handler.postDelayed({
                                        val r5 = getActiveAppRoot() ?: return@postDelayed
                                        val sent = clickSocialNode(r5, listOf("send", "post", "comment"), listOf("send_button", "post_button", "send"))
                                        if (!sent) {
                                            val rect = Rect()
                                            edit!!.getBoundsInScreen(rect)
                                            tapAtCoordinates(dm.widthPixels - 58f, rect.exactCenterY())
                                        }
                                    }, 950)
                                }
                            }, 1000)
                        }, 1100)
                    }, 1200)
                }
                true
            }
            "PLAY_HINT" -> playVideoByHint(root, param)
            else -> clickByText(param.ifEmpty { action })
        }
    }

    private fun clickSocialNode(root: AccessibilityNodeInfo, keywords: List<String>, viewIds: List<String>): Boolean {
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            if (!node.isVisibleToUser) continue
            val desc = (node.contentDescription?.toString() ?: "").lowercase()
            val txt = (node.text?.toString() ?: "").lowercase()
            val idName = (node.viewIdResourceName ?: "").lowercase()

            val idMatch = viewIds.any { idName.endsWith(it) || idName.contains(it) }
            val textMatch = keywords.any { k ->
                txt == k || txt.startsWith("$k ") || desc == k || desc.startsWith("$k ") || desc.contains(" $k ") || desc.contains(k)
            }

            if ((idMatch || textMatch) && !desc.contains("dislike") && !desc.contains("unlike") && !txt.contains("subscribed") && !txt.contains("following")) {
                if (performSmartTap(node)) return true
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return false
    }

    private fun swipeScreen(down: Boolean): Boolean {
        val dm = resources.displayMetrics
        val x = dm.widthPixels * 0.5f
        val startY = if (down) dm.heightPixels * 0.74f else dm.heightPixels * 0.28f
        val endY = if (down) dm.heightPixels * 0.26f else dm.heightPixels * 0.78f
        val path = Path().apply {
            moveTo(x, startY)
            lineTo(x, endY)
        }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, 320))
            .build()
        return dispatchGesture(gesture, null, null)
    }

    private fun playVideoByHint(root: AccessibilityNodeInfo, hint: String): Boolean {
        val keywords = hint.lowercase().split(" ").filter { it.length > 2 }
        val screenHeight = resources.displayMetrics.heightPixels
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            if (!node.isVisibleToUser || node.isEditable) continue
            val desc = (node.contentDescription?.toString() ?: "").lowercase()
            val txt = (node.text?.toString() ?: "").lowercase()
            val combined = "$desc $txt"

            val rect = Rect()
            node.getBoundsInScreen(rect)
            if (rect.top < screenHeight * 0.14) {
                for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
                continue
            }

            if (keywords.any { combined.contains(it) }) {
                return performSmartTap(node)
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return false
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
                if (performSmartTap(node)) return true
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return false
    }

    private fun clickOrTapFirstVideo(root: AccessibilityNodeInfo): Boolean {
        val screenHeight = resources.displayMetrics.heightPixels
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            if (node.isEditable || !node.isVisibleToUser) continue
            val desc = (node.contentDescription?.toString() ?: "").lowercase()
            val txt = (node.text?.toString() ?: "").lowercase()
            val combined = "$desc $txt"

            val rect = Rect()
            node.getBoundsInScreen(rect)
            if (rect.top < screenHeight * 0.24 || rect.height() < 110) {
                for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
                continue
            }

            val isVideoMetadata = combined.contains("views") || combined.contains("ago") ||
                combined.contains("minute") || combined.contains("second") ||
                combined.contains("watch") || combined.contains("play") ||
                combined.contains("subscribers") || combined.contains("reel")

            if (isVideoMetadata && combined.length > 10) {
                return performSmartTap(node)
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return false
    }

    private fun performSmartTap(node: AccessibilityNodeInfo): Boolean {
        var clickable: AccessibilityNodeInfo? = node
        while (clickable != null) {
            if (clickable.isClickable && clickable.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                return true
            }
            clickable = clickable.parent
        }
        val rect = Rect()
        node.getBoundsInScreen(rect)
        if (rect.width() > 10 && rect.height() > 10) {
            return tapAtCoordinates(rect.exactCenterX(), rect.exactCenterY())
        }
        return false
    }

    fun clickByText(targetText: String): Boolean {
        val root = getActiveAppRoot() ?: return false
        val nodes = root.findAccessibilityNodeInfosByText(targetText)
        for (node in nodes) {
            if (performSmartTap(node)) return true
        }
        return false
    }

    override fun onInterrupt() {}
    override fun onDestroy() {
        super.onDestroy()
        instance = null
    }
}
