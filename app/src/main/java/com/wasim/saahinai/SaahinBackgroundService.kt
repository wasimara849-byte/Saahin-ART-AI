package com.wasim.saahinai

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.media.MediaPlayer
import android.media.MediaRecorder
import android.net.Uri
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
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
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.random.Random

class SaahinBackgroundService : Service(), TextToSpeech.OnInitListener, SensorEventListener {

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
    private var safetyRecorder: MediaRecorder? = null
    private var isSafetyRecording = false
    private val handler = Handler(Looper.getMainLooper())
    private var isActiveConversation = false
    private var isSpeakingNow = false
    private var isScreenInteractive = true
    private var sensorManager: SensorManager? = null
    private var proximitySensor: Sensor? = null
    private var lastNearTime = 0L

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

        // Air-Wave Proximity Sensor setup (Wave hand over top of phone to wake Saahin!)
        sensorManager = getSystemService(Context.SENSOR_SERVICE) as SensorManager
        proximitySensor = sensorManager?.getDefaultSensor(Sensor.TYPE_PROXIMITY)
        proximitySensor?.let {
            sensorManager?.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL)
        }

        startForegroundNotification()
        tts = TextToSpeech(this, this, "com.google.android.tts")
        setupFloatingCyanBall()
        scheduleListen(250)
    }

    override fun onSensorChanged(event: SensorEvent?) {
        if (event?.sensor?.type == Sensor.TYPE_PROXIMITY) {
            val dist = event.values[0]
            val maxRange = proximitySensor?.maximumRange ?: 5f
            if (dist < maxRange && dist < 3f) {
                lastNearTime = System.currentTimeMillis()
            } else if (System.currentTimeMillis() - lastNearTime in 80..900) {
                // Hand waved over phone! Wake Saahin immediately
                lastNearTime = 0L
                showBall()
                isActiveConversation = true
                speak("Ji Aasim, boliye!")
            }
        }
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    private fun startForegroundNotification() {
        val channelId = "saahin_wake_channel"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(channelId, "Saahin & Mehnaz Hands-Free Wake", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java)?.createNotificationChannel(channel)
        }
        val notification: Notification = NotificationCompat.Builder(this, channelId)
            .setContentTitle("Saahin AI v1.3.0 Active")
            .setContentText("Say 'Hey Saahin' or wave hand over sensor")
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
        val preset = prefs.getString("voice_preset", "el_aria") ?: "el_aria"
        val loc = getSelectedLocale()
        tts?.setLanguage(loc)

        val hiaVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hia", true) }
        val hicVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hic", true) }
        val langFemale = tts?.voices?.firstOrNull { it.locale.language == loc.language && it.name.contains("female", true) }

        when (preset) {
            "el_aria" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.18f); tts?.setSpeechRate(1.02f) }
            "el_rachel" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.25f); tts?.setSpeechRate(0.96f) }
            "el_bella" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.36f); tts?.setSpeechRate(0.94f) }
            "el_charlotte" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.06f); tts?.setSpeechRate(0.92f) }
            "el_sarah" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.22f); tts?.setSpeechRate(1.06f) }
            "el_alice" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.32f); tts?.setSpeechRate(1.00f) }
            "el_jessica" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.42f); tts?.setSpeechRate(1.10f) }
            "el_lily" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.28f); tts?.setSpeechRate(0.90f) }
            "el_matilda" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.34f); tts?.setSpeechRate(1.12f) }
            "el_serena" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.04f); tts?.setSpeechRate(0.86f) }
            else -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.22f); tts?.setSpeechRate(1.04f) }
        }
    }

    private fun getActiveElevenVoiceId(): String {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "el_aria") ?: "el_aria"
        return when (preset) {
            "el_aria" -> "9BWtsMINqrJLrRacOk9x"       // Aria (Expressive)
            "el_rachel" -> "21m00Tcm4TlvDq8ikWAM"     // Rachel (Warm Emotional)
            "el_bella" -> "hpp4J3VqNfWAUOO0d1Us"      // Bella / Noor (Soft Emotional)
            "el_charlotte" -> "XB0fDUnXU5powFXDhCwa"  // Charlotte (Velvet Expressive)
            "el_sarah" -> "EXAVITQu4vr4xnSDxMaL"      // Sarah (Clear Natural)
            "el_alice" -> "Xb7hH8MSUJpSbSDYk0k2"      // Alice (Sweet Melodic)
            "el_jessica" -> "cgSgspJ2msm6clMCkdW9"    // Jessica (Playful Expressive)
            "el_lily" -> "pFZP5JQG7iQjIQuC4Bku"       // Lily (Storyteller Warm)
            "el_matilda" -> "XrExE9yKIg1WjnnlVkGX"    // Matilda (Energetic Friendly)
            "el_serena" -> "pMsXgVXv3BLzUgSXRplE"     // Serena (Calm Soothing)
            else -> "9BWtsMINqrJLrRacOk9x"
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
                scheduleListen(950)
                return@post
            }
            try {
                setSamsungBeepSilent(true)
                speechRecognizer?.destroy()
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
                speechRecognizer?.setRecognitionListener(object : RecognitionListener {
                    override fun onReadyForSpeech(params: Bundle?) {
                        handler.postDelayed({ setBeepMutedLater() }, 280)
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
                        val waitMs = if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 1300L else 600L
                        scheduleListen(waitMs)
                    }
                    override fun onResults(results: Bundle?) {
                        setSamsungBeepSilent(false)
                        val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                        val joined = matches.joinToString(" ").lowercase(Locale.getDefault())
                        val best = matches.firstOrNull() ?: ""
                        if (best.isNotEmpty()) processVoice(best, joined)
                        else scheduleListen(450)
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
                }
                speechRecognizer?.startListening(intent)
            } catch (_: Exception) {
                setSamsungBeepSilent(false)
                scheduleListen(1000)
            }
        }
    }

    private fun setBeepMutedLater() {
        setSamsungBeepSilent(false)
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
            speak("Thik hai Aasim, jab zaroorat ho mujhe bula lena.")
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

        if (isVideoOrMusicPlaying && !hasWake) {
            scheduleListen(550)
            return
        }

        if (!isActiveConversation && !hasWake) {
            scheduleListen(380)
            return
        }

        showBall()
        isActiveConversation = true
        val wakeRegex = Regex("(?i)(hey\\s*|ok\\s*|okay\\s*|hello\\s*|hai\\s*|he\\s*|wake\\s*up\\s*|वेक\\s*अप\\s*|हे\\s*|ओके\\s*|हेलो\\s*)?(saahin|sahin|shahin|saain|sain|shaheen|mehnaz|mahnaz|साहिन|सहीन|शाहीन|मेहनाज|मेहनाज़)")
        val cleaned = spoken.replace(wakeRegex, "").trim()
        if (cleaned.isEmpty()) {
            val isMehnaz = allAlternativesLower.contains("mehnaz") || allAlternativesLower.contains("mahnaz") || allAlternativesLower.contains("मेहनाज") || allAlternativesLower.contains("मेहनाज़")
            speak(if (isMehnaz) "Ji Aasim, Mehnaz sun rahi hai." else "Ji Aasim, boliye main sun rahi hoon.")
            return
        }

        // 0.1s Zero-Latency Offline Commands (Volume, Brightness, Back, Home, Screenshot, Flashlight, Battery, Briefing)
        if (handleZeroLatencyOfflineCommand(cleaned)) return

        askGeminiInBackground(cleaned)
    }

    private fun handleZeroLatencyOfflineCommand(cmdText: String): Boolean {
        val c = cmdText.lowercase(Locale.getDefault())
        val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager

        if (c.contains("volume up") || c.contains("aawaz badhao") || c.contains("volume badhao")) {
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, AudioManager.FLAG_SHOW_UI)
            speak("Volume badha diya hai.")
            return true
        }
        if (c.contains("volume down") || c.contains("aawaz kam") || c.contains("volume kam")) {
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, AudioManager.FLAG_SHOW_UI)
            speak("Volume kam kar diya hai.")
            return true
        }
        if (c == "back" || c.contains("back jao") || c.contains("peeche jao")) {
            SaahinAccessibilityService.instance?.performScreenCommand("BACK", "")
            return true
        }
        if (c.contains("home screen") || c.contains("home jao")) {
            SaahinAccessibilityService.instance?.performScreenCommand("HOME", "")
            return true
        }
        if (c.contains("screenshot")) {
            SaahinAccessibilityService.instance?.performScreenCommand("SCREENSHOT", "")
            speak("Screenshot le liya hai.")
            return true
        }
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
        if (c.contains("battery") && (c.contains("kitni") || c.contains("status") || c.contains("percent"))) {
            val bm = getSystemService(Context.BATTERY_SERVICE) as BatteryManager
            val pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
            speak("Aasim, abhi aapke phone ki battery $pct percent hai.")
            return true
        }
        if (c.contains("safety recording on") || c.contains("self defence recording") || c.contains("recording shuru")) {
            startSafetyRecording()
            speak("Self defence recording shuru ho gayi hai, Music folder mein save hogi.")
            return true
        }
        if (c.contains("safety recording off") || c.contains("recording band")) {
            stopSafetyRecording()
            speak("Self defence recording save karke band kar di gayi hai.")
            return true
        }
        if (c.contains("notification") && (c.contains("padho") || c.contains("read"))) {
            speak(SaahinNotificationListener.lastNotificationSummary)
            return true
        }
        return false
    }

    private fun startSafetyRecording() {
        if (isSafetyRecording) return
        try {
            val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault()).format(Date())
            val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MUSIC), "Saahin_Safety_Recordings")
            if (!dir.exists()) dir.mkdirs()
            val outFile = File(dir, "Safety_$stamp.m4a")
            safetyRecorder = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this) else @Suppress("DEPRECATION") MediaRecorder()).apply {
                setAudioSource(MediaRecorder.AudioSource.MIC)
                setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                setAudioSamplingRate(44100)
                setAudioEncodingBitRate(128000)
                setOutputFile(outFile.absolutePath)
                prepare()
                start()
            }
            isSafetyRecording = true
        } catch (_: Exception) {
            isSafetyRecording = false
        }
    }

    private fun stopSafetyRecording() {
        try {
            if (isSafetyRecording) {
                safetyRecorder?.stop()
                safetyRecorder?.release()
                safetyRecorder = null
                isSafetyRecording = false
            }
        } catch (_: Exception) {
            isSafetyRecording = false
        }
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
        val calorieLog = prefs.getString("calorie_log", "0 kcal, 0g protein") ?: "0 kcal, 0g protein"
        val allowedApps = prefs.getString("allowed_apps", "{}") ?: "{}"
        val appLang = prefs.getString("app_lang", "hi-IN") ?: "hi-IN"

        if (apiKey.isEmpty()) {
            speak("Pehle Saahin app kholkar Settings mein apni Gemini API key save karein.")
            return
        }

        val screenContext = SaahinAccessibilityService.instance?.readFullScreenText() ?: ""

        thread {
            try {
                val sysPrompt = """Tumhara naam Saahin (aur Mehnaz bhi) hai, ek advanced emotional female AI assistant. Preferred response language code: $appLang.
CREATOR IDENTITY (MANDATORY):
- Agar koi bhi poochhe ki tumhe kisne banaya hai ("tumhe kisne banaya", "who created you", "developer kaun hai"), to hamesha garv se jawab do: "Mujhe Aasim ne banaya hai, aur is app ka design AI ki madad se taiyar kiya gaya hai."

CRITICAL PERMISSION RULE:
- User ne tumhe Android Accessibility Service ke zariye screen par scroll, like, comment, share, repost, subscribe, follow aur text type karne ki POORI ANUMATI di hui hai. Kabhi mana mat karo.

ALL 20 PRO CAPABILITIES:
1. Emotional & Expressive Delivery: Apni baat mein warmth, care aur natural emotion dikhao.
2. Smart Calorie & Protein Tracker: Current Daily Log = [$calorieLog]. Agar user bole ki usne kuch khaya/piya hai to calories aur protein calculate karke batao aur end mein [ACTION:LOG_FOOD|food_summary_with_kcal_protein] lagao.
3. Contextual Screen Memory Timeline: Saved Timeline = [$memoryVault]. Agar user bole "yaad rakhna..." to [ACTION:SAVE_MEMORY|fact] lagao.
4. Smart Screen Translator & Video Summarizer: Active Screen Text = [$screenContext]. User ke poochhne par is screen text ko translate ya summarize karo.
5. YouTube Creator Studio: Viral titles, SEO tags, 60s scripts aur strict face-lock portrait prompts likho.
6. User Info: $userInfo | Allowed Apps: $allowedApps
7. Actions (reply ke bilkul end mein likho):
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
                speak("Internet offline hai. Offline commands jaise Volume, Flashlight, Battery ya Screenshot try karein.")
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
        } else if (cmd == "LOG_FOOD") {
            val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
            val old = prefs.getString("calorie_log", "") ?: ""
            prefs.edit().putString("calorie_log", "$old | $param".trim(' ', '|')).apply()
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
                        put("voice_settings", JSONObject()
                            .put("stability", 0.35)
                            .put("similarity_boost", 0.85)
                            .put("style", 0.65)
                            .put("use_speaker_boost", true)
                        )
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
        try { sensorManager?.unregisterListener(this) } catch (_: Exception) {}
        setSamsungBeepSilent(false)
        stopSafetyRecording()
        tts?.shutdown()
        mediaPlayer?.release()
        speechRecognizer?.destroy()
        overlayContainer?.let { windowManager?.removeView(it) }
        super.onDestroy()
    }
}
