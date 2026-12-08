import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update build.gradle version to 1.0.3
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 2', 'versionCode 4').replace('versionCode 3', 'versionCode 4')
gradle = gradle.replace('versionName "1.0.1"', 'versionName "1.0.3"').replace('versionName "1.0.2"', 'versionName "1.0.3"')
write_file("app/build.gradle", gradle)

# 2. Update GitHub release tag to v1.0.3 if workflow exists
wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.0.2", "v1.0.3")
    write_file(wf_path, wf)

# 3. Upgrade SaahinBackgroundService.kt (Multi-Wake: Hey Saahin, OK Saahin, Hello Saahin, Wake up Mehnaz + 6 Female Voices)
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
import android.media.MediaPlayer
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
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.random.Random

class SaahinBackgroundService : Service(), TextToSpeech.OnInitListener {

    companion object {
        var isPausedByForeground = false
    }

    private var windowManager: WindowManager? = null
    private var overlayContainer: FrameLayout? = null
    private var rippleRing: View? = null
    private var coreBall: View? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var mediaPlayer: MediaPlayer? = null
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
            applySelectedFemaleVoice()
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

    private fun applySelectedFemaleVoice() {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "saahin_natural") ?: "saahin_natural"
        tts?.setLanguage(Locale("hi", "IN"))

        val femaleVoices = tts?.voices?.filter { v ->
            v.locale.language == "hi" && (
                v.name.contains("female", true) ||
                v.name.contains("hi-in-x-hia", true) ||
                v.name.contains("hi-in-x-hic", true) ||
                v.name.contains("hi-in-x-hie", true) ||
                v.name.contains("hin-x-end", true)
            )
        } ?: emptyList()

