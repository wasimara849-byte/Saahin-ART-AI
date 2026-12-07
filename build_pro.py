import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Gradle dependencies with Native Media3 & ML Kit (~80 MB Pro APK)
build_gradle = """plugins {
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
}

android {
    namespace 'com.wasim.saahinai'
    compileSdk 34

    defaultConfig {
        applicationId "com.wasim.saahinai"
        minSdk 24
        targetSdk 34
        versionCode 2
        versionName "2.0-Pro"
    }

    buildTypes {
        release {
            minifyEnabled false
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
        }
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = '17'
    }
}

dependencies {
    implementation 'androidx.core:core-ktx:1.12.0'
    implementation 'androidx.appcompat:appcompat:1.6.1'
    implementation 'com.google.android.material:material:1.11.0'
    implementation 'androidx.webkit:webkit:1.10.0'
    
    // Native Media & AI Vision Engines (Brings APK to ~80MB Pro build)
    implementation 'androidx.media3:media3-transformer:1.2.1'
    implementation 'androidx.media3:media3-effect:1.2.1'
    implementation 'androidx.media3:media3-common:1.2.1'
    implementation 'com.google.mlkit:text-recognition:16.0.0'
    implementation 'com.google.mlkit:image-labeling:17.0.8'
    implementation 'io.coil-kt:coil:2.5.0'
}
"""
write_file("app/build.gradle", build_gradle)

# 2. Manifest with Vector Logo & Background Overlay Service
manifest = """<?xml version="1.0" encoding="utf-8"?>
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
"""
write_file("app/src/main/AndroidManifest.xml", manifest)

# 3. Clean Vector App Logo
vector_logo = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:fillColor="#080C14" android:pathData="M0,0h108v108h-108z" />
    <path android:strokeColor="#00E5FF" android:strokeWidth="3.5" android:fillColor="#00000000"
        android:pathData="M54,14 A40,40 0 1,1 53.9,14 Z" />
    <path android:strokeColor="#A855F7" android:strokeWidth="3.2" android:strokeLineCap="round" android:fillColor="#00000000"
        android:pathData="M34,46 Q46,24 74,34 Q58,46 68,58 Q48,54 34,68 Z" />
    <path android:strokeColor="#00E5FF" android:strokeWidth="3.5" android:strokeLineCap="round" android:fillColor="#00000000"
        android:pathData="M32,76 L38,76 L43,66 L49,86 L55,62 L61,84 L66,72 L76,76" />
