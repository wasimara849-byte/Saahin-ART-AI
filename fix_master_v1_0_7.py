import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Bump version to 1.0.7 in build.gradle & workflow
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 6', 'versionCode 8').replace('versionCode 7', 'versionCode 8')
gradle = gradle.replace('versionName "1.0.5"', 'versionName "1.0.7"').replace('versionName "1.0.6"', 'versionName "1.0.7"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.0.5", "v1.0.7").replace("v1.0.6", "v1.0.7")
    write_file(wf_path, wf)

# 2. Upgrade SaahinAccessibilityService.kt (Multi-Window Root Scan + ViewID + YouTube/Instagram Like, Comment, Share, Subscribe, Repost)
acc_service = r'''package com.wasim.saahinai

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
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

    private fun getActiveAppRoot(): AccessibilityNodeInfo? {
        // Ignore our own overlay window and pick the active app window (YouTube, Instagram, Chrome, etc.)
        for (win in windows) {
            val r = win.root ?: continue
            val pkg = r.packageName?.toString() ?: ""
            if (pkg != packageName && pkg != "com.android.systemui" && r.childCount > 0) {
                return r
            }
        }
        return rootInActiveWindow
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
                    editBox.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
                    editBox.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                    val args = Bundle().apply {
                        putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, pendingSearchQuery)
                    }
                    editBox.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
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
                    if (pendingPostActions.isNotEmpty()) {
                        var delay = 3600L
                        for (act in pendingPostActions) {
                            handler.postDelayed({ performScreenCommand(act, "") }, delay)
                            delay += 1500L
                        }
                    }
                    return
                }
                if (attempts >= 6) {
                    val dm = resources.displayMetrics
                    tapAtCoordinates(dm.widthPixels * 0.5f, dm.heightPixels * 0.36f)
                    stage = 0
                    if (pendingPostActions.isNotEmpty()) {
                        var delay = 3600L
                        for (act in pendingPostActions) {
                            handler.postDelayed({ performScreenCommand(act, "") }, delay)
                            delay += 1500L
                        }
                    }
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 800)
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
        return when (action.uppercase()) {
            "SCROLL_DOWN", "SCROLL" -> swipeScreen(down = true)
            "SCROLL_UP" -> swipeScreen(down = false)
            "LIKE" -> clickSocialNode(root, listOf("like", "like this video", "pasand"), listOf("like_button", "row_feed_button_like"))
            "SUBSCRIBE" -> clickSocialNode(root, listOf("subscribe", "follow"), listOf("subscribe_button", "follow_button"))
            "SHARE" -> clickSocialNode(root, listOf("share", "send"), listOf("share_button", "row_feed_button_share"))
            "REPOST" -> {
                if (clickSocialNode(root, listOf("repost", "remix"), listOf("repost_button"))) {
                    handler.postDelayed({
                        getActiveAppRoot()?.let { r -> clickSocialNode(r, listOf("repost", "confirm"), emptyList()) }
                    }, 900)
                    true
                } else false
            }
            "COMMENT" -> {
                val opened = clickSocialNode(root, listOf("comment", "comments", "add a comment"), listOf("comment_button", "row_feed_button_comment"))
                if (opened && param.isNotEmpty()) {
                    handler.postDelayed({
                        val r2 = getActiveAppRoot() ?: return@postDelayed
                        val edit = findEditableNode(r2)
                        if (edit != null) {
                            edit.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
                            edit.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                            val args = Bundle().apply {
                                putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, param)
                            }
                            edit.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
                            handler.postDelayed({
                                getActiveAppRoot()?.let { r3 ->
                                    clickSocialNode(r3, listOf("post", "send", "comment"), listOf("send_button", "post_button"))
                                }
                            }, 800)
                        }
                    }, 1300)
                }
                opened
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
                txt == k || txt.startsWith("$k ") || desc == k || desc.startsWith("$k ") || desc.contains(" $k ")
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
        val startY = if (down) dm.heightPixels * 0.76f else dm.heightPixels * 0.28f
        val endY = if (down) dm.heightPixels * 0.24f else dm.heightPixels * 0.78f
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
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt", acc_service)

# 3. Add Noor / Bella ElevenLabs Female Voice (hpp4J3VqNfWAUOO0d1Us) in both Kotlin services
for kt_path in [
    "app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt",
    "app/src/main/java/com/wasim/saahinai/MainActivity.kt"
]:
    with open(kt_path, "r", encoding="utf-8") as f:
        kt = f.read()

    if '"noor_bella"' not in kt:
        kt = kt.replace(
            '"zoya_calm" -> "Xb7hH8MSUJpSbSDYk0k2"',
            '"zoya_calm" -> "Xb7hH8MSUJpSbSDYk0k2"\n            "noor_bella" -> "hpp4J3VqNfWAUOO0d1Us"'
        )
        kt = kt.replace(
            '"zoya_calm" -> {',
            '"noor_bella" -> {\n                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }\n                tts?.setPitch(1.24f)\n                tts?.setSpeechRate(1.04f)\n            }\n            "zoya_calm" -> {'
        )
    write_file(kt_path, kt)

# 4. Update index.html: Fix Image Generation (gemini-2.5-flash-image + Imagen 3.0) + Add Noor / Bella Voice Option
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('v1.0.5', 'v1.0.7').replace('v1.0.6', 'v1.0.7')

if 'value="noor_bella"' not in html:
    html = html.replace(
        '<option value="zoya_calm">5. Zoya Calm (Deep Smooth Female)</option>',
        '<option value="zoya_calm">5. Zoya Calm (Deep Smooth Female)</option>\n        <option value="noor_bella">6. Noor / Bella (ElevenLabs Soft Female)</option>'
    ).replace(
        '<option value="custom_eleven">6. Custom Cloned Voice ID</option>',
        '<option value="custom_eleven">7. Custom Cloned Voice ID</option>'
    )

# Replace old generateOrEditImage function cleanly
start_marker = "async function generateOrEditImage("
end_marker = "async function sendMessage("
s_idx = html.find(start_marker)
e_idx = html.find(end_marker)

if s_idx != -1 and e_idx != -1:
    new_img_block = """async function callGeminiImageModel(apiKey, modelId, promptText, uploadedBase64, mimeType) {
  const parts = [{ text: promptText }];
  if (uploadedBase64) {
    parts.push({ inlineData: { mimeType: mimeType, data: uploadedBase64 } });
  }
  const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${modelId}:generateContent?key=${apiKey}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      contents: [{ parts }],
      generationConfig: { responseModalities: ["IMAGE", "TEXT"] }
    })
  });
  const data = await res.json();
  const resParts = data?.candidates?.[0]?.content?.parts || [];
  const imgPart = resParts.find(p => p.inlineData && p.inlineData.data);
  if (imgPart) {
    return `data:${imgPart.inlineData.mimeType || 'image/png'};base64,${imgPart.inlineData.data}`;
  }
  return { error: data?.error?.message || '' };
}

async function generateOrEditImage(apiKey, promptText, uploadedBase64 = null, mimeType = 'image/jpeg') {
  // 1. Try gemini-2.5-flash-image (Native Image Generation & Photo Editing)
  const r1 = await callGeminiImageModel(apiKey, 'gemini-2.5-flash-image', promptText, uploadedBase64, mimeType);
  if (typeof r1 === 'string') return r1;

  // 2. Fallback: Imagen 3.0 for Text-to-Image
  if (!uploadedBase64) {
    const res2 = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        instances: [{ prompt: promptText }],
        parameters: { sampleCount: 1 }
      })
    });
    const data2 = await res2.json();
    const b64 = data2?.predictions?.[0]?.bytesBase64Encoded;
    if (b64) return `data:image/png;base64,${b64}`;
  }

  throw new Error(r1.error || 'Image generation failed on current API key');
}

"""
    html = html[:s_idx] + new_img_block + html[e_idx:]

write_file("app/src/main/assets/index.html", html)
print("✅ Saahin AI v1.0.7 Ready: Fixed Image Generation (gemini-2.5-flash-image), Multi-Window Like/Comment/Share/Subscribe, & Noor/Bella Female Voice!")
