import os

files = {
    "app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.CALL_PHONE" />
    <uses-permission android:name="android.permission.READ_CONTACTS" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />
    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.QUERY_ALL_PACKAGES" tools:ignore="QueryAllPackagesPermission" />

    <application
        android:allowBackup="true"
        android:icon="@drawable/ic_saahin_logo"
        android:label="Saahin AI"
        android:supportsRtl="true"
        android:theme="@style/Theme.Material3.DayNight.NoActionBar">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".SaahinBackgroundService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="microphone" />

        <service
            android:name=".SaahinAccessibilityService"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"
            android:exported="true">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/accessibility_service_config" />
        </service>
    </application>
</manifest>
""",

    "app/src/main/res/drawable/ic_saahin_logo.xml": """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#0B132B"
        android:pathData="M0,0h108v108h-108z" />
    <path
        android:strokeColor="#00E5FF"
        android:strokeWidth="3.5"
        android:fillColor="#00000000"
        android:pathData="M54,14 A40,40 0 1,1 53.9,14 Z" />
    <path
        android:strokeColor="#A855F7"
        android:strokeWidth="3"
        android:strokeLineCap="round"
        android:fillColor="#00000000"
        android:pathData="M34,46 Q46,26 72,34 Q58,46 68,58 Q48,54 34,68 Z" />
    <path
        android:strokeColor="#00E5FF"
        android:strokeWidth="3.5"
        android:strokeLineCap="round"
        android:fillColor="#00000000"
        android:pathData="M32,76 L38,76 L43,66 L49,86 L55,62 L61,84 L66,72 L76,76" />
</vector>
""",

    "app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt": """package com.wasim.saahinai

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.hardware.camera2.CameraManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import androidx.core.app.NotificationCompat
import org.json.JSONArray
import org.json.JSONObject
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.random.Random

class SaahinBackgroundService : Service(), TextToSpeech.OnInitListener {

    private var windowManager: WindowManager? = null
    private var overlayContainer: FrameLayout? = null
    private var rippleRing: View? = null
    private var coreBall: View? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private val handler = Handler(Looper.getMainLooper())
    private var isActiveConversation = false
    private var isSpeakingNow = false

    private val rippleRunnable = object : Runnable {
        override fun run() {
            if (isSpeakingNow && rippleRing != null && coreBall != null) {
                val scale = 1.15f + Random.nextFloat() * 0.65f
                rippleRing?.animate()?.scaleX(scale)?.scaleY(scale)?.alpha(0.35f)?.setDuration(110)?.start()
                coreBall?.animate()?.scaleX(1.0f + (scale - 1.15f) * 0.25f)?.scaleY(1.0f + (scale - 1.15f) * 0.25f)?.setDuration(110)?.start()
                handler.postDelayed(this, 120)
            } else {
                rippleRing?.animate()?.scaleX(1f)?.scaleY(1f)?.alpha(0.6f)?.setDuration(200)?.start()
                coreBall?.animate()?.scaleX(1f)?.scaleY(1f)?.setDuration(200)?.start()
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        startForegroundNotification()
        tts = TextToSpeech(this, this)
        setupFloatingCyanBall()
        setupRecognizer()
        startListening()
    }

    private fun startForegroundNotification() {
        val channelId = "saahin_wake_channel"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(channelId, "Saahin Hands-Free Wake", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java)?.createNotificationChannel(channel)
        }
        val notification: Notification = NotificationCompat.Builder(this, channelId)
            .setContentTitle("Saahin AI Active")
            .setContentText("Kisi bhi screen par 'Hey Saahin' bolein...")
            .setSmallIcon(R.drawable.ic_saahin_logo)
            .setOngoing(true)
            .build()
        startForeground(1001, notification)
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            tts?.setLanguage(Locale("hi", "IN"))
            tts?.setPitch(1.12f)
            tts?.voices?.firstOrNull {
                it.locale.language == "hi" && (it.name.contains("female", true) || it.name.contains("hi-in-x-hie", true))
            }?.let { tts?.voice = it }

            tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(utteranceId: String?) {
                    isSpeakingNow = true
                    handler.post(rippleRunnable)
                }
                override fun onDone(utteranceId: String?) {
                    isSpeakingNow = false
                    handler.post {
                        isActiveConversation = true
                        startListening()
                    }
                }
                override fun onError(utteranceId: String?) {
                    isSpeakingNow = false
                }
            })
        }
    }

    private fun setupFloatingCyanBall() {
        if (!Settings.canDrawOverlays(this)) return
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager

        overlayContainer = FrameLayout(this).apply {
            visibility = View.GONE
            setOnClickListener {
                tts?.stop()
                isSpeakingNow = false
                isActiveConversation = false
                visibility = View.GONE
            }
        }

        val sizePx = (74 * resources.displayMetrics.density).toInt()
        val corePx = (48 * resources.displayMetrics.density).toInt()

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
            ).apply {
                shape = GradientDrawable.OVAL
            }
            elevation = 14f
        }

        overlayContainer?.addView(rippleRing, FrameLayout.LayoutParams(corePx, corePx, Gravity.CENTER))
        overlayContainer?.addView(coreBall, FrameLayout.LayoutParams(corePx, corePx, Gravity.CENTER))

        val layoutFlag = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        else WindowManager.LayoutParams.TYPE_PHONE

        val params = WindowManager.LayoutParams(
            sizePx, sizePx, layoutFlag,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.END or Gravity.CENTER_VERTICAL
            x = 18
        }

        windowManager?.addView(overlayContainer, params)
    }

    private fun showBall() {
        handler.post {
            if (overlayContainer == null && Settings.canDrawOverlays(this)) {
                setupFloatingCyanBall()
            }
            overlayContainer?.visibility = View.VISIBLE
        }
    }

    private fun hideBall() {
        handler.post {
            isActiveConversation = false
            overlayContainer?.visibility = View.GONE
        }
    }

    private fun setupRecognizer() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) return
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
        speechRecognizer?.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {}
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
                if (!isSpeakingNow) {
                    handler.postDelayed({ startListening() }, 450)
                }
            }

            override fun onResults(results: Bundle?) {
                val text = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                if (text.isNotEmpty()) {
                    processVoice(text)
                } else if (!isSpeakingNow) {
                    handler.postDelayed({ startListening() }, 400)
                }
            }

            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
    }

    private fun startListening() {
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
        }
        try {
            speechRecognizer?.startListening(intent)
        } catch (_: Exception) {}
    }

    private fun processVoice(spoken: String) {
        val lower = spoken.lowercase(Locale.getDefault())

        if (lower.contains("bye saahin") || lower.contains("band karo") || lower.contains("chup raho")) {
            hideBall()
            speak("Thik hai, jab zaroorat ho Hey Saahin bolna.")
            return
        }

        val hasWake = lower.contains("hey saahin") || lower.contains("saahin") || lower.contains("साहिन") || lower.contains("हे साहिन")
        if (!isActiveConversation && !hasWake) {
            handler.postDelayed({ startListening() }, 300)
            return
        }

        showBall()
        isActiveConversation = true
        val cleaned = spoken.replace(Regex("""(?i)(hey\s*saahin|saahin|हे\s*साहिन|साहिन)"""), "").trim()
        if (cleaned.isEmpty()) {
            speak("Haan boliye, main sun rahi hoon.")
            return
        }

        askGeminiInBackground(cleaned)
    }

    private fun askGeminiInBackground(prompt: String) {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val apiKey = prefs.getString("api_key", "")?.trim() ?: ""
        val userInfo = prefs.getString("user_info", "Not provided") ?: "Not provided"
        val allowedApps = prefs.getString("allowed_apps", "{}") ?: "{}"

        if (apiKey.isEmpty()) {
            speak("Pehle Saahin app kholkar Settings mein apni Gemini API key save karein.")
            return
        }

        thread {
            try {
                val sysPrompt = """Tumhara naam Saahin (female AI assistant) hai. User tumse kisi bhi screen par floating ball ke zariye baat kar raha hai.
Rules:
1. Natural Hindi/Hinglish mein chhota aur clear jawab do taaki sunne mein achha lage.
2. Har baat par haan mat bolo, pehle samjho.
3. User ke baare mein sab jaankari: $userInfo
4. Allowed Apps JSON: $allowedApps
5. Agar allowed app kholna ho to end mein likho: [ACTION:OPEN_APP|package_name]
6. Agar call karna ho to end mein likho: [ACTION:CALL|number]
7. Agar flashlight on/off karni ho to likho: [ACTION:TORCH|ON] ya [ACTION:TORCH|OFF]"""

                val payload = JSONObject().apply {
                    put("system_instruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text", sysPrompt))))
                    put("contents", JSONArray().put(JSONObject().put("role", "user").put("parts", JSONArray().put(JSONObject().put("text", prompt)))))
                    put("tools", JSONArray().put(JSONObject().put("google_search", JSONObject())))
                }

                val url = URL("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=$apiKey")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    setRequestProperty("Content-Type", "application/json")
                    doOutput = true
                }
                OutputStreamWriter(conn.outputStream).use { it.write(payload.toString()) }

                val responseStr = (if (conn.responseCode in 200..299) conn.inputStream else conn.errorStream).bufferedReader().readText()
                val json = JSONObject(responseStr)
                val reply = json.optJSONArray("candidates")
                    ?.optJSONObject(0)
                    ?.optJSONObject("content")
                    ?.optJSONArray("parts")
                    ?.optJSONObject(0)
                    ?.optString("text") ?: "Maaf kijiye, abhi jawab nahi mil paya."

                handleAction(reply)
                speak(reply)
            } catch (e: Exception) {
                speak("Internet connection check karein.")
            }
        }
    }

    private fun handleAction(reply: String) {
        val match = Regex("""\[ACTION:(.*?)\]""").find(reply) ?: return
        val parts = match.groupValues[1].split("|")
        if (parts.size < 2) return
        val cmd = parts[0].trim()
        val param = parts[1].trim()

        if (cmd == "OPEN_APP") {
            packageManager.getLaunchIntentForPackage(param)?.let {
                it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                startActivity(it)
            }
        } else if (cmd == "CALL") {
            val clean = param.replace(Regex("""[^0-9+]"""), "")
            if (clean.isNotEmpty()) {
                val intent = Intent(Intent.ACTION_CALL, Uri.parse("tel:$clean")).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(intent)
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
        val clean = text.replace(Regex("""```[\s\S]*?```"""), "Code tayar hai.")
            .replace(Regex("""\[ACTION:.*?\]"""), "")
            .replace("*", "")
            .trim()
        val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, params, "saahin_bg")
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        tts?.shutdown()
        speechRecognizer?.destroy()
        overlayContainer?.let { windowManager?.removeView(it) }
        super.onDestroy()
    }
}
""",

    "app/src/main/java/com/wasim/saahinai/MainActivity.kt": """package com.wasim.saahinai

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.hardware.camera2.CameraManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