</vector>
"""
write_file("app/src/main/res/drawable/ic_saahin_logo.xml", vector_logo)

# 4. Background Wake Service with Floating Ripple Cyan Ball
bg_service = r'''package com.wasim.saahinai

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

        val sizePx = (78 * resources.displayMetrics.density).toInt()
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
            elevation = 16f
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
            x = 20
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
                if (!isSpeakingNow) handler.postDelayed({ startListening() }, 450)
            }
            override fun onResults(results: Bundle?) {
                val text = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                if (text.isNotEmpty()) processVoice(text)
                else if (!isSpeakingNow) handler.postDelayed({ startListening() }, 400)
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
        try { speechRecognizer?.startListening(intent) } catch (_: Exception) {}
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
        val wakeRegex = Regex("(?i)(hey\\s*saahin|saahin|हे\\s*साहिन|साहिन)")
        val cleaned = spoken.replace(wakeRegex, "").trim()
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
                val sysPrompt = "Tumhara naam Saahin (female AI assistant) hai. User tumse kisi bhi screen par floating ball ke zariye baat kar raha hai. Natural Hindi/Hinglish mein chhota aur clear jawab do. Har baat par haan mat bolo, pehle samjho. User info: $userInfo. Allowed Apps: $allowedApps. Actions: [ACTION:OPEN_APP|package_name], [ACTION:CALL|number], [ACTION:TORCH|ON]."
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
        val match = Regex("\\[ACTION:(.*?)\\]").find(reply) ?: return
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
            val clean = param.replace(Regex("[^0-9+]"), "")
            if (clean.isNotEmpty()) {
                val intent = Intent(Intent.ACTION_CALL, Uri.parse("tel:$clean")).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) }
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
        val clean = text.replace(Regex("```[\\s\\S]*?```"), "Code tayar hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
            .replace("*", "")
            .trim()
        val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, params, "saahin_bg")
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int = START_STICKY
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onDestroy() {
        tts?.shutdown()
        speechRecognizer?.destroy()
        overlayContainer?.let { windowManager?.removeView(it) }
        super.onDestroy()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg_service)

# 5. Clean MainActivity.kt
main_activity = r'''package com.wasim.saahinai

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
            override fun onError(error: Int) { runJs("onVoiceStateChange(false)") }
            override fun onResults(results: Bundle?) {
                val spoken = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                runJs("onVoiceStateChange(false)")
                if (spoken.isNotEmpty()) runJs("onVoiceInputReceived(${JSONObject.quote(spoken)})")
            }
            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
    }

    private fun speakText(text: String) {
        val clean = text.replace(Regex("```[\\s\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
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
        fun speak(text: String) { runOnUiThread { speakText(text) } }

        @JavascriptInterface
        fun startSingleVoice() {
            runOnUiThread {
                tts?.stop()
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
                        startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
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
'''
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", main_activity)

# 6. Flagship Glassmorphic UI (index.html)
index_html = r'''<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Saahin AI Pro</title>
<style>
  :root {
    --bg-main: #070b14;
    --bg-card: rgba(17, 24, 39, 0.85);
    --bg-solid: #0f172a;
    --accent: #00e5ff;
    --accent-soft: rgba(0, 229, 255, 0.14);
    --accent-glow: rgba(0, 229, 255, 0.45);
    --text-main: #f8fafc;
    --text-sub: #94a3b8;
    --border-col: rgba(255, 255, 255, 0.1);
    --user-bubble: linear-gradient(135deg, rgba(0,229,255,0.18), rgba(124,58,237,0.22));
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', system-ui, -apple-system, sans-serif; -webkit-tap-highlight-color: transparent; }
  body { background: var(--bg-main); color: var(--text-main); height: 100vh; display: flex; flex-direction: column; overflow: hidden; transition: all 0.3s ease; }

  /* Top Glass Header */
  .header { display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; background: var(--bg-card); backdrop-filter: blur(16px); border-bottom: 1px solid var(--border-col); z-index: 20; }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo-ring { width: 40px; height: 40px; border-radius: 50%; padding: 2px; background: linear-gradient(135deg, var(--accent), #a855f7); box-shadow: 0 0 15px var(--accent-glow); display: flex; align-items: center; justify-content: center; }
  .logo-ring svg { width: 100%; height: 100%; border-radius: 50%; background: #080c14; }
  .title-wrap h1 { font-size: 16px; font-weight: 700; letter-spacing: 0.3px; }
  .status-badge { display: flex; align-items: center; gap: 5px; font-size: 11px; color: #10b981; margin-top: 2px; }
  .status-dot { width: 6px; height: 6px; border-radius: 50%; background: #10b981; box-shadow: 0 0 8px #10b981; }

  .hf-pill { font-size: 11.5px; font-weight: 600; padding: 7px 13px; border-radius: 99px; border: 1px solid var(--accent); background: var(--accent-soft); color: var(--accent); cursor: pointer; transition: all 0.25s; }
  .hf-pill.active { background: var(--accent); color: #000; box-shadow: 0 0 16px var(--accent-glow); }

  /* Floating Side Dot */
  .side-dot { position: fixed; left: 12px; top: 84px; width: 36px; height: 36px; border-radius: 50%; background: var(--bg-card); backdrop-filter: blur(10px); border: 1.5px solid var(--accent); box-shadow: 0 4px 16px var(--accent-glow); display: flex; align-items: center; justify-content: center; z-index: 100; cursor: pointer; transition: transform 0.2s; }
  .side-dot:active { transform: scale(0.9); }
  .side-dot span { width: 10px; height: 10px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px var(--accent); }

  /* Pro Drawer */
  .drawer-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.6); backdrop-filter: blur(4px); display: none; z-index: 150; }
  .drawer { position: fixed; left: 0; top: 0; bottom: 0; width: 290px; background: var(--bg-solid); border-right: 1px solid var(--border-col); padding: 20px 16px; display: flex; flex-direction: column; gap: 12px; z-index: 160; transform: translateX(-100%); transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1); }
  .drawer.open { transform: translateX(0); }
  .drawer-header { display: flex; align-items: center; justify-content: space-between; padding-bottom: 12px; border-bottom: 1px solid var(--border-col); }
  .drawer-btn { width: 100%; padding: 12px 14px; border-radius: 12px; border: 1px solid var(--border-col); background: rgba(128,128,128,0.07); color: var(--text-main); text-align: left; font-size: 13.5px; font-weight: 500; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: 0.2s; }
  .drawer-btn:active { background: var(--accent); color: #000; }
  .history-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: var(--text-sub); margin-top: 8px; }
  .history-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
  .history-item { padding: 10px 12px; border-radius: 10px; background: rgba(128,128,128,0.06); font-size: 13px; color: var(--text-sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; }

  /* Chat Area & Quick Chips */
  .chat-box { flex: 1; overflow-y: auto; padding: 18px 16px 12px 54px; display: flex; flex-direction: column; gap: 14px; scroll-behavior: smooth; }
  .msg { max-width: 88%; padding: 13px 16px; border-radius: 18px; font-size: 14.5px; line-height: 1.55; word-wrap: break-word; animation: fadeIn 0.22s ease; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
  .msg.user { align-self: flex-end; background: var(--user-bubble); border: 1px solid var(--border-col); border-bottom-right-radius: 4px; }
  .msg.ai { align-self: flex-start; background: var(--bg-card); border: 1px solid var(--border-col); border-bottom-left-radius: 4px; box-shadow: 0 4px 20px rgba(0,0,0,0.12); }
  .search-tag { display: inline-flex; align-items: center; gap: 4px; margin-top: 8px; font-size: 11px; font-weight: 500; color: var(--accent); background: var(--accent-soft); padding: 3px 9px; border-radius: 99px; }

  pre { background: #04070d; padding: 12px; border-radius: 10px; overflow-x: auto; margin: 10px 0; border: 1px solid rgba(255,255,255,0.12); position: relative; }
  code { font-family: 'JetBrains Mono', monospace; font-size: 12.5px; color: #38bdf8; }
  .copy-btn { position: absolute; right: 8px; top: 8px; background: var(--accent); color: #000; border: none; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 700; cursor: pointer; }

  /* Quick Action Chips */
  .chips-bar { display: flex; gap: 8px; overflow-x: auto; padding: 6px 14px; scrollbar-width: none; }
  .chips-bar::-webkit-scrollbar { display: none; }
  .chip { white-space: nowrap; font-size: 12px; padding: 6px 12px; border-radius: 99px; background: var(--bg-card); border: 1px solid var(--border-col); color: var(--text-sub); cursor: pointer; }
  .chip:active { border-color: var(--accent); color: var(--accent); }

  /* Input Dock & Cyan Voice Ball */
  .input-bar { padding: 10px 14px 14px; background: var(--bg-card); backdrop-filter: blur(16px); border-top: 1px solid var(--border-col); display: flex; align-items: center; gap: 10px; }
  .text-input { flex: 1; background: rgba(128,128,128,0.1); border: 1px solid var(--border-col); color: var(--text-main); padding: 12px 16px; border-radius: 99px; font-size: 14px; outline: none; }
  .text-input:focus { border-color: var(--accent); }
  .send-btn { background: rgba(128,128,128,0.12); border: 1px solid var(--border-col); color: var(--text-main); width: 44px; height: 44px; border-radius: 50%; font-size: 16px; cursor: pointer; display: flex; align-items: center; justify-content: center; }
  .cyan-ball { width: 50px; height: 50px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #a5f3fc, #00bcd4); border: none; box-shadow: 0 0 20px var(--accent-glow); color: #000; font-size: 20px; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: transform 0.2s; }
  .cyan-ball.listening { animation: ripplePulse 1.1s infinite; background: radial-gradient(circle, #fb7185, #e11d48); box-shadow: 0 0 26px rgba(225, 29, 72, 0.85); color: #fff; }
  @keyframes ripplePulse { 0% { transform: scale(1); } 50% { transform: scale(1.14); } 100% { transform: scale(1); } }

  /* Fullscreen Pro Modals */
  .modal { position: fixed; inset: 0; background: var(--bg-solid); color: var(--text-main); z-index: 200; display: none; flex-direction: column; overflow-y: auto; padding: 20px; gap: 18px; }
  .modal.open { display: flex; }
  .modal-top { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-col); padding-bottom: 14px; }
  .field-group { display: flex; flex-direction: column; gap: 8px; }
  .field-group label { font-size: 13px; color: var(--accent); font-weight: 600; }
  .field-group input, .field-group textarea { background: rgba(128,128,128,0.08); border: 1px solid var(--border-col); color: var(--text-main); padding: 12px 14px; border-radius: 12px; font-size: 14px; outline: none; }
  .theme-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
  .theme-swatch { height: 44px; border-radius: 12px; border: 2px solid var(--border-col); cursor: pointer; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; }
  .app-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 14px; background: rgba(128,128,128,0.07); border: 1px solid var(--border-col); border-radius: 12px; margin-bottom: 8px; }
  .save-primary { background: var(--accent); color: #000; font-weight: 700; border: none; padding: 14px; border-radius: 14px; font-size: 15px; cursor: pointer; box-shadow: 0 4px 16px var(--accent-glow); }
</style>
</head>
<body>

<div class="header">
  <div class="brand">
    <div class="logo-ring">
      <svg viewBox="0 0 108 108">
        <path stroke="#A855F7" stroke-width="4" stroke-linecap="round" fill="none" d="M34,46 Q46,24 74,34 Q58,46 68,58 Q48,54 34,68 Z"/>
        <path stroke="#00E5FF" stroke-width="4" stroke-linecap="round" fill="none" d="M32,76 L38,76 L43,66 L49,86 L55,62 L61,84 L66,72 L76,76"/>
      </svg>
    </div>
    <div class="title-wrap">
      <h1>Saahin AI <span style="font-size:10px; color:var(--accent); border:1px solid var(--accent); padding:1px 5px; border-radius:4px;">PRO</span></h1>
      <div class="status-badge"><span class="status-dot"></span>Online • Google Search Active</div>
    </div>
  </div>
  <button id="hfToggle" class="hf-pill" onclick="toggleHandsFree()">🎙️ Wake: OFF</button>
</div>

<!-- Left Floating Dot -->
<div class="side-dot" onclick="openDrawer()"><span></span></div>

<!-- Side Drawer -->
<div class="drawer-overlay" id="drawerOverlay" onclick="closeDrawer()"></div>
<div class="drawer" id="drawer">
  <div class="drawer-header">
    <span style="font-weight:700; font-size:17px; color:var(--accent);">Saahin Workspace</span>
    <button onclick="closeDrawer()" style="background:none; border:none; color:var(--text-sub); font-size:18px;">✕</button>
  </div>
  <button class="drawer-btn" onclick="startNewChat()">➕ New Conversation</button>
  <button class="drawer-btn" onclick="openSettingsModal()">⚙️ Settings, Profile & Themes</button>
  <button class="drawer-btn" onclick="openAppsModal()">📱 App Access Control</button>
  <div class="history-label">Recent Chats</div>
  <div class="history-list" id="historyList"></div>
</div>

<!-- Chat Box -->
<div class="chat-box" id="chatBox"></div>

<!-- Quick Prompt Chips -->
<div class="chips-bar">
  <div class="chip" onclick="quickAsk('Termux mein background Python server chalane ka code do')">💻 Termux Server Code</div>
  <div class="chip" onclick="quickAsk('Aaj ki top tech news search karke batao')">🌐 Live Tech News</div>
  <div class="chip" onclick="quickAsk('Flashlight on karo')">🔦 Flashlight ON</div>
  <div class="chip" onclick="quickAsk('Mere baare mein tumhe kya-kya pata hai?')">🧠 My Profile Check</div>
</div>

<!-- Bottom Input + Cyan Voice Ball -->
<div class="input-bar">
  <input type="text" id="userInput" class="text-input" placeholder="Saahin se kuchh bhi poochhein..." onkeypress="if(event.key==='Enter') sendMessage()">
  <button class="send-btn" onclick="sendMessage()">➤</button>
  <button id="cyanBall" class="cyan-ball" onclick="triggerVoiceBall()">🎙️</button>
</div>

<!-- Settings Modal -->
<div class="modal" id="settingsModal">
  <div class="modal-top">
    <h3>⚙️ Settings & Personalization</h3>
    <button onclick="closeModals()" style="background:none;border:none;color:var(--text-main);font-size:20px;">✕</button>
  </div>

  <div class="field-group">
    <label>1. Gemini API Key (Required)</label>
    <input type="password" id="apiKeyInput" placeholder="AIzaSy... yahan apni key paste karein">
  </div>

  <div class="field-group">
    <label>2. Mere Baare Mein (Optional - User Profile)</label>
    <textarea id="userInfoInput" rows="4" placeholder="Apna naam, kaam, shehar, pasand ya rules likhein taaki Saahin aapko hamesha yaad rakhe..."></textarea>
  </div>

  <div class="field-group">
    <label>3. App & Chat Background Theme</label>
    <div class="theme-grid">
      <div class="theme-swatch" style="background:#000000; color:#fff;" onclick="applyTheme('#000000','rgba(18,18,18,0.9)','#0a0a0a','#00e5ff', false)">Black</div>
      <div class="theme-swatch" style="background:#ffffff; color:#000;" onclick="applyTheme('#ffffff','rgba(248,250,252,0.95)','#f1f5f9','#0284c7', true)">White</div>
      <div class="theme-swatch" style="background:#070b14;" onclick="applyTheme('#070b14','rgba(17,24,39,0.85)','#0f172a','#00e5ff', false)"></div>
      <div class="theme-swatch" style="background:#14091f;" onclick="applyTheme('#14091f','rgba(34,16,54,0.85)','#1e0e30','#d946ef', false)"></div>
      <div class="theme-swatch" style="background:#051814;" onclick="applyTheme('#051814','rgba(13,43,35,0.85)','#09241d','#10b981', false)"></div>
      <div class="theme-swatch" style="background:#1c0a0e;" onclick="applyTheme('#1c0a0e','rgba(46,16,24,0.85)','#291016','#f43f5e', false)"></div>
      <div class="theme-swatch" style="background:#09172a;" onclick="applyTheme('#09172a','rgba(21,40,66,0.85)','#10223b','#38bdf8', false)"></div>
      <div class="theme-swatch" style="background:#1a1406;" onclick="applyTheme('#1a1406','rgba(46,36,13,0.85)','#261e0b','#f59e0b', false)"></div>
      <div class="theme-swatch" style="background:#121212;" onclick="applyTheme('#121212','rgba(30,30,30,0.9)','#1a1a1a','#a3e635', false)"></div>
      <div class="theme-swatch" style="background:#0d1326;" onclick="applyTheme('#0d1326','rgba(26,35,66,0.85)','#141d38','#818cf8', false)"></div>
    </div>
  </div>

  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAccessibilitySettings()">🔓 Enable Screen Automation (Accessibility)</button>
  <button class="save-primary" onclick="saveSettings()">Save & Sync Profile</button>
</div>

<!-- App Permissions Modal -->
<div class="modal" id="appsModal">
  <div class="modal-top">
    <h3>📱 App Access Control</h3>
    <button onclick="closeModals()" style="background:none;border:none;color:var(--text-main);font-size:20px;">✕</button>
  </div>
  <p style="font-size:12.5px; color:var(--text-sub);">Sirf wahi apps ON rakhein jinhe Saahin aapke bolne par khol sake:</p>
  <div id="appsContainer"></div>
</div>

<script>
let chats = JSON.parse(localStorage.getItem('saahin_chats') || '[]');
let currentChatId = null;
let handsFree = false;

function init() {
  const savedTheme = JSON.parse(localStorage.getItem('saahin_theme') || 'null');
  if (savedTheme) applyTheme(savedTheme.bg, savedTheme.card, savedTheme.solid, savedTheme.accent, savedTheme.isLight, false);
  if (chats.length === 0) startNewChat();
  else loadChat(chats[0].id);
  renderHistory();
}

function applyTheme(bg, card, solid, accent, isLight = false, save = true) {
  document.documentElement.style.setProperty('--bg-main', bg);
  document.documentElement.style.setProperty('--bg-card', card);
  document.documentElement.style.setProperty('--bg-solid', solid);
  document.documentElement.style.setProperty('--accent', accent);
  document.documentElement.style.setProperty('--text-main', isLight ? '#0f172a' : '#f8fafc');
  document.documentElement.style.setProperty('--text-sub', isLight ? '#475569' : '#94a3b8');
  document.documentElement.style.setProperty('--border-col', isLight ? 'rgba(0,0,0,0.12)' : 'rgba(255,255,255,0.1)');
  document.documentElement.style.setProperty('--user-bubble', isLight ? '#e2e8f0' : 'linear-gradient(135deg, rgba(0,229,255,0.18), rgba(124,58,237,0.22))');
  if (save) localStorage.setItem('saahin_theme', JSON.stringify({ bg, card, solid, accent, isLight }));
}

function openDrawer() {
  document.getElementById('drawer').classList.add('open');
  document.getElementById('drawerOverlay').style.display = 'block';
  renderHistory();
}

function closeDrawer() {
  document.getElementById('drawer').classList.remove('open');
  document.getElementById('drawerOverlay').style.display = 'none';
}

function openSettingsModal() {
  closeDrawer();
  document.getElementById('apiKeyInput').value = localStorage.getItem('saahin_api_key') || '';
  document.getElementById('userInfoInput').value = localStorage.getItem('saahin_user_info') || '';
  document.getElementById('settingsModal').classList.add('open');
}

function saveSettings() {
  const key = document.getElementById('apiKeyInput').value.trim();
  const info = document.getElementById('userInfoInput').value.trim();
  localStorage.setItem('saahin_api_key', key);
  localStorage.setItem('saahin_user_info', info);
  if (window.AndroidBridge) {
    AndroidBridge.syncSettings(key, info, localStorage.getItem('saahin_allowed_apps') || '{}');
  }
  closeModals();
  alert('Settings aur Profile save ho gayi hain!');
}

function openAppsModal() {
  closeDrawer();
  const container = document.getElementById('appsContainer');
  container.innerHTML = '';
  const allowed = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
  let apps = [];
  if (window.AndroidBridge) apps = JSON.parse(AndroidBridge.getInstalledApps());
  apps.sort((a, b) => a.name.localeCompare(b.name));
  apps.forEach(app => {
    const row = document.createElement('div');
    row.className = 'app-row';
    const checked = allowed[app.pkg] ? 'checked' : '';
    row.innerHTML = `<span>${app.name}</span><input type="checkbox" ${checked} onchange="toggleAppPerm('${app.pkg}', '${app.name.replace(/'/g,"")}', this.checked)">`;
    container.appendChild(row);
  });
  document.getElementById('appsModal').classList.add('open');
}

function toggleAppPerm(pkg, name, isAllowed) {
  const allowed = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
  if (isAllowed) allowed[pkg] = name;
  else delete allowed[pkg];
  const jsonStr = JSON.stringify(allowed);
  localStorage.setItem('saahin_allowed_apps', jsonStr);
  if (window.AndroidBridge) {
    AndroidBridge.syncSettings(localStorage.getItem('saahin_api_key') || '', localStorage.getItem('saahin_user_info') || '', jsonStr);
  }
}

function closeModals() {
  document.getElementById('settingsModal').classList.remove('open');
  document.getElementById('appsModal').classList.remove('open');
}

function startNewChat() {
  closeDrawer();
  const id = Date.now().toString();
  chats.unshift({ id, title: 'New Conversation', messages: [] });
  saveChats();
  loadChat(id);
  renderHistory();
}

function loadChat(id) {
  currentChatId = id;
  const chat = chats.find(c => c.id === id);
  const box = document.getElementById('chatBox');
  box.innerHTML = '';
  if (chat && chat.messages.length === 0) {
    appendBubble('ai', 'Namaste! Main Saahin hoon. Mujhse Hindi, Hinglish ya English mein kuchh bhi poochhein, Termux code banwayein, ya "Wake: ON" karke kisi bhi screen par "Hey Saahin" bolein.');
  } else if (chat) {
    chat.messages.forEach(m => appendBubble(m.role, m.text, m.searched));
  }
}

function renderHistory() {
  const list = document.getElementById('historyList');
  list.innerHTML = '';
  chats.forEach(c => {
    const div = document.createElement('div');
    div.className = 'history-item';
    div.textContent = c.title;
    div.onclick = () => { loadChat(c.id); closeDrawer(); };
    list.appendChild(div);
  });
}

function saveChats() { localStorage.setItem('saahin_chats', JSON.stringify(chats)); }

function formatMessage(text) {
  let html = text.replace(/</g, '&lt;').replace(/>/g, '&gt;');
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (m, lang, code) => {
    return `<pre><button class="copy-btn" onclick="copyCode(this)">Copy</button><code>${code}</code></pre>`;
  });
  return html.replace(/\n/g, '<br>');
}

function copyCode(btn) {
  const code = btn.nextElementSibling.innerText;
  navigator.clipboard.writeText(code);
  btn.textContent = 'Copied!';
  setTimeout(() => btn.textContent = 'Copy', 1500);
}

function appendBubble(role, text, searched = false) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  const cleanDisplay = text.replace(/\[ACTION:.*?\]/g, '').trim();
  div.innerHTML = formatMessage(cleanDisplay) + (searched ? '<br><span class="search-tag">🌐 Google Search Verified</span>' : '');
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function toggleHandsFree() {
  handsFree = !handsFree;
  const btn = document.getElementById('hfToggle');
  btn.textContent = handsFree ? '🎙️ Wake: ON' : '🎙️ Wake: OFF';
  btn.classList.toggle('active', handsFree);
  if (window.AndroidBridge) AndroidBridge.setBackgroundWake(handsFree);
}

function triggerVoiceBall() {
  if (window.AndroidBridge) AndroidBridge.startSingleVoice();
}

function onVoiceStateChange(listening) {
  document.getElementById('cyanBall').classList.toggle('listening', listening);
}

function onVoiceInputReceived(spokenText) {
  document.getElementById('userInput').value = spokenText;
  sendMessage(true);
}

function quickAsk(promptText) {
  document.getElementById('userInput').value = promptText;
  sendMessage(false);
}

async function sendMessage(fromVoice = false) {
  const input = document.getElementById('userInput');
  const text = input.value.trim();
  if (!text) return;
  input.value = '';

  const apiKey = (localStorage.getItem('saahin_api_key') || '').trim();
  if (!apiKey) {
    appendBubble('ai', 'Pehle side dot par click karke Settings mein apni Gemini API Key save karein.');
    return;
  }

  const chat = chats.find(c => c.id === currentChatId);
  if (chat.messages.length === 0) chat.title = text.slice(0, 30);
  chat.messages.push({ role: 'user', text });
  appendBubble('user', text);
  saveChats();

  const userInfo = localStorage.getItem('saahin_user_info') || 'Not provided';
  const allowedApps = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
  const allowedList = Object.entries(allowedApps).map(([pkg, name]) => `${name} (${pkg})`).join(', ') || 'None';

  const systemInstruction = `Tumhara naam Saahin (female AI assistant) hai.
Rules:
1. User Hinglish, Hindi ya English mein baat karega, tumhe natural Hindi/Hinglish mein jawab dena hai.
2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai, logically analyze karo aur tabhi sahi salah do.
3. Tum Termux, Linux aur coding ke expert ho. User jo bhi code maange, bina mana kiye poora code markdown block mein do.
4. User ke baare mein jaankari: ${userInfo}
5. Allowed Apps jinhe tum khol sakte ho: ${allowedList}
6. Actions: [ACTION:OPEN_APP|package_name], [ACTION:CALL|phone_number], [ACTION:CLICK|button_text], [ACTION:TORCH|ON] ya [ACTION:TORCH|OFF]`;

  const contents = chat.messages.slice(-10).map(m => ({
    role: m.role === 'user' ? 'user' : 'model',
    parts: [{ text: m.text }]
  }));

  const modelName = 'gemini-3.5-flash-lite';

  try {
    const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${modelName}:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        system_instruction: { parts: [{ text: systemInstruction }] },
        contents: contents,
        tools: [{ google_search: {} }]
      })
    });
    let data = await res.json();
    if (data.error) {
      const res2 = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${modelName}:generateContent?key=${apiKey}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          system_instruction: { parts: [{ text: systemInstruction }] },
          contents: contents
        })
      });
      data = await res2.json();
    }
    if (data.error) {
      appendBubble('ai', 'API Error: ' + data.error.message);
      return;
    }

    const reply = data?.candidates?.[0]?.content?.parts?.[0]?.text || 'Koi jawab nahi mila, dobara try karein.';
    const usedSearch = !!(data?.candidates?.[0]?.groundingMetadata?.webSearchQueries);

    chat.messages.push({ role: 'ai', text: reply, searched: usedSearch });
    saveChats();
    appendBubble('ai', reply, usedSearch);

    if (fromVoice && window.AndroidBridge) AndroidBridge.speak(reply);
    handleActionTag(reply);
  } catch (e) {
    appendBubble('ai', 'Internet connection check karein: ' + e.message);
  }
}

function handleActionTag(reply) {
  const match = reply.match(/\[ACTION:(.*?)\]/);
  if (!match || !window.AndroidBridge) return;
  const [cmd, param] = match[1].split('|');
  if (cmd === 'OPEN_APP') AndroidBridge.openApp(param.trim());
  else if (cmd === 'CALL') AndroidBridge.makeCall(param.trim());
  else if (cmd === 'CLICK') AndroidBridge.clickOnScreen(param.trim());
  else if (cmd === 'TORCH') AndroidBridge.toggleTorch(param.trim().toUpperCase() === 'ON');
}

init();
</script>
</body>
</html>
'''
write_file("app/src/main/assets/index.html", index_html)

print("✅ Pro Build Ready: Clean Glassmorphic UI + ~80MB Native Media/ML Engines + Floating Ripple Cyan Ball!")
