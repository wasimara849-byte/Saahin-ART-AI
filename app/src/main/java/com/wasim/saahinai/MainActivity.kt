package com.wasim.saahinai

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
            "el_aria" -> "9BWtsMINqrJLrRacOk9x"
            "el_rachel" -> "21m00Tcm4TlvDq8ikWAM"
            "el_bella" -> "hpp4J3VqNfWAUOO0d1Us"
            "el_charlotte" -> "XB0fDUnXU5powFXDhCwa"
            "el_sarah" -> "EXAVITQu4vr4xnSDxMaL"
            "el_alice" -> "Xb7hH8MSUJpSbSDYk0k2"
            "el_jessica" -> "cgSgspJ2msm6clMCkdW9"
            "el_lily" -> "pFZP5JQG7iQjIQuC4Bku"
            "el_matilda" -> "XrExE9yKIg1WjnnlVkGX"
            "el_serena" -> "pMsXgVXv3BLzUgSXRplE"
            else -> "9BWtsMINqrJLrRacOk9x"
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
                        put("voice_settings", JSONObject().put("stability", 0.35).put("similarity_boost", 0.85).put("style", 0.65).put("use_speaker_boost", true))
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
                speakText("Assalam-o-Alaikum Aasim! Meri nayi emotional voice ab set ho gayi hai. Bataiye aaj main aapki kya madad karun?")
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
