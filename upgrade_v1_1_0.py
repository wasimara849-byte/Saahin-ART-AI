import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update build.gradle & workflow to v1.1.0
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 10', 'versionCode 11').replace('versionName "1.0.9"', 'versionName "1.1.0"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.0.9", "v1.1.0")
    write_file(wf_path, wf)

# 2. Device Admin XML for 3-Failed-Unlock Anti-Theft Alert
device_admin_xml = """<?xml version="1.0" encoding="utf-8"?>
<device-admin xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-policies>
        <watch-login />
    </uses-policies>
</device-admin>
"""
write_file("app/src/main/res/xml/device_admin_policies.xml", device_admin_xml)

# 3. Anti-Theft Receiver (Triggers ONLY after 3 failed password/PIN attempts)
anti_theft_kt = r'''package com.wasim.saahinai

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.media.RingtoneManager
import android.os.UserHandle
import android.widget.Toast

class SaahinDeviceAdminReceiver : DeviceAdminReceiver() {

    override fun onPasswordFailed(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordFailed(context, intent, user)
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val failedCount = dpm.currentFailedPasswordAttempts

        // Trigger alert ONLY when failed attempts reach 3 or more
        if (failedCount >= 3) {
            try {
                val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                val maxVol = am.getStreamMaxVolume(AudioManager.STREAM_ALARM)
                am.setStreamVolume(AudioManager.STREAM_ALARM, maxVol, 0)
                val alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
                val ringtone = RingtoneManager.getRingtone(context, alarmUri)
                ringtone?.play()
            } catch (_: Exception) {}
            Toast.makeText(context, "ALERT: 3 Galat Password Attempts! Saahin Anti-Theft Active!", Toast.LENGTH_LONG).show()
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinDeviceAdminReceiver.kt", anti_theft_kt)

# 4. Smart Notification Listener Service (Reads incoming WhatsApp/Instagram/SMS notifications)
notif_listener_kt = r'''package com.wasim.saahinai

import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

class SaahinNotificationListener : NotificationListenerService() {