class MainActivity : AppCompatActivity(), TextToSpeech.OnInitListener {

    private lateinit var webView: WebView
    private var tts: TextToSpeech? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var isDirectListening = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        requestAppPermissions()
        tts = TextToSpeech(this, this)

        webView = WebView(this)
        setContentView(webView)

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = true
        }
        webView.webViewClient = WebViewClient()
        webView.webChromeClient = WebChromeClient()
        webView.addJavascriptInterface(AndroidBridge(), "AndroidBridge")
        webView.loadUrl("file:///android_asset/index.html")

        setupSpeechRecognizer()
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
            tts?.setLanguage(Locale("hi", "IN"))
            tts?.setPitch(1.12f)
            tts?.voices?.firstOrNull {
                it.locale.language == "hi" && (it.name.contains("female", true) || it.name.contains("hi-in-x-hie", true))
            }?.let { tts?.voice = it }
        }
    }

    private fun setupSpeechRecognizer() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) return
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
        speechRecognizer?.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {}
            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() {}
            override fun onError(error: Int) {
                isDirectListening = false
                runJs("onVoiceStateChange(false)")
            }
            override fun onResults(results: Bundle?) {
                val spoken = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                isDirectListening = false
                runJs("onVoiceStateChange(false)")
                if (spoken.isNotEmpty()) {
                    runJs("onVoiceInputReceived(${JSONObject.quote(spoken)})")
                }
            }
            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
    }

    private fun speakText(text: String) {
        val clean = text.replace(Regex("""```[\s\S]*?```"""), "Code screen par likh diya hai.")
            .replace(Regex("""\[ACTION:.*?\]"""), "")
            .replace("*", "")
            .trim()
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_tts")
    }

    private fun runJs(script: String) {
        webView.post { webView.evaluateJavascript(script, null) }
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun syncSettings(apiKey: String, userInfo: String, allowedAppsJson: String) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit()
                .putString("api_key", apiKey)
                .putString("user_info", userInfo)
                .putString("allowed_apps", allowedAppsJson)
                .apply()
        }

        @JavascriptInterface
        fun speak(text: String) {
            runOnUiThread { speakText(text) }
        }

        @JavascriptInterface
        fun startSingleVoice() {
            runOnUiThread {
                tts?.stop()
                isDirectListening = true
                runJs("onVoiceStateChange(true)")
                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
                }
                try { speechRecognizer?.startListening(intent) } catch (_: Exception) {}
            }
        }

        @JavascriptInterface
        fun setBackgroundWake(enable: Boolean) {
            runOnUiThread {
                if (enable) {
                    if (!Settings.canDrawOverlays(this@MainActivity)) {
                        val intent = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
                        startActivity(intent)
                        return@runOnUiThread
                    }
                    val serviceIntent = Intent(this@MainActivity, SaahinBackgroundService::class.java)
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(serviceIntent)
                    else startService(serviceIntent)
                } else {
                    stopService(Intent(this@MainActivity, SaahinBackgroundService::class.java))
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
            val cleanNum = number.replace(Regex("""[^0-9+]"""), "")
            if (cleanNum.isNotEmpty()) {
                startActivity(Intent(Intent.ACTION_CALL, Uri.parse("tel:$cleanNum")))
            }
        }

        @JavascriptInterface
        fun clickOnScreen(text: String): Boolean {
            return SaahinAccessibilityService.instance?.clickByText(text) ?: false
        }

        @JavascriptInterface
        fun openAccessibilitySettings() {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        }
    }

    override fun onDestroy() {
        tts?.shutdown()
        speechRecognizer?.destroy()
        super.onDestroy()
    }
}
"""
}

for path, content in files.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace("file:///android_res/drawable/saahin_logo.png", "file:///android_res/drawable/ic_saahin_logo.xml")
html = html.replace("AndroidBridge.setHandsFree(handsFree)", "AndroidBridge.setBackgroundWake(handsFree)")
html = html.replace(
    "localStorage.setItem('saahin_user_info', document.getElementById('userInfoInput').value.trim());",
    "localStorage.setItem('saahin_user_info', document.getElementById('userInfoInput').value.trim()); if(window.AndroidBridge) AndroidBridge.syncSettings(localStorage.getItem('saahin_api_key'), localStorage.getItem('saahin_user_info'), localStorage.getItem('saahin_allowed_apps')||'{}');"
)
html = html.replace(
    "localStorage.setItem('saahin_allowed_apps', JSON.stringify(allowed));",
    "localStorage.setItem('saahin_allowed_apps', JSON.stringify(allowed)); if(window.AndroidBridge) AndroidBridge.syncSettings(localStorage.getItem('saahin_api_key')||'', localStorage.getItem('saahin_user_info')||'', JSON.stringify(allowed));"
)

with open("app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ Background Floating Cyan Ripple Ball + Built-in Logo + Gemini 3.5 Flash Lite updated!")
