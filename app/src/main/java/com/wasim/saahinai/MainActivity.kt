package com.wasim.saahinai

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

        val hiaVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hia", true) }
        val hicVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hic", true) }
        val fallbackFemale = tts?.voices?.firstOrNull { it.locale.language == "hi" && it.name.contains("female", true) }

        when (preset) {
            "mehnaz_soft" -> {
                (hicVoice ?: hiaVoice ?: fallbackFemale)?.let { tts?.voice = it }
                tts?.setPitch(1.30f)
                tts?.setSpeechRate(0.95f)
            }
            "aria_expressive" -> {
                (hiaVoice ?: hicVoice ?: fallbackFemale)?.let { tts?.voice = it }
                tts?.setPitch(1.22f)
                tts?.setSpeechRate(1.10f)
            }
            "kavya_sweet" -> {
                (hicVoice ?: hiaVoice ?: fallbackFemale)?.let { tts?.voice = it }
                tts?.setPitch(1.42f)
                tts?.setSpeechRate(1.03f)
            }
            "zoya_calm" -> {
                (hiaVoice ?: hicVoice ?: fallbackFemale)?.let { tts?.voice = it }
                tts?.setPitch(1.08f)
                tts?.setSpeechRate(0.88f)
            }
            else -> {
                (hiaVoice ?: hicVoice ?: fallbackFemale)?.let { tts?.voice = it }
                tts?.setPitch(1.20f)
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
                        val errText = conn.errorStream?.bufferedReader()?.readText() ?: "Key/Quota error"; runOnUiThread { Toast.makeText(this@MainActivity, "ElevenLabs: $errText", Toast.LENGTH_LONG).show(); fallbackSpeak(clean) }
                    }
                } catch (_: Exception) {
                    val errText = conn.errorStream?.bufferedReader()?.readText() ?: "Key/Quota error"; runOnUiThread { Toast.makeText(this@MainActivity, "ElevenLabs: $errText", Toast.LENGTH_LONG).show(); fallbackSpeak(clean) }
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
