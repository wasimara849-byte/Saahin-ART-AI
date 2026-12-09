import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update build.gradle & GitHub workflow to v1.2.0
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 11', 'versionCode 12').replace('versionName "1.1.0"', 'versionName "1.2.0"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.1.0", "v1.2.0")
    write_file(wf_path, wf)

# 2. Anti-Theft Receiver with Loud Alarm Stream + Saahin Voice Alert (3 Wrong Passwords)
anti_theft_kt = r'''package com.wasim.saahinai

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.Ringtone
import android.media.RingtoneManager
import android.os.Build
import android.os.UserHandle
import android.speech.tts.TextToSpeech
import android.widget.Toast
import java.util.Locale

class SaahinDeviceAdminReceiver : DeviceAdminReceiver() {

    companion object {
        var activeRingtone: Ringtone? = null
        var alertTts: TextToSpeech? = null

        fun stopAlarm() {
            try {
                activeRingtone?.stop()
                activeRingtone = null
                alertTts?.stop()
                alertTts?.shutdown()
                alertTts = null
            } catch (_: Exception) {}
        }
    }

    override fun onPasswordFailed(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordFailed(context, intent, user)
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val failedCount = dpm.currentFailedPasswordAttempts

        if (failedCount >= 3) {
            try {
                val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                val maxAlarm = am.getStreamMaxVolume(AudioManager.STREAM_ALARM)
                val maxMusic = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
                am.setStreamVolume(AudioManager.STREAM_ALARM, maxAlarm, 0)
                am.setStreamVolume(AudioManager.STREAM_MUSIC, maxMusic, 0)

                if (activeRingtone?.isPlaying != true) {
                    val alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
                        ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)
                    activeRingtone = RingtoneManager.getRingtone(context.applicationContext, alarmUri)
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                        activeRingtone?.isLooping = true
                    }
                    activeRingtone?.audioAttributes = AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                    activeRingtone?.play()
                }

                alertTts = TextToSpeech(context.applicationContext) { status ->
                    if (status == TextToSpeech.SUCCESS) {
                        alertTts?.setLanguage(Locale("hi", "IN"))
                        alertTts?.setPitch(1.2f)
                        alertTts?.speak(
                            "Savdhaan! Teen baar galat password dala gaya hai. Phone unlock karke alarm band karein.",
                            TextToSpeech.QUEUE_FLUSH,
                            null,
                            "theft_alert"
                        )
                    }
                }
            } catch (_: Exception) {}
            Toast.makeText(context, "ANTI-THEFT ALERT: 3 Wrong Password Attempts!", Toast.LENGTH_LONG).show()
        }
    }

    override fun onPasswordSucceeded(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordSucceeded(context, intent, user)
        stopAlarm()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinDeviceAdminReceiver.kt", anti_theft_kt)

# 3. Upgrade SaahinAccessibilityService.kt (Clipboard Paste + Send for YouTube/Instagram Comments + Reliable Social Controls)
acc_service = r'''package com.wasim.saahinai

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
                val opened = clickSocialNode(root, listOf("comment", "comments", "add a comment"), listOf("comment_button", "row_feed_button_comment", "comment"))
                if (param.isNotEmpty()) {
                    handler.postDelayed({
                        val r2 = getActiveAppRoot() ?: return@postDelayed
                        var edit = findEditableNode(r2)
                        if (edit == null) {
                            clickSocialNode(r2, listOf("add a comment", "add a public comment", "write a comment"), emptyList())
                        }
                        handler.postDelayed({
                            val r3 = getActiveAppRoot() ?: return@postDelayed
                            edit = findEditableNode(r3)
                            if (edit != null) {
                                pasteTextIntoNode(edit!!, param)
                                handler.postDelayed({
                                    val r4 = getActiveAppRoot() ?: return@postDelayed
                                    val sent = clickSocialNode(r4, listOf("send", "post", "comment"), listOf("send_button", "post_button", "send"))
                                    if (!sent) {
                                        val rect = Rect()
                                        edit!!.getBoundsInScreen(rect)
                                        tapAtCoordinates(dm.widthPixels - 60f, rect.exactCenterY())
                                    }
                                }, 900)
                            }
                        }, 1000)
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

# 4. Upgrade MainActivity.kt (True Live Camera Intent + Scoped-Storage Safe Audio Recording in Music/Saahin_Safety_Recordings)
main_activity = r'''package com.wasim.saahinai

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.app.admin.DevicePolicyManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ComponentName
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.hardware.camera2.CameraManager
import android.media.MediaPlayer
import android.media.MediaRecorder
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Parcelable
import android.provider.AlarmClock
import android.provider.MediaStore
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.util.Base64
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.concurrent.thread

class MainActivity : AppCompatActivity(), TextToSpeech.OnInitListener {

    private lateinit var webView: WebView
    private var tts: TextToSpeech? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var mediaPlayer: MediaPlayer? = null
    private var mediaRecorder: MediaRecorder? = null
    private var isRecordingSample = false
    private var safetyRecorderFg: MediaRecorder? = null
    private var isSafetyRecordingFg = false
    private var currentSafetyPath = ""
    private var isMicBusy = false
    private var fileUploadCallback: ValueCallback<Array<Uri>>? = null
    private var pendingCameraUri: Uri? = null

    private val mediaPickerLauncher = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val uris = if (result.resultCode == Activity.RESULT_OK) {
            when {
                result.data?.data != null -> arrayOf(result.data!!.data!!)
                pendingCameraUri != null -> arrayOf(pendingCameraUri!!)
                else -> null
            }
        } else null
        fileUploadCallback?.onReceiveValue(uris)
        fileUploadCallback = null
        pendingCameraUri = null
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        requestAppPermissions()
        tts = TextToSpeech(this, this, "com.google.android.tts")

        webView = WebView(this)
        setContentView(webView)

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = true
        }
        webView.webViewClient = WebViewClient()
        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                fileUploadCallback?.onReceiveValue(null)
                fileUploadCallback = filePathCallback
                pendingCameraUri = null

                if (fileChooserParams?.isCaptureEnabled == true) {
                    // Open real phone Camera directly
                    val values = ContentValues().apply {
                        put(MediaStore.Images.Media.DISPLAY_NAME, "Saahin_Cam_${System.currentTimeMillis()}.jpg")
                        put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                    }
                    val uri = contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                    pendingCameraUri = uri
                    val camIntent = Intent(MediaStore.ACTION_IMAGE_CAPTURE).apply {
                        putExtra(MediaStore.EXTRA_OUTPUT, uri)
                    }
                    mediaPickerLauncher.launch(camIntent)
                } else {
                    // Open Gallery directly
                    val galIntent = Intent(Intent.ACTION_PICK, MediaStore.Images.Media.EXTERNAL_CONTENT_URI).apply {
                        type = "image/*"
                    }
                    mediaPickerLauncher.launch(galIntent)
                }
                return true
            }
        }
        webView.addJavascriptInterface(AndroidBridge(), "AndroidBridge")
        webView.loadUrl("file:///android_asset/index.html")
    }

    private fun requestAppPermissions() {
        val perms = mutableListOf(
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.CALL_PHONE,
            Manifest.permission.READ_CONTACTS,
            Manifest.permission.CAMERA
        )
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            perms.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        val needed = perms.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        if (needed.isNotEmpty()) {
            ActivityCompat.requestPermissions(this, needed.toTypedArray(), 101)
        }
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            applySelectedFemaleVoice()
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

    private fun applySelectedFemaleVoice() {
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

    private fun playWakeSound() {
        try {
            val mp = MediaPlayer.create(this, R.raw.wake_chime)
            mp?.setOnCompletionListener { it.release() }
            mp?.start()
        } catch (_: Exception) {}
    }

    private fun speakText(text: String) {
        val clean = text.replace(Regex("```[\\s\\S]*?```"), "Code screen par likh diya hai.")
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
                        val tempMp3 = File(cacheDir, "saahin_clone_fg.mp3")
                        FileOutputStream(tempMp3).use { out -> conn.inputStream.copyTo(out) }
                        runOnUiThread {
                            try {
                                mediaPlayer?.release()
                                mediaPlayer = MediaPlayer().apply {
                                    setDataSource(tempMp3.absolutePath)
                                    prepare()
                                    start()
                                }
                            } catch (_: Exception) { fallbackSpeak(clean) }
                        }
                    } else {
                        val errText = conn.errorStream?.bufferedReader()?.readText() ?: "Key/Quota error"
                        runOnUiThread {
                            Toast.makeText(this@MainActivity, "ElevenLabs: $errText", Toast.LENGTH_LONG).show()
                            fallbackSpeak(clean)
                        }
                    }
                } catch (_: Exception) {
                    runOnUiThread { fallbackSpeak(clean) }
                }
            }
        } else {
            fallbackSpeak(clean)
        }
    }

    private fun fallbackSpeak(clean: String) {
        applySelectedFemaleVoice()
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_tts")
    }

    private fun runJs(script: String) {
        webView.post { webView.evaluateJavascript(script, null) }
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun setVoicePreset(preset: String) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit().putString("voice_preset", preset).apply()
            runOnUiThread { applySelectedFemaleVoice() }
        }

        @JavascriptInterface
        fun testCurrentVoice() {
            runOnUiThread {
                speakText("Namaste! Meri aawaz ab set ho gayi hai. Bataiye main aapki kya madad karun?")
            }
        }

        @JavascriptInterface
        fun syncSettings(apiKey: String, userInfo: String, allowedAppsJson: String, elevenKey: String, elevenVoiceId: String, voicePreset: String, appLang: String) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit()
                .putString("api_key", apiKey)
                .putString("user_info", userInfo)
                .putString("allowed_apps", allowedAppsJson)
                .putString("eleven_key", elevenKey)
                .putString("eleven_voice_id", elevenVoiceId)
                .putString("voice_preset", voicePreset)
                .putString("app_lang", appLang)
                .apply()
        }

        @JavascriptInterface
        fun saveBase64Image(base64Data: String) {
            try {
                val cleanB64 = base64Data.substringAfter(",")
                val bytes = Base64.decode(cleanB64, Base64.DEFAULT)
                val name = "Saahin_AI_${System.currentTimeMillis()}.png"
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, name)
                    put(MediaStore.Images.Media.MIME_TYPE, "image/png")
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                        put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/Saahin_AI")
                    }
                }
                val uri = contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                if (uri != null) {
                    contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
                    runOnUiThread {
                        Toast.makeText(this@MainActivity, "Saved in Gallery: Pictures/Saahin_AI/$name", Toast.LENGTH_LONG).show()
                    }
                }
            } catch (e: Exception) {
                runOnUiThread {
                    Toast.makeText(this@MainActivity, "Save failed: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun toggleSafetyRecorder(): String {
            return try {
                if (!isSafetyRecordingFg) {
                    val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault()).format(Date())
                    val fileName = "Safety_$stamp.m4a"
                    val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MUSIC), "Saahin_Safety_Recordings")
                    if (!dir.exists()) dir.mkdirs()
                    val outFile = File(dir, fileName)
                    currentSafetyPath = "Music/Saahin_Safety_Recordings/$fileName"

                    safetyRecorderFg = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this@MainActivity) else @Suppress("DEPRECATION") MediaRecorder()).apply {
                        setAudioSource(MediaRecorder.AudioSource.MIC)
                        setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                        setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                        setAudioSamplingRate(44100)
                        setAudioEncodingBitRate(128000)
                        setOutputFile(outFile.absolutePath)
                        prepare()
                        start()
                    }
                    isSafetyRecordingFg = true
                    "STARTED"
                } else {
                    safetyRecorderFg?.stop()
                    safetyRecorderFg?.release()
                    safetyRecorderFg = null
                    isSafetyRecordingFg = false
                    "SAVED: $currentSafetyPath"
                }
            } catch (e: Exception) {
                isSafetyRecordingFg = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun toggleSampleRecording(): String {
            return try {
                if (!isRecordingSample) {
                    val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MUSIC), "Saahin_Safety_Recordings")
                    if (!dir.exists()) dir.mkdirs()
                    val outFile = File(dir, "Voice_Clone_Sample.m4a")
                    mediaRecorder = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this@MainActivity) else @Suppress("DEPRECATION") MediaRecorder()).apply {
                        setAudioSource(MediaRecorder.AudioSource.MIC)
                        setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                        setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                        setAudioSamplingRate(44100)
                        setAudioEncodingBitRate(128000)
                        setOutputFile(outFile.absolutePath)
                        prepare()
                        start()
                    }
                    isRecordingSample = true
                    "RECORDING"
                } else {
                    mediaRecorder?.stop()
                    mediaRecorder?.release()
                    mediaRecorder = null
                    isRecordingSample = false
                    "SAVED"
                }
            } catch (e: Exception) {
                isRecordingSample = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun speak(text: String) { runOnUiThread { speakText(text) } }

        @JavascriptInterface
        fun startSingleVoice() {
            runOnUiThread {
                if (isMicBusy) {
                    speechRecognizer?.cancel()
                    isMicBusy = false
                    SaahinBackgroundService.isPausedByForeground = false
                    runJs("onVoiceStateChange(false)")
                    return@runOnUiThread
                }
                isMicBusy = true
                SaahinBackgroundService.isPausedByForeground = true
                tts?.stop()
                mediaPlayer?.stop()
                playWakeSound()
                runJs("onVoiceStateChange(true)")

                speechRecognizer?.destroy()
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this@MainActivity)
                speechRecognizer?.setRecognitionListener(object : RecognitionListener {
                    override fun onReadyForSpeech(params: Bundle?) {}
                    override fun onBeginningOfSpeech() {}
                    override fun onRmsChanged(rmsdB: Float) {}
                    override fun onBufferReceived(buffer: ByteArray?) {}
                    override fun onEndOfSpeech() {}
                    override fun onError(error: Int) {
                        isMicBusy = false
                        SaahinBackgroundService.isPausedByForeground = false
                        runJs("onVoiceStateChange(false)")
                    }
                    override fun onResults(results: Bundle?) {
                        isMicBusy = false
                        SaahinBackgroundService.isPausedByForeground = false
                        runJs("onVoiceStateChange(false)")
                        val spoken = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                        if (spoken.isNotEmpty()) runJs("onVoiceInputReceived(${JSONObject.quote(spoken)})")
                    }
                    override fun onPartialResults(partialResults: Bundle?) {}
                    override fun onEvent(eventType: Int, params: Bundle?) {}
                })

                val lang = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).getString("app_lang", "hi-IN") ?: "hi-IN"
                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang)
                }
                try { speechRecognizer?.startListening(intent) } catch (_: Exception) {
                    isMicBusy = false
                    SaahinBackgroundService.isPausedByForeground = false
                    runJs("onVoiceStateChange(false)")
                }
            }
        }

        @JavascriptInterface
        fun setBackgroundWake(enable: Boolean) {
            runOnUiThread {
                if (enable) {
                    if (!Settings.canDrawOverlays(this@MainActivity)) {
                        startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
                        return@runOnUiThread
                    }
                    playWakeSound()
                    val serviceIntent = Intent(this@MainActivity, SaahinBackgroundService::class.java)
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(serviceIntent)
                    else startService(serviceIntent)
                } else {
                    stopService(Intent(this@MainActivity, SaahinBackgroundService::class.java))
                }
            }
        }

        @JavascriptInterface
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
        }

        @JavascriptInterface
        fun readActiveScreen(): String {
            return SaahinAccessibilityService.instance?.readFullScreenText() ?: ""
        }

        @JavascriptInterface
        fun screenCommand(action: String, param: String) {
            SaahinAccessibilityService.instance?.performScreenCommand(action, param)
        }

        @JavascriptInterface
        fun runInTermux(command: String) {
            runOnUiThread {
                val cb = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cb.setPrimaryClip(ClipData.newPlainText("TermuxCmd", command))
                val launch = packageManager.getLaunchIntentForPackage("com.termux")
                if (launch != null) {
                    Toast.makeText(this@MainActivity, "Code copied! Termux mein paste karein.", Toast.LENGTH_LONG).show()
                    startActivity(launch)
                } else {
                    Toast.makeText(this@MainActivity, "Code clipboard mein copy ho gaya hai.", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun toggleTorch(enable: Boolean) {
            try {
                val cm = getSystemService(Context.CAMERA_SERVICE) as CameraManager
                val camId = cm.cameraIdList.firstOrNull() ?: return
                cm.setTorchMode(camId, enable)
            } catch (_: Exception) {}
        }

        @JavascriptInterface
        fun openSystemPanel(panel: String) {
            val action = when (panel.uppercase()) {
                "WIFI" -> Settings.ACTION_WIFI_SETTINGS
                "BLUETOOTH" -> Settings.ACTION_BLUETOOTH_SETTINGS
                "ALARM" -> AlarmClock.ACTION_SHOW_ALARMS
                else -> Settings.ACTION_SETTINGS
            }
            startActivity(Intent(action))
        }

        @JavascriptInterface
        fun getInstalledApps(): String {
            val pm = packageManager
            val intent = Intent(Intent.ACTION_MAIN, null).apply { addCategory(Intent.CATEGORY_LAUNCHER) }
            val apps = pm.queryIntentActivities(intent, 0)
            val arr = JSONArray()
            for (info in apps) {
                val obj = JSONObject()
                obj.put("name", info.loadLabel(pm).toString())
                obj.put("pkg", info.activityInfo.packageName)
                arr.put(obj)
            }
            return arr.toString()
        }

        @JavascriptInterface
        fun openApp(packageName: String): Boolean {
            val launchIntent = packageManager.getLaunchIntentForPackage(packageName)
            return if (launchIntent != null) {
                startActivity(launchIntent)
                true
            } else false
        }

        @JavascriptInterface
        fun makeCall(number: String) {
            val cleanNum = number.replace(Regex("[^0-9+]"), "")
            if (cleanNum.isNotEmpty()) {
                startActivity(Intent(Intent.ACTION_CALL, Uri.parse("tel:$cleanNum")))
            }
        }

        @JavascriptInterface
        fun clickOnScreen(text: String): Boolean {
            return SaahinAccessibilityService.instance?.clickByText(text) ?: false
        }

        @JavascriptInterface
        fun openAntiTheftAdmin() {
            val comp = ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
            val intent = Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp as Parcelable)
                putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "3 galat password par Saahin Anti-Theft Siren bajane ke liye Activate karein.")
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
        fun openAccessibilitySettings() {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        }
    }

    override fun onDestroy() {
        tts?.shutdown()
        mediaPlayer?.release()
        mediaRecorder?.release()
        safetyRecorderFg?.release()
        speechRecognizer?.destroy()
        super.onDestroy()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", main_activity)

# 5. Update SaahinBackgroundService.kt recording folder to Music/Saahin_Safety_Recordings
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()
bg = bg.replace("Environment.DIRECTORY_DOWNLOADS", "Environment.DIRECTORY_MUSIC")
bg = bg.replace("Downloads folder", "Music/Saahin_Safety_Recordings folder")
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

# 6. Upgrade index.html (Visible Spaced Mic Button + API Key Show/Hide Eye Toggle + Pro Glassmorphic Settings Cards)
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('v1.1.0', 'v1.2.0')

# Fix Input Bar CSS so Mic Button NEVER gets pushed off-screen
old_dock_css = """  .input-bar { padding: 10px 14px 16px; background: var(--bg-card); backdrop-filter: blur(16px); border-top: 1px solid var(--border-col); display: flex; align-items: flex-end; gap: 18px; }
  .input-pill { flex: 1; display: flex; align-items: flex-end; background: rgba(128,128,128,0.1); border: 1px solid var(--border-col); border-radius: 22px; padding: 6px 8px 6px 10px; gap: 8px; }
  .input-pill:focus-within { border-color: var(--accent); }
  .attach-btn { background: rgba(128,128,128,0.14); border: none; color: var(--text-main); width: 34px; height: 34px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .attach-btn:active { background: var(--accent); color: #000; }
  .text-input { flex: 1; background: transparent; border: none; color: var(--text-main); padding: 6px 2px; font-size: 14px; line-height: 1.4; outline: none; resize: none; max-height: 120px; overflow-y: auto; }
  .send-btn { background: var(--accent); border: none; color: #000; width: 34px; height: 34px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .cyan-ball { width: 50px; height: 50px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #a5f3fc, #00bcd4); border: none; box-shadow: 0 0 20px var(--accent-glow); color: #000; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: transform 0.2s; }"""

new_dock_css = """  .input-bar { width: 100%; padding: 10px 12px 14px; background: var(--bg-card); backdrop-filter: blur(18px); border-top: 1px solid var(--border-col); display: flex; align-items: flex-end; gap: 14px; }
  .input-pill { flex: 1; min-width: 0; display: flex; align-items: flex-end; background: rgba(128,128,128,0.11); border: 1px solid var(--border-col); border-radius: 22px; padding: 5px 6px 5px 8px; gap: 6px; }
  .input-pill:focus-within { border-color: var(--accent); box-shadow: 0 0 12px var(--accent-soft); }
  .attach-btn { background: rgba(128,128,128,0.16); border: none; color: var(--text-main); width: 30px; height: 30px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .attach-btn:active { background: var(--accent); color: #000; }
  .text-input { flex: 1; min-width: 0; background: transparent; border: none; color: var(--text-main); padding: 5px 2px; font-size: 13.5px; line-height: 1.4; outline: none; resize: none; max-height: 115px; overflow-y: auto; }
  .send-btn { background: var(--accent); border: none; color: #000; width: 32px; height: 32px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .cyan-ball { width: 46px; height: 46px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #a5f3fc, #00bcd4); border: none; box-shadow: 0 0 18px var(--accent-glow); color: #000; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: transform 0.2s; }
  .pass-wrap { display: flex; align-items: center; background: rgba(128,128,128,0.08); border: 1px solid var(--border-col); border-radius: 12px; padding-right: 8px; }
  .pass-wrap input { flex: 1; background: transparent !important; border: none !important; }
  .eye-btn { background: none; border: none; color: var(--accent); padding: 8px; cursor: pointer; display: flex; align-items: center; justify-content: center; }
  .pro-card { background: rgba(255,255,255,0.03); border: 1px solid var(--border-col); border-radius: 16px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }"""

html = html.replace(old_dock_css, new_dock_css)

# Add Eye Show/Hide Toggle to Gemini API Key & ElevenLabs API Key
html = html.replace(
    '<input type="password" id="apiKeyInput" placeholder="AIzaSy... yahan apni key paste karein">',
    '''<div class="pass-wrap">
      <input type="password" id="apiKeyInput" placeholder="AIzaSy... yahan apni key paste karein">
      <button type="button" class="eye-btn" onclick="togglePassVisibility('apiKeyInput', this)" title="Show/Hide Key">
        <svg class="ico" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
      </button>
    </div>'''
)

html = html.replace(
    '<input type="password" id="elevenKeyInput" placeholder="ElevenLabs API Key (Optional - sk_...)">',
    '''<div class="pass-wrap">
      <input type="password" id="elevenKeyInput" placeholder="ElevenLabs API Key (Optional - sk_...)">
      <button type="button" class="eye-btn" onclick="togglePassVisibility('elevenKeyInput', this)" title="Show/Hide Key">
        <svg class="ico" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
      </button>
    </div>'''
)

# Add togglePassVisibility JS helper & update Safety Recorder status text
html = html.replace(
    "function toggleSafetyRecUI() {",
    """function togglePassVisibility(inputId, btn) {
  const inp = document.getElementById(inputId);
  if (!inp) return;
  inp.type = inp.type === 'password' ? 'text' : 'password';
  btn.style.opacity = inp.type === 'text' ? '1' : '0.6';
}

function toggleSafetyRecUI() {"""
)

html = html.replace(
    "} else if (res === 'STOPPED') {\n    lbl.textContent = '4. Self-Defence Audio Recorder (Saved in Downloads)';",
    "} else if (res.startsWith('SAVED:')) {\n    lbl.textContent = '4. Saved: ' + res.replace('SAVED: ', '');"
)

write_file("app/src/main/assets/index.html", html)
print("✅ Saahin AI v1.2.0 Ready: Visible Mic Button, True Live Camera, Music/Saahin_Safety_Recordings Path, Eye Key Toggle, Loud Anti-Theft Siren+Voice & YouTube Paste Comment!")
