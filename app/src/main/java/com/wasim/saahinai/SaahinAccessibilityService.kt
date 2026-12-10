package com.wasim.saahinai

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.graphics.Rect
import android.os.Bundle
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class SaahinAccessibilityService : AccessibilityService() {

    companion object {
        var instance: SaahinAccessibilityService? = null
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}
    override fun onInterrupt() {}

    override fun onUnbind(intent: android.content.Intent?): Boolean {
        instance = null
        return super.onUnbind(intent)
    }

    fun performNavAction(action: String): Boolean {
        return when (action.lowercase()) {
            "back" -> performGlobalAction(GLOBAL_ACTION_BACK)
            "home" -> performGlobalAction(GLOBAL_ACTION_HOME)
            "recents" -> performGlobalAction(GLOBAL_ACTION_RECENTS)
            "notifications" -> performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS)
            else -> false
        }
    }

    fun performScroll(direction: String) {
        val dm = resources.displayMetrics
        val cx = dm.widthPixels / 2f
        val startY = if (direction == "down") dm.heightPixels * 0.75f else dm.heightPixels * 0.25f
        val endY = if (direction == "down") dm.heightPixels * 0.25f else dm.heightPixels * 0.75f
        val path = Path().apply {
            moveTo(cx, startY)
            lineTo(cx, endY)
        }
        val stroke = GestureDescription.StrokeDescription(path, 0, 280)
        dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
    }

    fun tapAt(x: Float, y: Float) {
        val path = Path().apply { moveTo(x, y) }
        val stroke = GestureDescription.StrokeDescription(path, 0, 60)
        dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
    }

    fun tapNodeByText(query: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val matches = root.findAccessibilityNodeInfosByText(query)
        for (node in matches) {
            if (clickNodeOrParent(node)) return true
        }
        return false
    }

    private fun clickNodeOrParent(node: AccessibilityNodeInfo?): Boolean {
        var cur = node
        while (cur != null) {
            if (cur.isClickable) {
                return cur.performAction(AccessibilityNodeInfo.ACTION_CLICK)
            }
            cur = cur.parent
        }
        val rect = Rect()
        node?.getBoundsInScreen(rect)
        if (!rect.isEmpty) {
            tapAt(rect.centerX().toFloat(), rect.centerY().toFloat())
            return true
        }
        return false
    }

    fun seekVideoSeconds(seconds: Int, forward: Boolean) {
        val dm = resources.displayMetrics
        val tapX = if (forward) dm.widthPixels * 0.82f else dm.widthPixels * 0.18f
        val tapY = dm.heightPixels * 0.28f
        val taps = (seconds / 10).coerceAtLeast(1) + 1
        val builder = GestureDescription.Builder()
        var delay = 0L
        for (i in 0 until taps) {
            val p = Path().apply { moveTo(tapX, tapY) }
            builder.addStroke(GestureDescription.StrokeDescription(p, delay, 45))
            delay += 110L
        }
        dispatchGesture(builder.build(), null, null)
    }

    fun performPinchZoom(zoomIn: Boolean) {
        val dm = resources.displayMetrics
        val cx = dm.widthPixels / 2f
        val cy = dm.heightPixels / 2f
        val offsetStart = if (zoomIn) 60f else 280f
        val offsetEnd = if (zoomIn) 280f else 60f

        val p1 = Path().apply {
            moveTo(cx - offsetStart, cy)
            lineTo(cx - offsetEnd, cy)
        }
        val p2 = Path().apply {
            moveTo(cx + offsetStart, cy)
            lineTo(cx + offsetEnd, cy)
        }
        val g = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(p1, 0, 320))
            .addStroke(GestureDescription.StrokeDescription(p2, 0, 320))
            .build()
        dispatchGesture(g, null, null)
    }

    fun setVideoQuality(qualityLabel: String) {
        // Opens player settings / quality menu on YouTube or media players
        if (!tapNodeByText("Settings") && !tapNodeByText("More options")) {
            val dm = resources.displayMetrics
            tapAt(dm.widthPixels * 0.92f, dm.heightPixels * 0.09f)
        }
        android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
            tapNodeByText("Quality")
            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                tapNodeByText(qualityLabel)
            }, 600)
        }, 650)
    }

    fun startAutomation(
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

}