    companion object {
        var lastNotificationSummary: String = "Abhi koi naya notification nahi hai."
        var lastSenderApp: String = ""
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        val pkg = sbn?.packageName ?: return
        if (pkg == packageName || pkg == "android" || pkg == "com.android.systemui") return
        val extras = sbn.notification?.extras ?: return
        val title = extras.getString("android.title") ?: ""
        val text = extras.getCharSequence("android.text")?.toString() ?: ""
        if (title.isNotEmpty() && text.isNotEmpty()) {
            lastSenderApp = pkg
            lastNotificationSummary = "App ($pkg) se $title ka message aaya hai: $text"
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinNotificationListener.kt", notif_listener_kt)

# 5. Update AndroidManifest.xml to register DeviceAdminReceiver & NotificationListenerService
with open("app/src/main/AndroidManifest.xml", "r", encoding="utf-8") as f:
    manifest = f.read()

if "SaahinDeviceAdminReceiver" not in manifest:
    extra_components = """
        <receiver
            android:name=".SaahinDeviceAdminReceiver"
            android:permission="android.permission.BIND_DEVICE_ADMIN"
            android:exported="true">
            <meta-data
                android:name="android.app.device_admin"
                android:resource="@xml/device_admin_policies" />
            <intent-filter>
                <action android:name="android.app.action.DEVICE_ADMIN_ENABLED" />
                <action android:name="android.app.action.ACTION_PASSWORD_FAILED" />
            </intent-filter>
        </receiver>

        <service
            android:name=".SaahinNotificationListener"
            android:label="Saahin Smart Notification Reader"
            android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE"
            android:exported="true">
            <intent-filter>
                <action android:name="android.service.notification.NotificationListenerService" />
            </intent-filter>
        </service>
    </application>"""
    manifest = manifest.replace("</application>", extra_components)
    write_file("app/src/main/AndroidManifest.xml", manifest)

# 6. Upgrade SaahinAccessibilityService.kt (Fixed 2-Step YouTube/Instagram Commenting + Video Summarizer Reader)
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
        while (queue.isNotEmpty() && count < 75) {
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
        return sb.toString().take(2000)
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
                delay += 1500L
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
                if (edit != null && param.isNotEmpty()) {
                    edit.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
                    val args = Bundle().apply {
                        putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, param)
                    }
                    edit.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
                    true
                } else false
            }
            "COMMENT" -> {
                // Step 1: Open comment panel / section
                val opened = clickSocialNode(root, listOf("comment", "comments", "add a comment"), listOf("comment_button", "row_feed_button_comment", "comment"))
                if (param.isNotEmpty()) {
                    // Step 2: Tap "Add a comment..." placeholder inside YouTube/Instagram comment sheet
                    handler.postDelayed({
                        val r2 = getActiveAppRoot() ?: return@postDelayed
                        var edit = findEditableNode(r2)
                        if (edit == null) {
                            clickSocialNode(r2, listOf("add a comment", "add a public comment", "write a comment"), emptyList())
                        }
                        // Step 3: Set text into active EditText & click Send button
                        handler.postDelayed({
                            val r3 = getActiveAppRoot() ?: return@postDelayed
                            edit = findEditableNode(r3)
                            if (edit != null) {
                                edit!!.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
                                edit!!.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                                val args = Bundle().apply {
                                    putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, param)
                                }
                                edit!!.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
                                handler.postDelayed({
                                    val r4 = getActiveAppRoot() ?: return@postDelayed
                                    val sent = clickSocialNode(r4, listOf("send", "post", "comment"), listOf("send_button", "post_button", "send"))
                                    if (!sent) {
                                        // Tap right side of input box where YouTube/IG send arrow sits
                                        val rect = Rect()
                                        edit!!.getBoundsInScreen(rect)
                                        tapAtCoordinates(dm.widthPixels - 65f, rect.exactCenterY())
                                    }
                                }, 850)
                            }
                        }, 900)
                    }, 1200)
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

# 7. Upgrade SaahinBackgroundService.kt (Media-Audio Isolation + Silent Mic + Offline Commands + Memory Vault + Routines)
bg_service = r'''package com.wasim.saahinai

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.bluetooth.BluetoothAdapter
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.media.MediaPlayer
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.provider.AlarmClock
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import androidx.core.app.NotificationCompat
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.random.Random

class SaahinBackgroundService : Service(), TextToSpeech.OnInitListener {

    companion object {
        var isPausedByForeground = false
    }

    private var windowManager: WindowManager? = null
    private var overlayContainer: FrameLayout? = null
    private var overlayParams: WindowManager.LayoutParams? = null
    private var rippleRing: View? = null
    private var coreBall: View? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var mediaPlayer: MediaPlayer? = null
    private val handler = Handler(Looper.getMainLooper())
    private var isActiveConversation = false
    private var isSpeakingNow = false
    private var isScreenInteractive = true

    private val screenReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                Intent.ACTION_SCREEN_OFF -> {
                    isScreenInteractive = false
                    speechRecognizer?.destroy()
                    speechRecognizer = null
                }
                Intent.ACTION_SCREEN_ON, Intent.ACTION_USER_PRESENT -> {
                    isScreenInteractive = true
                    scheduleListen(400)
                }
            }
        }
    }

    private val rippleRunnable = object : Runnable {
        override fun run() {
            if (isSpeakingNow && rippleRing != null && coreBall != null) {
                val scale = 1.18f + Random.nextFloat() * 0.65f
                rippleRing?.animate()?.scaleX(scale)?.scaleY(scale)?.alpha(0.32f)?.setDuration(110)?.start()
                coreBall?.animate()?.scaleX(1.0f + (scale - 1.18f) * 0.25f)?.scaleY(1.0f + (scale - 1.18f) * 0.25f)?.setDuration(110)?.start()
                handler.postDelayed(this, 115)
            } else {
                rippleRing?.animate()?.scaleX(1f)?.scaleY(1f)?.alpha(0.65f)?.setDuration(200)?.start()
                coreBall?.animate()?.scaleX(1f)?.scaleY(1f)?.setDuration(200)?.start()
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        isScreenInteractive = pm.isInteractive
        registerReceiver(screenReceiver, IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_USER_PRESENT)
        })
        startForegroundNotification()
        tts = TextToSpeech(this, this, "com.google.android.tts")
        setupFloatingCyanBall()
        scheduleListen(200)
    }

    private fun startForegroundNotification() {
        val channelId = "saahin_wake_channel"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(channelId, "Saahin & Mehnaz Hands-Free Wake", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java)?.createNotificationChannel(channel)
        }
        val notification: Notification = NotificationCompat.Builder(this, channelId)
            .setContentTitle("Saahin AI Active")
            .setContentText("Say 'Hey Saahin', 'OK Saahin', 'Hello Saahin' or 'Wake up Mehnaz'")
            .setSmallIcon(R.drawable.ic_saahin_logo)
            .setOngoing(true)
            .build()
        startForeground(1001, notification)
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            applyVerifiedFemaleVoice()
            tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(utteranceId: String?) {
                    isSpeakingNow = true
                    handler.post(rippleRunnable)
                }
                override fun onDone(utteranceId: String?) {
                    isSpeakingNow = false
                    handler.post {
                        isActiveConversation = true
                        scheduleListen(250)
                    }
                }
                override fun onError(utteranceId: String?) {
                    isSpeakingNow = false
                    scheduleListen(400)
                }
            })
        }
    }

    private fun getSelectedLocale(): Locale {
        val lang = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).getString("app_lang", "hi-IN") ?: "hi-IN"
        return when (lang) {
            "en-IN" -> Locale("en", "IN")
            "ta-IN" -> Locale("ta", "IN")
            "ur-PK" -> Locale("ur", "PK")
            else -> Locale("hi", "IN")
        }
    }

    private fun applyVerifiedFemaleVoice() {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "aria_expressive") ?: "aria_expressive"
        val loc = getSelectedLocale()
        tts?.setLanguage(loc)

        val hiaVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hia", true) }
        val hicVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hic", true) }
        val langFemale = tts?.voices?.firstOrNull { it.locale.language == loc.language && it.name.contains("female", true) }

        when (preset) {
            "mehnaz_soft" -> {
                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.30f)
                tts?.setSpeechRate(0.95f)
            }
            "saahin_natural" -> {
                (hiaVoice ?: langFemale ?: hicVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.20f)
                tts?.setSpeechRate(1.0f)
            }
            "kavya_sweet" -> {
                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.42f)
                tts?.setSpeechRate(1.03f)
            }
            "noor_bella" -> {
                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.24f)
                tts?.setSpeechRate(1.04f)
            }
            "zoya_calm" -> {
                (hiaVoice ?: langFemale ?: hicVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.08f)
                tts?.setSpeechRate(0.88f)
            }
            else -> {
                (hiaVoice ?: langFemale ?: hicVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.22f)
                tts?.setSpeechRate(1.08f)
            }
        }
    }

    private fun getActiveElevenVoiceId(): String {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "aria_expressive") ?: "aria_expressive"
        val customId = prefs.getString("eleven_voice_id", "PStJ2DzQnh8zxG5PDf1s")?.trim() ?: "PStJ2DzQnh8zxG5PDf1s"
        return when (preset) {
            "aria_expressive" -> "EXAVITQu4vr4xnSDxMaL"
            "saahin_natural" -> "PStJ2DzQnh8zxG5PDf1s"
            "mehnaz_soft" -> "9BWtsMINqrJLrRacOk9x"
            "kavya_sweet" -> "21m00Tcm4TlvDq8ikWAM"
            "zoya_calm" -> "Xb7hH8MSUJpSbSDYk0k2"
            "noor_bella" -> "hpp4J3VqNfWAUOO0d1Us"
            else -> if (customId.isNotEmpty()) customId else "EXAVITQu4vr4xnSDxMaL"
        }
    }

    private fun setSamsungBeepSilent(silent: Boolean) {
        try {
            val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            val flag = if (silent) AudioManager.ADJUST_MUTE else AudioManager.ADJUST_UNMUTE
            am.adjustStreamVolume(AudioManager.STREAM_NOTIFICATION, flag, 0)
            am.adjustStreamVolume(AudioManager.STREAM_SYSTEM, flag, 0)
            am.adjustStreamVolume(AudioManager.STREAM_RING, flag, 0)
        } catch (_: Exception) {}
    }

    private fun setupFloatingCyanBall() {
        if (!Settings.canDrawOverlays(this)) return
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager

        val sizePx = (78 * resources.displayMetrics.density).toInt()
        val corePx = (48 * resources.displayMetrics.density).toInt()

        val layoutFlag = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        else WindowManager.LayoutParams.TYPE_PHONE

        overlayParams = WindowManager.LayoutParams(
            sizePx, sizePx, layoutFlag,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = resources.displayMetrics.widthPixels - sizePx - 20
            y = resources.displayMetrics.heightPixels / 2
        }

        overlayContainer = FrameLayout(this).apply {
            visibility = View.GONE
            var initX = 0
            var initY = 0
            var touchX = 0f
            var touchY = 0f
            var moved = false

            setOnTouchListener { _, event ->
                val p = overlayParams ?: return@setOnTouchListener false
                when (event.action) {
                    MotionEvent.ACTION_DOWN -> {
                        initX = p.x
                        initY = p.y
                        touchX = event.rawX
                        touchY = event.rawY
                        moved = false
                        true
                    }
                    MotionEvent.ACTION_MOVE -> {
                        val dx = (event.rawX - touchX).toInt()
                        val dy = (event.rawY - touchY).toInt()
                        if (abs(dx) > 10 || abs(dy) > 10) moved = true
                        p.x = initX + dx
                        p.y = initY + dy
                        windowManager?.updateViewLayout(this, p)
                        true
                    }
                    MotionEvent.ACTION_UP -> {
                        if (!moved) {
                            tts?.stop()
                            mediaPlayer?.stop()
                            isSpeakingNow = false
                            isActiveConversation = false
                            visibility = View.GONE
                        }
                        true
                    }
                    else -> false
                }
            }
        }

        rippleRing = View(this).apply {
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(Color.parseColor("#5500E5FF"))
                setStroke(4, Color.parseColor("#00E5FF"))
            }
        }

        coreBall = View(this).apply {
            background = GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                intArrayOf(Color.parseColor("#80F5FF"), Color.parseColor("#00B8D4"))
            ).apply { shape = GradientDrawable.OVAL }
            elevation = 16f
        }

        overlayContainer?.addView(rippleRing, FrameLayout.LayoutParams(corePx, corePx, Gravity.CENTER))
        overlayContainer?.addView(coreBall, FrameLayout.LayoutParams(corePx, corePx, Gravity.CENTER))

        windowManager?.addView(overlayContainer, overlayParams)
    }

    private fun showBall() {
        handler.post {
            if (overlayContainer == null && Settings.canDrawOverlays(this)) setupFloatingCyanBall()
            overlayContainer?.visibility = View.VISIBLE
        }
    }

    private fun hideBall() {
        handler.post {
            isActiveConversation = false
            overlayContainer?.visibility = View.GONE
        }
    }

    private fun initAndStartListening() {
        handler.post {
            if (!isScreenInteractive || isPausedByForeground || isSpeakingNow) {
                scheduleListen(900)
                return@post
            }
            try {
                setSamsungBeepSilent(true)
                speechRecognizer?.destroy()
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
                speechRecognizer?.setRecognitionListener(object : RecognitionListener {
                    override fun onReadyForSpeech(params: Bundle?) {
                        handler.postDelayed({ setSamsungBeepSilent(false) }, 300)
                    }
                    override fun onBeginningOfSpeech() {}
                    override fun onRmsChanged(rmsdB: Float) {
                        if (isActiveConversation && rmsdB > 2f) {
                            val s = 1.0f + (rmsdB / 14f).coerceAtMost(0.55f)
                            rippleRing?.scaleX = s
                            rippleRing?.scaleY = s
                        }
                    }
                    override fun onBufferReceived(buffer: ByteArray?) {}
                    override fun onEndOfSpeech() {}
                    override fun onError(error: Int) {
                        setSamsungBeepSilent(false)
                        val waitMs = if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 1200L else 550L
                        scheduleListen(waitMs)
                    }
                    override fun onResults(results: Bundle?) {
                        setSamsungBeepSilent(false)
                        val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                        val joined = matches.joinToString(" ").lowercase(Locale.getDefault())
                        val best = matches.firstOrNull() ?: ""
                        if (best.isNotEmpty()) processVoice(best, joined)
                        else scheduleListen(400)
                    }
                    override fun onPartialResults(partialResults: Bundle?) {
                        val partial = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.lowercase(Locale.getDefault()) ?: ""
                        val triggers = listOf("hey saahin", "ok saahin", "hello saahin", "saahin", "mehnaz", "साहिन", "मेहनाज")
                        if (triggers.any { partial.contains(it) }) showBall()
                    }
                    override fun onEvent(eventType: Int, params: Bundle?) {}
                })

                val lang = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).getString("app_lang", "hi-IN") ?: "hi-IN"
                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang)
                    putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                    putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 4)
                    putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 1500L)
                }
                speechRecognizer?.startListening(intent)
            } catch (_: Exception) {
                setSamsungBeepSilent(false)
                scheduleListen(1000)
            }
        }
    }

    private fun scheduleListen(delayMs: Long) {
        handler.removeCallbacksAndMessages("listen_token")
        handler.postAtTime({ initAndStartListening() }, "listen_token", android.os.SystemClock.uptimeMillis() + delayMs)
    }

    private fun processVoice(spoken: String, allAlternativesLower: String) {
        val lower = spoken.lowercase(Locale.getDefault())
        val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
        val isVideoOrMusicPlaying = am.isMusicActive

        if (lower.contains("bye saahin") || lower.contains("bye mehnaz") || lower.contains("band karo") || lower.contains("chup raho")) {
            hideBall()
            speak("Thik hai, jab zaroorat ho mujhe bula lena.")
            return
        }

        val wakeWords = listOf(
            "hey saahin", "ok saahin", "okay saahin", "hello saahin", "saahin",
            "hey sahin", "ok sahin", "hello sahin", "sahin", "shahin", "saain",
            "wake up mehnaz", "wakeup mehnaz", "wake up mahnaz", "mehnaz", "mahnaz",
            "हे साहिन", "ओके साहिन", "हेलो साहिन", "साहिन", "सहीन", "शाहीन",
            "वेक अप मेहनाज", "वेक अप मेहनाज़", "मेहनाज", "मेहनाज़"
        )
        val hasWake = wakeWords.any { allAlternativesLower.contains(it) }

        // Video Audio Isolation: If a video/song is playing on phone, ONLY respond if user explicitly says Wake Word
        if (isVideoOrMusicPlaying && !hasWake) {
            scheduleListen(500)
            return
        }

        if (!isActiveConversation && !hasWake) {
            scheduleListen(350)
            return
        }

        showBall()
        isActiveConversation = true
        val wakeRegex = Regex("(?i)(hey\\s*|ok\\s*|okay\\s*|hello\\s*|hai\\s*|he\\s*|wake\\s*up\\s*|वेक\\s*अप\\s*|हे\\s*|ओके\\s*|हेलो\\s*)?(saahin|sahin|shahin|saain|sain|shaheen|mehnaz|mahnaz|साहिन|सहीन|शाहीन|मेहनाज|मेहनाज़)")
        val cleaned = spoken.replace(wakeRegex, "").trim()
        if (cleaned.isEmpty()) {
            val isMehnaz = allAlternativesLower.contains("mehnaz") || allAlternativesLower.contains("mahnaz") || allAlternativesLower.contains("मेहनाज") || allAlternativesLower.contains("मेहनाज़")
            speak(if (isMehnaz) "Ji boliye, Mehnaz sun rahi hai." else "Ji boliye, main sun rahi hoon.")
            return
        }

        // Offline Emergency Mode Commands (Works even without Internet!)
        if (handleOfflineEmergencyCommand(cleaned)) return

        askGeminiInBackground(cleaned)
    }

    private fun handleOfflineEmergencyCommand(cmdText: String): Boolean {
        val c = cmdText.lowercase(Locale.getDefault())
        if (c.contains("flashlight on") || c.contains("torch on") || c.contains("light jalao")) {
            executeSingleAction("TORCH", "ON", emptyList())
            speak("Flashlight on kar di hai.")
            return true
        }
        if (c.contains("flashlight off") || c.contains("torch off") || c.contains("light band")) {
            executeSingleAction("TORCH", "OFF", emptyList())
            speak("Flashlight off kar di hai.")
            return true
        }
        if (c.contains("notification") && (c.contains("padho") || c.contains("read") || c.contains("kiska"))) {
            speak(SaahinNotificationListener.lastNotificationSummary)
            return true
        }
        if (c.contains("study mode")) {
            startActivity(Intent(Settings.ACTION_ZEN_MODE_PRIORITY_SETTINGS).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) })
            speak("Study mode ke liye Do Not Disturb settings khol di hain.")
            return true
        }
        return false
    }

    private fun callGeminiEndpoint(apiKey: String, sysPrompt: String, prompt: String, useSearch: Boolean): JSONObject {
        val payload = JSONObject().apply {
            put("system_instruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text", sysPrompt))))
            put("contents", JSONArray().put(JSONObject().put("role", "user").put("parts", JSONArray().put(JSONObject().put("text", prompt)))))
            if (useSearch) {
                put("tools", JSONArray().put(JSONObject().put("google_search", JSONObject())))
            }
        }
        val url = URL("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=$apiKey")
        val conn = (url.openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            setRequestProperty("Content-Type", "application/json")
            connectTimeout = 15000
            readTimeout = 20000
            doOutput = true
        }
        OutputStreamWriter(conn.outputStream).use { it.write(payload.toString()) }
        val stream = if (conn.responseCode in 200..299) conn.inputStream else conn.errorStream
        val responseStr = stream?.bufferedReader()?.readText() ?: "{}"
        return JSONObject(responseStr)
    }

    private fun askGeminiInBackground(prompt: String) {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val apiKey = prefs.getString("api_key", "")?.trim() ?: ""
        val userInfo = prefs.getString("user_info", "Not provided") ?: "Not provided"
        val memoryVault = prefs.getString("memory_vault", "Empty") ?: "Empty"
        val allowedApps = prefs.getString("allowed_apps", "{}") ?: "{}"
        val appLang = prefs.getString("app_lang", "hi-IN") ?: "hi-IN"

        if (apiKey.isEmpty()) {
            speak("Pehle Saahin app kholkar Settings mein apni Gemini API key save karein.")
            return
        }

        val screenContext = if (listOf("screen", "padho", "read", "summarize", "summary", "saar", "kya likha", "samjhao", "video", "reply").any { prompt.lowercase().contains(it) }) {
            SaahinAccessibilityService.instance?.readFullScreenText() ?: ""
        } else ""

        thread {
            try {
                val sysPrompt = """Tumhara naam Saahin (aur Mehnaz bhi) hai, ek advanced female AI assistant. Preferred response language code: $appLang.
CREATOR IDENTITY (MANDATORY):
- Agar koi bhi poochhe ki tumhe kisne banaya hai ("tumhe kisne banaya", "who created you", "who made you", "developer kaun hai"), to hamesha garv se jawab do: "Mujhe Aasim ne banaya hai, aur is app ka design AI ki madad se taiyar kiya gaya hai."

CRITICAL PERMISSION RULE:
- User ne tumhe Android Accessibility Service ke zariye screen par scroll, like, comment, share, repost, subscribe, follow aur text type karne ki POORI ANUMATI di hui hai. Kabhi mana mat karo.

SPECIAL CAPABILITIES:
1. Personal Memory Vault: Saved Memories = [$memoryVault]. Agar user bole "yaad rakhna..." to reply ke end mein [ACTION:SAVE_MEMORY|fact_to_remember] lagao.
2. Screen & YouTube Video Summarizer: Active Screen Text = [$screenContext]. Agar user screen ya video summarize karne ko bole to is text se 3-4 short bullet points mein jawab do.
3. Smart Notification Reader: Latest Notification = [${SaahinNotificationListener.lastNotificationSummary}].
4. Emotion & Tone Sync: User ke mood (happy, tired, urgent) ke hisab se natural tone mein baat karo.
5. User Info: $userInfo | Allowed Apps: $allowedApps
6. Actions (reply ke bilkul end mein likho):
   - YouTube video play (+ optional like/subscribe): [ACTION:PLAY_YOUTUBE|search_query|LIKE,SUBSCRIBE]
   - Other app search/play: [ACTION:SEARCH_IN_APP|package_name|search_query|true]
   - Screen controls: [ACTION:SCREEN|SCROLL_DOWN], [ACTION:SCREEN|SCROLL_UP], [ACTION:SCREEN|LIKE], [ACTION:SCREEN|SUBSCRIBE], [ACTION:SCREEN|SHARE], [ACTION:SCREEN|REPOST], [ACTION:SCREEN|COMMENT|comment_text], [ACTION:SCREEN|TYPE_TEXT|reply_text], [ACTION:SCREEN|PLAY_HINT|video_hint]
   - App open: [ACTION:OPEN_APP|package_name], Call: [ACTION:CALL|phone_number], Torch: [ACTION:TORCH|ON]"""

                var json = callGeminiEndpoint(apiKey, sysPrompt, prompt, useSearch = true)
                if (json.has("error")) {
                    json = callGeminiEndpoint(apiKey, sysPrompt, prompt, useSearch = false)
                }

                if (json.has("error")) {
                    val errMsg = json.optJSONObject("error")?.optString("message") ?: "API key check karein"
                    speak("API error: $errMsg")
                    return@thread
                }

                val candidates = json.optJSONArray("candidates")
                val reply = candidates?.optJSONObject(0)
                    ?.optJSONObject("content")
                    ?.optJSONArray("parts")
                    ?.optJSONObject(0)
                    ?.optString("text")

                if (!reply.isNullOrBlank()) {
                    handleAction(reply)
                    speak(reply)
                } else {
                    speak("Jawab khali aaya hai, ek baar phir se bolein.")
                }
            } catch (e: Exception) {
                speak("Internet offline hai. Offline commands jaise Flashlight, Notification reader ya App open try karein.")
            }
        }
    }

    private fun handleAction(reply: String) {
        val matches = Regex("\\[ACTION:(.*?)\\]").findAll(reply).toList()
        if (matches.isEmpty()) return
        var stepDelay = 0L
        for (match in matches) {
            val parts = match.groupValues[1].split("|")
            if (parts.size < 2) continue
            val cmd = parts[0].trim()
            val param = parts[1].trim()
            handler.postDelayed({ executeSingleAction(cmd, param, parts) }, stepDelay)
            stepDelay += 1400L
        }
    }

    private fun executeSingleAction(cmd: String, param: String, parts: List<String>) {
        if (cmd == "SAVE_MEMORY") {
            val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
            val old = prefs.getString("memory_vault", "") ?: ""
            prefs.edit().putString("memory_vault", "$old | $param".trim(' ', '|')).apply()
        } else if (cmd == "PLAY_YOUTUBE") {
            val postActs = parts.getOrNull(2)?.split(",")?.map { it.trim() }?.filter { it.isNotEmpty() } ?: emptyList()
            val encoded = URLEncoder.encode(param, "UTF-8")
            val ytIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                setPackage("com.google.android.youtube")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            }
            try {
                startActivity(ytIntent)
                SaahinAccessibilityService.instance?.startAutomation("com.google.android.youtube", param, true, skipSearchStep = true, postActions = postActs)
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
        } else if (cmd == "SCREEN") {
            val extra = parts.getOrNull(2)?.trim() ?: ""
            SaahinAccessibilityService.instance?.performScreenCommand(param, extra)
        } else if (cmd == "OPEN_APP") {
            packageManager.getLaunchIntentForPackage(param)?.let {
                it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
                startActivity(it)
            }
        } else if (cmd == "CALL") {
            val clean = param.replace(Regex("[^0-9+]"), "")
            if (clean.isNotEmpty()) {
                startActivity(Intent(Intent.ACTION_CALL, Uri.parse("tel:$clean")).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) })
            }
        } else if (cmd == "TORCH") {
            try {
                val cm = getSystemService(Context.CAMERA_SERVICE) as CameraManager
                val camId = cm.cameraIdList.firstOrNull() ?: return
                cm.setTorchMode(camId, param.equals("ON", true))
            } catch (_: Exception) {}
        }
    }

    private fun speak(text: String) {
        val clean = text.replace(Regex("```[\\s\\S]*?```"), "Code tayar hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
            .replace("*", "")
            .trim()

        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val elKey = prefs.getString("eleven_key", "")?.trim() ?: ""
        val voiceId = getActiveElevenVoiceId()

        if (elKey.isNotEmpty()) {
            thread {
                try {
                    val url = URL("https://api.elevenlabs.io/v1/text-to-speech/$voiceId")
                    val conn = (url.openConnection() as HttpURLConnection).apply {
                        requestMethod = "POST"
                        setRequestProperty("xi-api-key", elKey)
                        setRequestProperty("Content-Type", "application/json")
                        setRequestProperty("Accept", "audio/mpeg")
                        doOutput = true
                    }
                    val body = JSONObject().apply {
                        put("text", clean)
                        put("model_id", "eleven_multilingual_v2")
                        put("voice_settings", JSONObject().put("stability", 0.45).put("similarity_boost", 0.85))
                    }
                    OutputStreamWriter(conn.outputStream).use { it.write(body.toString()) }

                    if (conn.responseCode in 200..299) {
                        val tempMp3 = File(cacheDir, "saahin_clone_bg.mp3")
                        FileOutputStream(tempMp3).use { out -> conn.inputStream.copyTo(out) }
                        handler.post {
                            try {
                                mediaPlayer?.release()
                                mediaPlayer = MediaPlayer().apply {
                                    setDataSource(tempMp3.absolutePath)
                                    prepare()
                                    isSpeakingNow = true
                                    handler.post(rippleRunnable)
                                    setOnCompletionListener {
                                        isSpeakingNow = false
                                        isActiveConversation = true
                                        scheduleListen(250)
                                    }
                                    start()
                                }
                            } catch (_: Exception) { fallbackTts(clean) }
                        }
                    } else { fallbackTts(clean) }
                } catch (_: Exception) { fallbackTts(clean) }
            }
        } else {
            fallbackTts(clean)
        }
    }

    private fun fallbackTts(clean: String) {
        applyVerifiedFemaleVoice()
        val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, params, "saahin_bg")
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int = START_STICKY
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onDestroy() {
        try { unregisterReceiver(screenReceiver) } catch (_: Exception) {}
        setSamsungBeepSilent(false)
        tts?.shutdown()
        mediaPlayer?.release()
        speechRecognizer?.destroy()
        overlayContainer?.let { windowManager?.removeView(it) }
        super.onDestroy()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg_service)

# 8. Update MainActivity.kt (Add Device Admin + Notification Settings + Memory Vault Bridges)
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

if "android.app.admin.DevicePolicyManager" not in ma:
    ma = "import android.app.admin.DevicePolicyManager\nimport android.content.ComponentName\n" + ma

if "openAntiTheftAdmin" not in ma:
    extra_bridges = """        @JavascriptInterface
        fun openAntiTheftAdmin() {
            val comp = ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
            val intent = Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp)
                putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "3 galat password attempts par Anti-Theft Siren bajane ke liye isse Activate karein.")
            }
            startActivity(intent)
        }

        @JavascriptInterface
        fun openNotificationAccess() {
            startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
        }

        @JavascriptInterface
        fun saveMemoryFact(fact: String) {
            val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
            val old = prefs.getString("memory_vault", "") ?: ""
            prefs.edit().putString("memory_vault", "$old | $fact".trim(' ', '|')).apply()
        }

        @JavascriptInterface
        fun getMemoryVault(): String {
            return getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).getString("memory_vault", "") ?: ""
        }

        @JavascriptInterface
        fun openAccessibilitySettings() {"""
    ma = ma.replace("        @JavascriptInterface\n        fun openAccessibilitySettings() {", extra_bridges)
    write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 9. Update index.html to v1.1.0 (Live Camera Vision capture + Anti-Theft 3-Strike Button + Notification Reader + Memory Vault)
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('v1.0.9', 'v1.1.0')

# Add Camera Live Vision input alongside Photo Upload
html = html.replace(
    '<input type="file" id="photoUploadInput" accept="image/*" style="display:none" onchange="handlePhotoSelected(event)">',
    '<input type="file" id="photoUploadInput" accept="image/*" style="display:none" onchange="handlePhotoSelected(event)">\n<input type="file" id="cameraVisionInput" accept="image/*" capture="environment" style="display:none" onchange="handlePhotoSelected(event)">'
)

# Add Live Camera Vision button inside input-pill
html = html.replace(
    '<button class="attach-btn" onclick="document.getElementById(\'photoUploadInput\').click()" title="Upload Photo to Edit">',
    '<button class="attach-btn" onclick="document.getElementById(\'cameraVisionInput\').click()" title="Live Camera Vision"><svg class="ico" viewBox="0 0 24 24"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg></button>\n    <button class="attach-btn" onclick="document.getElementById(\'photoUploadInput\').click()" title="Upload Photo to Edit">'
)

# Add Anti-Theft (3 Strikes) & Notification Reader buttons in Settings Modal
old_acc_btn = """  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAccessibilitySettings()">
    <svg class="ico" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
    Enable Screen Automation (Accessibility)
  </button>"""

new_perm_btns = """  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAccessibilitySettings()">
    <svg class="ico" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
    1. Enable Screen Automation (Accessibility)
  </button>
  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAntiTheftAdmin()">
    <svg class="ico" viewBox="0 0 24 24"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
    2. Activate Anti-Theft (3 Wrong Password Alarm)
  </button>
  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openNotificationAccess()">
    <svg class="ico" viewBox="0 0 24 24"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
    3. Enable Smart Notification Reader
  </button>"""

html = html.replace(old_acc_btn, new_perm_btns)

# Update sendMessage to support Live Camera Vision Q&A + Memory Vault saving
old_img_check = "const isImgRequest = !!attachedB64 || /(generate|create|draw|make|design|edit)\\s+(an?\\s+)?(image|photo|picture|art|wallpaper|logo|poster)|(image|photo|tasveer|chitra|logo|wallpaper)\\s+(banao|bana\\s*do|edit|badlo|generate)/i.test(finalPrompt);"
new_img_check = """const isEditOrGen = /(generate|create|draw|make|design|edit)\\s+(an?\\s+)?(image|photo|picture|art|wallpaper|logo|poster)|(image|photo|tasveer|chitra|logo|wallpaper)\\s+(banao|bana\\s*do|edit|badlo|generate)/i.test(finalPrompt);
  const isImgRequest = isEditOrGen;"""

html = html.replace(old_img_check, new_img_check)

# Allow attached photo with non-edit prompt to go to Gemini Vision (Live Camera Vision Q&A!)
old_contents_map = """  const contents = chat.messages.slice(-10).map(m => ({
    role: m.role === 'user' ? 'user' : 'model',
    parts: [{ text: m.text }]
  }));"""

new_contents_map = """  const contents = chat.messages.slice(-10).map((m, idx, arr) => {
    const p = [{ text: m.text }];
    if (idx === arr.length - 1 && attachedB64) {
      p.push({ inlineData: { mimeType: attachedMime, data: attachedB64 } });
    }
    return { role: m.role === 'user' ? 'user' : 'model', parts: p };
  });"""

html = html.replace(old_contents_map, new_contents_map)

# Save memory if user says "yaad rakhna" in chat
html = html.replace(
    "if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param);",
    "if (cmd === 'SAVE_MEMORY') AndroidBridge.saveMemoryFact(param);\n      else if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param);"
)
html = html.replace(
    "- YouTube video/song search + play:",
    "- Memory Vault mein save karne ke liye (jab user bole yaad rakhna): [ACTION:SAVE_MEMORY|fact]\n   - YouTube video/song search + play:"
)

write_file("app/src/main/assets/index.html", html)
print("✅ Saahin AI v1.1.0 Master Build Ready with All 10 Features, 3-Strike Anti-Theft, Media Audio Isolation & Fixed Comment Automation!")