        when (preset) {
            "mehnaz_soft" -> {
                if (femaleVoices.size > 1) tts?.voice = femaleVoices[1]
                else if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.26f)
                tts?.setSpeechRate(0.96f)
            }
            "aria_expressive" -> {
                if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices.last()
                tts?.setPitch(1.18f)
                tts?.setSpeechRate(1.05f)
            }
            "kavya_sweet" -> {
                if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.36f)
                tts?.setSpeechRate(1.02f)
            }
            "zoya_calm" -> {
                if (femaleVoices.size > 1) tts?.voice = femaleVoices[1]
                else if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.06f)
                tts?.setSpeechRate(0.92f)
            }
            else -> {
                if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.18f)
                tts?.setSpeechRate(1.0f)
            }
        }
    }

    private fun getActiveElevenVoiceId(): String {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "saahin_natural") ?: "saahin_natural"
        val customId = prefs.getString("eleven_voice_id", "PStJ2DzQnh8zxG5PDf1s")?.trim() ?: "PStJ2DzQnh8zxG5PDf1s"
        return when (preset) {
            "saahin_natural" -> "PStJ2DzQnh8zxG5PDf1s"
            "mehnaz_soft" -> "9BWtsMINqrJLrRacOk9x"
            "aria_expressive" -> "EXAVITQu4vr4xnSDxMaL"
            "kavya_sweet" -> "21m00Tcm4TlvDq8ikWAM"
            "zoya_calm" -> "Xb7hH8MSUJpSbSDYk0k2"
            else -> if (customId.isNotEmpty()) customId else "PStJ2DzQnh8zxG5PDf1s"
        }
    }

    private fun setupFloatingCyanBall() {
        if (!Settings.canDrawOverlays(this)) return
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager

        overlayContainer = FrameLayout(this).apply {
            visibility = View.GONE
            setOnClickListener {
                tts?.stop()
                mediaPlayer?.stop()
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
            ).apply { shape = GradientDrawable.OVAL }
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
            if (isPausedByForeground || isSpeakingNow) {
                scheduleListen(800)
                return@post
            }
            try {
                speechRecognizer?.destroy()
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
                        val waitMs = if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 1100L else 350L
                        scheduleListen(waitMs)
                    }
                    override fun onResults(results: Bundle?) {
                        val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                        val joined = matches.joinToString(" ").lowercase(Locale.getDefault())
                        val best = matches.firstOrNull() ?: ""
                        if (best.isNotEmpty()) processVoice(best, joined)
                        else scheduleListen(300)
                    }
                    override fun onPartialResults(partialResults: Bundle?) {
                        val partial = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.lowercase(Locale.getDefault()) ?: ""
                        val triggers = listOf("saahin", "sahin", "shahin", "saain", "mehnaz", "mahnaz", "साहिन", "सहीन", "शाहीन", "मेहनाज", "मेहनाज़")
                        if (triggers.any { partial.contains(it) }) showBall()
                    }
                    override fun onEvent(eventType: Int, params: Bundle?) {}
                })

                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
                    putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                    putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 4)
                }
                speechRecognizer?.startListening(intent)
            } catch (_: Exception) {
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

        if (!isActiveConversation && !hasWake) {
            scheduleListen(280)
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
                val sysPrompt = """Tumhara naam Saahin (aur Mehnaz bhi) hai, ek smart female AI assistant. User tumse floating voice ball se baat kar raha hai.
Rules:
1. Natural Hindi/Hinglish mein chhota aur clear jawab do.
2. Har baat par haan mat bolo, pehle samjho.
3. User info: $userInfo
4. Allowed Apps JSON: $allowedApps
5. Actions (reply ke bilkul end mein likho):
   - YouTube par koi video/song chalane ke liye: [ACTION:PLAY_YOUTUBE|search_query]
   - Koi allowed app kholne ke liye: [ACTION:OPEN_APP|package_name]
   - Call karne ke liye: [ACTION:CALL|phone_number]
   - Flashlight ke liye: [ACTION:TORCH|ON] ya [ACTION:TORCH|OFF]"""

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

        if (cmd == "PLAY_YOUTUBE") {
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
        } else if (cmd == "OPEN_APP") {
            packageManager.getLaunchIntentForPackage(param)?.let {
                it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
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
                        put("model_id", "eleven_turbo_v2_5")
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
        applySelectedFemaleVoice()
        val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, params, "saahin_bg")
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int = START_STICKY
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onDestroy() {
        tts?.shutdown()
        mediaPlayer?.release()
        speechRecognizer?.destroy()
        overlayContainer?.let { windowManager?.removeView(it) }
        super.onDestroy()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg_service)

# 4. Upgrade MainActivity.kt (6 Female Voices + Live Voice Test Button + Auto-Sync)
main_activity = r'''package com.wasim.saahinai

import android.Manifest
import android.annotation.SuppressLint
import android.content.ClipData
import android.content.ClipboardManager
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
import android.provider.AlarmClock
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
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
import java.util.Locale
import kotlin.concurrent.thread

class MainActivity : AppCompatActivity(), TextToSpeech.OnInitListener {

    private lateinit var webView: WebView
    private var tts: TextToSpeech? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var mediaPlayer: MediaPlayer? = null
    private var mediaRecorder: MediaRecorder? = null
    private var isRecordingSample = false
    private var isMicBusy = false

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
        webView.webChromeClient = WebChromeClient()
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

    private fun applySelectedFemaleVoice() {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "saahin_natural") ?: "saahin_natural"
        tts?.setLanguage(Locale("hi", "IN"))

        val femaleVoices = tts?.voices?.filter { v ->
            v.locale.language == "hi" && (
                v.name.contains("female", true) ||
                v.name.contains("hi-in-x-hia", true) ||
                v.name.contains("hi-in-x-hic", true) ||
                v.name.contains("hi-in-x-hie", true) ||
                v.name.contains("hin-x-end", true)
            )
        } ?: emptyList()

        when (preset) {
            "mehnaz_soft" -> {
                if (femaleVoices.size > 1) tts?.voice = femaleVoices[1]
                else if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.26f)
                tts?.setSpeechRate(0.96f)
            }
            "aria_expressive" -> {
                if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices.last()
                tts?.setPitch(1.18f)
                tts?.setSpeechRate(1.05f)
            }
            "kavya_sweet" -> {
                if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.36f)
                tts?.setSpeechRate(1.02f)
            }
            "zoya_calm" -> {
                if (femaleVoices.size > 1) tts?.voice = femaleVoices[1]
                else if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.06f)
                tts?.setSpeechRate(0.92f)
            }
            else -> {
                if (femaleVoices.isNotEmpty()) tts?.voice = femaleVoices[0]
                tts?.setPitch(1.18f)
                tts?.setSpeechRate(1.0f)
            }
        }
    }

    private fun getActiveElevenVoiceId(): String {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "saahin_natural") ?: "saahin_natural"
        val customId = prefs.getString("eleven_voice_id", "PStJ2DzQnh8zxG5PDf1s")?.trim() ?: "PStJ2DzQnh8zxG5PDf1s"
        return when (preset) {
            "saahin_natural" -> "PStJ2DzQnh8zxG5PDf1s"
            "mehnaz_soft" -> "9BWtsMINqrJLrRacOk9x"
            "aria_expressive" -> "EXAVITQu4vr4xnSDxMaL"
            "kavya_sweet" -> "21m00Tcm4TlvDq8ikWAM"
            "zoya_calm" -> "Xb7hH8MSUJpSbSDYk0k2"
            else -> if (customId.isNotEmpty()) customId else "PStJ2DzQnh8zxG5PDf1s"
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
                        put("model_id", "eleven_turbo_v2_5")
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
                        runOnUiThread { fallbackSpeak(clean) }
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
        fun syncSettings(apiKey: String, userInfo: String, allowedAppsJson: String, elevenKey: String, elevenVoiceId: String, voicePreset: String) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit()
                .putString("api_key", apiKey)
                .putString("user_info", userInfo)
                .putString("allowed_apps", allowedAppsJson)
                .putString("eleven_key", elevenKey)
                .putString("eleven_voice_id", elevenVoiceId)
                .putString("voice_preset", voicePreset)
                .apply()
        }

        @JavascriptInterface
        fun toggleSampleRecording(): String {
            return try {
                if (!isRecordingSample) {
                    val outFile = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "My_Voice_Clone_Sample.m4a")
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

                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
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
            SaahinAccessibilityService.pendingAutoPlayYouTube = true
            val encoded = URLEncoder.encode(query, "UTF-8")
            val ytIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")).apply {
                setPackage("com.google.android.youtube")
            }
            try { startActivity(ytIntent) }
            catch (_: Exception) {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=$encoded")))
            }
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
        fun openAccessibilitySettings() {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        }
    }

    override fun onDestroy() {
        tts?.shutdown()
        mediaPlayer?.release()
        mediaRecorder?.release()
        speechRecognizer?.destroy()
        super.onDestroy()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", main_activity)

# 5. Ultra-Clean Zero-Emoji Vector UI + Auto-Expanding Multi-Line Textarea + 6 Female Voices
index_html = r'''<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Saahin AI v1.0.3</title>
<style>
  :root {
    --bg-main: #070b14;
    --bg-card: rgba(17, 24, 39, 0.88);
    --bg-solid: #0f172a;
    --accent: #00e5ff;
    --accent-soft: rgba(0, 229, 255, 0.14);
    --accent-glow: rgba(0, 229, 255, 0.45);
    --text-main: #f8fafc;
    --text-sub: #94a3b8;
    --border-col: rgba(255, 255, 255, 0.11);
    --user-bubble: linear-gradient(135deg, rgba(0,229,255,0.18), rgba(124,58,237,0.22));
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', system-ui, -apple-system, sans-serif; -webkit-tap-highlight-color: transparent; }
  body { background: var(--bg-main); color: var(--text-main); height: 100vh; display: flex; flex-direction: column; overflow: hidden; transition: background 0.3s, color 0.3s; }
  svg.ico { width: 17px; height: 17px; stroke: currentColor; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0; }

  /* Header */
  .header { display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; background: var(--bg-card); backdrop-filter: blur(16px); border-bottom: 1px solid var(--border-col); z-index: 20; }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo-ring { width: 40px; height: 40px; border-radius: 50%; padding: 2px; background: linear-gradient(135deg, var(--accent), #a855f7); box-shadow: 0 0 15px var(--accent-glow); display: flex; align-items: center; justify-content: center; }
  .logo-ring svg { width: 100%; height: 100%; border-radius: 50%; background: #080c14; }
  .title-wrap h1 { font-size: 16px; font-weight: 700; letter-spacing: 0.3px; display: flex; align-items: center; gap: 6px; }
  .ver-tag { font-size: 10px; color: var(--accent); border: 1px solid var(--accent); padding: 1px 6px; border-radius: 4px; font-weight: 600; }
  .status-badge { display: flex; align-items: center; gap: 6px; font-size: 11px; color: #10b981; margin-top: 2px; }
  .status-dot { width: 6px; height: 6px; border-radius: 50%; background: #10b981; box-shadow: 0 0 8px #10b981; }

  .hf-pill { display: inline-flex; align-items: center; gap: 6px; font-size: 11.5px; font-weight: 600; padding: 7px 13px; border-radius: 99px; border: 1px solid var(--accent); background: var(--accent-soft); color: var(--accent); cursor: pointer; transition: all 0.25s; }
  .hf-pill.active { background: var(--accent); color: #000; box-shadow: 0 0 16px var(--accent-glow); }

  /* Left Floating Dot */
  .side-dot { position: fixed; left: 12px; top: 84px; width: 36px; height: 36px; border-radius: 50%; background: var(--bg-card); backdrop-filter: blur(10px); border: 1.5px solid var(--accent); box-shadow: 0 4px 16px var(--accent-glow); display: flex; align-items: center; justify-content: center; z-index: 100; cursor: pointer; }
  .side-dot span { width: 10px; height: 10px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px var(--accent); }

  /* Drawer */
  .drawer-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.62); backdrop-filter: blur(4px); display: none; z-index: 150; }
  .drawer { position: fixed; left: 0; top: 0; bottom: 0; width: 290px; background: var(--bg-solid); border-right: 1px solid var(--border-col); padding: 20px 16px; display: flex; flex-direction: column; gap: 12px; z-index: 160; transform: translateX(-100%); transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1); }
  .drawer.open { transform: translateX(0); }
  .drawer-header { display: flex; align-items: center; justify-content: space-between; padding-bottom: 12px; border-bottom: 1px solid var(--border-col); }
  .drawer-btn { width: 100%; padding: 12px 14px; border-radius: 12px; border: 1px solid var(--border-col); background: rgba(128,128,128,0.07); color: var(--text-main); text-align: left; font-size: 13.5px; font-weight: 500; cursor: pointer; display: flex; align-items: center; gap: 10px; }
  .drawer-btn:active { background: var(--accent); color: #000; }
  .history-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: var(--text-sub); margin-top: 8px; }
  .history-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
  .history-item { padding: 10px 12px; border-radius: 10px; background: rgba(128,128,128,0.06); font-size: 13px; color: var(--text-sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; }

  /* Chat Area */
  .chat-box { flex: 1; overflow-y: auto; padding: 18px 16px 12px 54px; display: flex; flex-direction: column; gap: 14px; scroll-behavior: smooth; }
  .msg { max-width: 88%; padding: 13px 16px; border-radius: 18px; font-size: 14.5px; line-height: 1.55; word-wrap: break-word; white-space: pre-wrap; }
  .msg.user { align-self: flex-end; background: var(--user-bubble); border: 1px solid var(--border-col); border-bottom-right-radius: 4px; }
  .msg.ai { align-self: flex-start; background: var(--bg-card); border: 1px solid var(--border-col); border-bottom-left-radius: 4px; }
  .search-tag { display: inline-flex; align-items: center; gap: 5px; margin-top: 8px; font-size: 11px; font-weight: 500; color: var(--accent); background: var(--accent-soft); padding: 3px 9px; border-radius: 99px; }

  pre { background: #04070d; padding: 12px; border-radius: 10px; overflow-x: auto; margin: 10px 0; border: 1px solid rgba(255,255,255,0.12); position: relative; white-space: pre; }
  code { font-family: 'JetBrains Mono', monospace; font-size: 12.5px; color: #38bdf8; }
  .copy-btn { position: absolute; right: 8px; top: 8px; background: var(--accent); color: #000; border: none; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 700; cursor: pointer; }

  /* Quick Chips */
  .chips-bar { display: flex; gap: 8px; overflow-x: auto; padding: 6px 14px; scrollbar-width: none; }
  .chips-bar::-webkit-scrollbar { display: none; }
  .chip { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; font-size: 12px; padding: 6px 12px; border-radius: 99px; background: var(--bg-card); border: 1px solid var(--border-col); color: var(--text-sub); cursor: pointer; }
  .chip:active { border-color: var(--accent); color: var(--accent); }

  /* Multi-Line Input Dock + Spaced Cyan Voice Ball */
  .input-bar { padding: 10px 14px 16px; background: var(--bg-card); backdrop-filter: blur(16px); border-top: 1px solid var(--border-col); display: flex; align-items: flex-end; gap: 20px; }
  .input-pill { flex: 1; display: flex; align-items: flex-end; background: rgba(128,128,128,0.1); border: 1px solid var(--border-col); border-radius: 22px; padding: 6px 8px 6px 14px; gap: 8px; }
  .input-pill:focus-within { border-color: var(--accent); }
  .text-input { flex: 1; background: transparent; border: none; color: var(--text-main); padding: 6px 2px; font-size: 14px; line-height: 1.4; outline: none; resize: none; max-height: 120px; overflow-y: auto; }
  .send-btn { background: var(--accent); border: none; color: #000; width: 34px; height: 34px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .cyan-ball { width: 50px; height: 50px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #a5f3fc, #00bcd4); border: none; box-shadow: 0 0 20px var(--accent-glow); color: #000; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: transform 0.2s; }
  .cyan-ball.listening { animation: ripplePulse 1.1s infinite; background: radial-gradient(circle, #fb7185, #e11d48); box-shadow: 0 0 26px rgba(225, 29, 72, 0.85); color: #fff; }
  @keyframes ripplePulse { 0% { transform: scale(1); } 50% { transform: scale(1.14); } 100% { transform: scale(1); } }

  /* Modals */
  .modal { position: fixed; inset: 0; background: var(--bg-solid); color: var(--text-main); z-index: 200; display: none; flex-direction: column; overflow-y: auto; padding: 20px; gap: 18px; }
  .modal.open { display: flex; }
  .modal-top { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-col); padding-bottom: 14px; }
  .field-group { display: flex; flex-direction: column; gap: 8px; }
  .field-group label { font-size: 13px; color: var(--accent); font-weight: 600; }
  .field-group input, .field-group textarea, .field-group select { background: rgba(128,128,128,0.08); border: 1px solid var(--border-col); color: var(--text-main); padding: 12px 14px; border-radius: 12px; font-size: 14px; outline: none; }
  .voice-row { display: flex; gap: 8px; }
  .voice-row select { flex: 1; }
  .test-voice-btn { padding: 0 16px; border-radius: 12px; border: 1px solid var(--accent); background: var(--accent-soft); color: var(--accent); font-weight: 600; font-size: 13px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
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
      <h1>Saahin AI <span class="ver-tag">v1.0.3</span></h1>
      <div class="status-badge"><span class="status-dot"></span>Online • Search &amp; Wake Ready</div>
    </div>
  </div>
  <button id="hfToggle" class="hf-pill" onclick="toggleHandsFree()">
    <svg class="ico" viewBox="0 0 24 24"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>
    <span id="hfLabel">Wake: OFF</span>
  </button>
</div>

<!-- Left Floating Dot -->
<div class="side-dot" onclick="openDrawer()"><span></span></div>

<!-- Side Drawer -->
<div class="drawer-overlay" id="drawerOverlay" onclick="closeDrawer()"></div>
<div class="drawer" id="drawer">
  <div class="drawer-header">
    <span style="font-weight:700; font-size:17px; color:var(--accent);">Saahin Workspace</span>
    <button onclick="closeDrawer()" style="background:none; border:none; color:var(--text-sub); cursor:pointer;">
      <svg class="ico" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
  </div>
  <button class="drawer-btn" onclick="startNewChat()">
    <svg class="ico" viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
    New Conversation
  </button>
  <button class="drawer-btn" onclick="openSettingsModal()">
    <svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
    Settings, Voices &amp; Themes
  </button>
  <button class="drawer-btn" onclick="openAppsModal()">
    <svg class="ico" viewBox="0 0 24 24"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>
    App Access Control
  </button>
  <div class="history-label">Recent Chats</div>
  <div class="history-list" id="historyList"></div>
</div>

<!-- Chat Box -->
<div class="chat-box" id="chatBox"></div>

<!-- Quick Prompt Chips (Clean Vector Icons) -->
<div class="chips-bar">
  <div class="chip" onclick="quickAsk('YouTube open karke Techno Gamerz ki latest video play karo')">
    <svg class="ico" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg> Play YouTube Video
  </div>
  <div class="chip" onclick="quickAsk('Termux mein background server chalane ka code do')">
    <svg class="ico" viewBox="0 0 24 24"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg> Termux Code
  </div>
  <div class="chip" onclick="if(window.AndroidBridge) AndroidBridge.openSystemPanel('WIFI')">
    <svg class="ico" viewBox="0 0 24 24"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg> Wi-Fi Panel
  </div>
  <div class="chip" onclick="quickAsk('Flashlight on karo')">
    <svg class="ico" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg> Flashlight ON
  </div>
</div>

<!-- Multi-line Input Dock + Spaced Cyan Voice Ball -->
<div class="input-bar">
  <div class="input-pill">
    <textarea id="userInput" class="text-input" rows="1" placeholder="Saahin se poochhein..." oninput="autoResizeInput(this)" onkeydown="handleInputKey(event)"></textarea>
    <button class="send-btn" onclick="sendMessage()" title="Send">
      <svg class="ico" viewBox="0 0 24 24"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
    </button>
  </div>
  <button id="cyanBall" class="cyan-ball" onclick="triggerVoiceBall()" title="Voice Input">
    <svg class="ico" style="width:22px;height:22px;" viewBox="0 0 24 24"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>
  </button>
</div>

<!-- Settings Modal -->
<div class="modal" id="settingsModal">
  <div class="modal-top">
    <h3>Settings &amp; Voice Studio</h3>
    <button onclick="closeModals()" style="background:none;border:none;color:var(--text-main);cursor:pointer;">
      <svg class="ico" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
  </div>

  <div class="field-group">
    <label>1. Gemini API Key (Required)</label>
    <input type="password" id="apiKeyInput" placeholder="AIzaSy... yahan apni key paste karein">
  </div>

  <div class="field-group">
    <label>2. Mere Baare Mein (User Profile)</label>
    <textarea id="userInfoInput" rows="3" placeholder="Apna naam, pasand ya instructions likhein..."></textarea>
  </div>

  <div class="field-group">
    <label>3. Select AI Female Voice (6 Voices)</label>
    <div class="voice-row">
      <select id="voicePresetSelect" onchange="onVoicePresetChange(this.value)">
        <option value="saahin_natural">1. Saahin Natural (Warm Female)</option>
        <option value="mehnaz_soft">2. Mehnaz Soft (Melodic Female)</option>
        <option value="aria_expressive">3. Aria Expressive (Clear Female)</option>
        <option value="kavya_sweet">4. Kavya Sweet (High Pitch Female)</option>
        <option value="zoya_calm">5. Zoya Calm (Deep Smooth Female)</option>
        <option value="custom_eleven">6. Custom Cloned Voice ID</option>
      </select>
      <button type="button" class="test-voice-btn" onclick="testSelectedVoice()">
        <svg class="ico" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg> Test
      </button>
    </div>
    <input type="password" id="elevenKeyInput" placeholder="ElevenLabs API Key (Optional - sk_...)">
    <input type="text" id="elevenVoiceIdInput" value="PStJ2DzQnh8zxG5PDf1s" placeholder="Custom Voice ID">
    <button type="button" id="recSampleBtn" class="drawer-btn" onclick="recordVoiceSample()">
      <svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="6"/></svg>
      <span id="recSampleLabel">Record 30s Voice Sample (Downloads)</span>
    </button>
  </div>

  <div class="field-group">
    <label>4. App &amp; Chat Background Theme</label>
    <div class="theme-grid">
      <div class="theme-swatch" style="background:#000000; color:#fff;" onclick="applyTheme('#000000','rgba(18,18,18,0.92)','#0a0a0a','#00e5ff', false)">Black</div>
      <div class="theme-swatch" style="background:#ffffff; color:#000;" onclick="applyTheme('#ffffff','rgba(248,250,252,0.95)','#f1f5f9','#0284c7', true)">White</div>
      <div class="theme-swatch" style="background:#070b14;" onclick="applyTheme('#070b14','rgba(17,24,39,0.88)','#0f172a','#00e5ff', false)"></div>
      <div class="theme-swatch" style="background:#14091f;" onclick="applyTheme('#14091f','rgba(34,16,54,0.88)','#1e0e30','#d946ef', false)"></div>
      <div class="theme-swatch" style="background:#051814;" onclick="applyTheme('#051814','rgba(13,43,35,0.88)','#09241d','#10b981', false)"></div>
      <div class="theme-swatch" style="background:#1c0a0e;" onclick="applyTheme('#1c0a0e','rgba(46,16,24,0.88)','#291016','#f43f5e', false)"></div>
      <div class="theme-swatch" style="background:#09172a;" onclick="applyTheme('#09172a','rgba(21,40,66,0.88)','#10223b','#38bdf8', false)"></div>
      <div class="theme-swatch" style="background:#1a1406;" onclick="applyTheme('#1a1406','rgba(46,36,13,0.88)','#261e0b','#f59e0b', false)"></div>
      <div class="theme-swatch" style="background:#121212;" onclick="applyTheme('#121212','rgba(30,30,30,0.92)','#1a1a1a','#a3e635', false)"></div>
      <div class="theme-swatch" style="background:#0d1326;" onclick="applyTheme('#0d1326','rgba(26,35,66,0.88)','#141d38','#818cf8', false)"></div>
    </div>
  </div>

  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAccessibilitySettings()">
    <svg class="ico" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
    Enable Screen Automation (Accessibility)
  </button>
  <button class="save-primary" onclick="saveSettings()">Save &amp; Sync All Settings</button>
</div>

<!-- App Permissions Modal -->
<div class="modal" id="appsModal">
  <div class="modal-top">
    <h3>App Access Control</h3>
    <button onclick="closeModals()" style="background:none;border:none;color:var(--text-main);cursor:pointer;">
      <svg class="ico" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
  </div>
  <p style="font-size:12.5px; color:var(--text-sub);">Sirf wahi apps ON rakhein jinhe Saahin aapke bolne par khol sake:</p>
  <div id="appsContainer"></div>
</div>

<script>
let chats = JSON.parse(localStorage.getItem('saahin_chats') || '[]');
let currentChatId = null;
let handsFree = false;

function syncAllToAndroid() {
  if (window.AndroidBridge && AndroidBridge.syncSettings) {
    AndroidBridge.syncSettings(
      (localStorage.getItem('saahin_api_key') || '').trim(),
      (localStorage.getItem('saahin_user_info') || '').trim(),
      localStorage.getItem('saahin_allowed_apps') || '{}',
      (localStorage.getItem('saahin_eleven_key') || '').trim(),
      (localStorage.getItem('saahin_eleven_voice_id') || 'PStJ2DzQnh8zxG5PDf1s').trim(),
      localStorage.getItem('saahin_voice_preset') || 'saahin_natural'
    );
  }
}

function init() {
  syncAllToAndroid();
  const savedTheme = JSON.parse(localStorage.getItem('saahin_theme') || 'null');
  if (savedTheme) applyTheme(savedTheme.bg, savedTheme.card, savedTheme.solid, savedTheme.accent, savedTheme.isLight, false);
  if (chats.length === 0) startNewChat();
  else loadChat(chats[0].id);
  renderHistory();
}

function autoResizeInput(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

function handleInputKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage(false);
  }
}

function applyTheme(bg, card, solid, accent, isLight = false, save = true) {
  document.documentElement.style.setProperty('--bg-main', bg);
  document.documentElement.style.setProperty('--bg-card', card);
  document.documentElement.style.setProperty('--bg-solid', solid);
  document.documentElement.style.setProperty('--accent', accent);
  document.documentElement.style.setProperty('--text-main', isLight ? '#0f172a' : '#f8fafc');
  document.documentElement.style.setProperty('--text-sub', isLight ? '#475569' : '#94a3b8');
  document.documentElement.style.setProperty('--border-col', isLight ? 'rgba(0,0,0,0.12)' : 'rgba(255,255,255,0.11)');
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
  document.getElementById('elevenKeyInput').value = localStorage.getItem('saahin_eleven_key') || '';
  document.getElementById('elevenVoiceIdInput').value = localStorage.getItem('saahin_eleven_voice_id') || 'PStJ2DzQnh8zxG5PDf1s';
  document.getElementById('voicePresetSelect').value = localStorage.getItem('saahin_voice_preset') || 'saahin_natural';
  document.getElementById('settingsModal').classList.add('open');
}

function onVoicePresetChange(val) {
  localStorage.setItem('saahin_voice_preset', val);
  if (window.AndroidBridge) AndroidBridge.setVoicePreset(val);
}

function testSelectedVoice() {
  syncAllToAndroid();
  if (window.AndroidBridge) AndroidBridge.testCurrentVoice();
}

function recordVoiceSample() {
  if (!window.AndroidBridge) return;
  const res = AndroidBridge.toggleSampleRecording();
  const btn = document.getElementById('recSampleBtn');
  const lbl = document.getElementById('recSampleLabel');
  if (res === 'RECORDING') {
    lbl.textContent = 'Recording... Stop karne ke liye tap karein';
    btn.style.borderColor = '#f43f5e';
    btn.style.color = '#f43f5e';
  } else if (res === 'SAVED') {
    lbl.textContent = 'Saved: Downloads/My_Voice_Clone_Sample.m4a';
    btn.style.borderColor = '#10b981';
    btn.style.color = '#10b981';
  } else {
    alert(res);
  }
}

function saveSettings() {
  localStorage.setItem('saahin_api_key', document.getElementById('apiKeyInput').value.trim());
  localStorage.setItem('saahin_user_info', document.getElementById('userInfoInput').value.trim());
  localStorage.setItem('saahin_eleven_key', document.getElementById('elevenKeyInput').value.trim());
  localStorage.setItem('saahin_eleven_voice_id', document.getElementById('elevenVoiceIdInput').value.trim());
  localStorage.setItem('saahin_voice_preset', document.getElementById('voicePresetSelect').value);
  syncAllToAndroid();
  closeModals();
  alert('Settings, Voice aur Profile save ho gaye hain!');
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
  localStorage.setItem('saahin_allowed_apps', JSON.stringify(allowed));
  syncAllToAndroid();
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
    appendBubble('ai', 'Namaste! Main Saahin hoon. Wake ON karke aap mujhe "Hey Saahin", "OK Saahin", "Hello Saahin" ya "Wake up Mehnaz" bolkar kisi bhi screen se bula sakte hain.');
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
    return `<pre><button class="copy-btn" style="right:68px;" onclick="runTermuxCode(this)">Termux</button><button class="copy-btn" onclick="copyCode(this)">Copy</button><code>${code}</code></pre>`;
  });
  return html;
}

function runTermuxCode(btn) {
  const code = btn.parentElement.querySelector('code').innerText;
  if (window.AndroidBridge) AndroidBridge.runInTermux(code);
}

function copyCode(btn) {
  const code = btn.nextElementSibling.innerText;
  navigator.clipboard.writeText(code);
  btn.textContent = 'Copied';
  setTimeout(() => btn.textContent = 'Copy', 1500);
}

function appendBubble(role, text, searched = false) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  const cleanDisplay = text.replace(/\[ACTION:.*?\]/g, '').trim();
  const searchBadge = searched ? '<div class="search-tag"><svg class="ico" style="width:12px;height:12px;" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg> Google Search Verified</div>' : '';
  div.innerHTML = formatMessage(cleanDisplay) + searchBadge;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function toggleHandsFree() {
  handsFree = !handsFree;
  const btn = document.getElementById('hfToggle');
  document.getElementById('hfLabel').textContent = handsFree ? 'Wake: ON' : 'Wake: OFF';
  btn.classList.toggle('active', handsFree);
  syncAllToAndroid();
  if (window.AndroidBridge) AndroidBridge.setBackgroundWake(handsFree);
}

function triggerVoiceBall() {
  if (window.AndroidBridge) AndroidBridge.startSingleVoice();
}

function onVoiceStateChange(listening) {
  document.getElementById('cyanBall').classList.toggle('listening', listening);
}

function onVoiceInputReceived(spokenText) {
  const el = document.getElementById('userInput');
  el.value = spokenText;
  autoResizeInput(el);
  sendMessage(true);
}

function quickAsk(promptText) {
  const el = document.getElementById('userInput');
  el.value = promptText;
  autoResizeInput(el);
  sendMessage(false);
}

async function sendMessage(fromVoice = false) {
  const input = document.getElementById('userInput');
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  input.style.height = 'auto';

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

  const systemInstruction = `Tumhara naam Saahin (aur Mehnaz bhi) hai, ek intelligent female AI assistant.
Rules:
1. User Hinglish, Hindi ya English mein baat karega, tumhe natural Hindi/Hinglish mein jawab dena hai.
2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai, logically analyze karo aur tabhi sahi salah do.
3. Tum Termux, Linux aur coding ke expert ho. User jo bhi code maange, bina mana kiye poora code markdown block mein do.
4. User ke baare mein jaankari: ${userInfo}
5. Allowed Apps jinhe tum khol sakte ho: ${allowedList}
6. Actions: [ACTION:PLAY_YOUTUBE|search_query], [ACTION:OPEN_APP|package_name], [ACTION:CALL|phone_number], [ACTION:CLICK|button_text], [ACTION:TORCH|ON] ya [ACTION:TORCH|OFF]`;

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
  if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param.trim());
  else if (cmd === 'OPEN_APP') AndroidBridge.openApp(param.trim());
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

print("✅ Saahin AI v1.0.3 Ready: Clean SVG Icons, 6 Female Voices + Test Button, Multi-Line Chat Input, & Hey/OK/Hello Saahin + Wake up Mehnaz!")
