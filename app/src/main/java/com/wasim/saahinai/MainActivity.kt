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
import java.net.URLEncoder
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : AppCompatActivity(), TextToSpeech.OnInitListener {

    private lateinit var webView: WebView
    private var tts: TextToSpeech? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var safetyRecorderFg: MediaRecorder? = null
    private var isSafetyRecordingFg = false
    private var currentSafetyPath = ""
    private var isMicBusy = false
    private var voicePrintRecorder: MediaRecorder? = null
    private var isRecordingVoicePrint = false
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
                    val galIntent = Intent(Intent.ACTION_GET_CONTENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = "*/*"
                        putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("video/*", "image/*"))
                    }
                    mediaPickerLauncher.launch(galIntent)
                }
                return true
            }

            override fun onPermissionRequest(request: android.webkit.PermissionRequest?) {
                runOnUiThread {
                    request?.grant(request.resources)
                }
            }
        }
        webView.addJavascriptInterface(AndroidBridge(), "AndroidBridge")
        webView.clearCache(true)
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
            SaahinVoiceEngine.applyLocalTts(tts)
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
        SaahinVoiceEngine.applyLocalTts(tts)
        SaahinVoiceEngine.speak(this, tts, clean)
    }

    private fun runJs(script: String) {
        webView.post { webView.evaluateJavascript(script, null) }
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun setVoicePreset(preset: String) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit().putString("voice_preset", preset).apply()
            runOnUiThread { SaahinVoiceEngine.applyLocalTts(tts) }
        }

        @JavascriptInterface
        fun testCurrentVoice() {
            runOnUiThread {
                SaahinVoiceEngine.speak(this@MainActivity, tts, "Meri voice kaisi hai Aasim, Kasai, Iffat, Baban, Aatif, Motaki, Afifaah?", isTest = true)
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
            runOnUiThread { SaahinVoiceEngine.applyLocalTts(tts) }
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
        fun toggleVoicePrintEnrollment(): String {
            return try {
                val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
                if (!isRecordingVoicePrint) {
                    val outFile = File(filesDir, "aasim_voice_print.m4a")
                    voicePrintRecorder = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this@MainActivity) else @Suppress("DEPRECATION") MediaRecorder()).apply {
                        setAudioSource(MediaRecorder.AudioSource.MIC)
                        setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                        setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                        setAudioSamplingRate(44100)
                        setAudioEncodingBitRate(128000)
                        setOutputFile(outFile.absolutePath)
                        prepare()
                        start()
                    }
                    isRecordingVoicePrint = true
                    "RECORDING"
                } else {
                    voicePrintRecorder?.stop()
                    voicePrintRecorder?.release()
                    voicePrintRecorder = null
                    isRecordingVoicePrint = false
                    prefs.edit().putBoolean("voice_lock_enrolled", true).apply()
                    "ENROLLED"
                }
            } catch (e: Exception) {
                isRecordingVoicePrint = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun setVoiceLockEnabled(enabled: Boolean) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit().putBoolean("voice_lock_enabled", enabled).apply()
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
        fun speak(text: String) { runOnUiThread { speakText(text) } }

        @JavascriptInterface
        fun startSingleVoice() {
            runOnUiThread {
                if (ContextCompat.checkSelfPermission(this@MainActivity, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                    ActivityCompat.requestPermissions(this@MainActivity, arrayOf(Manifest.permission.RECORD_AUDIO), 102)
                    Toast.makeText(this@MainActivity, "Mic permission allow karein", Toast.LENGTH_SHORT).show()
                    return@runOnUiThread
                }
                if (isMicBusy) {
                    try { speechRecognizer?.cancel() } catch (_: Exception) {}
                    isMicBusy = false
                    SaahinBackgroundService.isPausedByForeground = false
                    runJs("onVoiceStateChange(false)")
                    return@runOnUiThread
                }
                isMicBusy = true
                SaahinBackgroundService.isPausedByForeground = true
                tts?.stop()
                playWakeSound()
                runJs("onVoiceStateChange(true)")

                try {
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
                    speechRecognizer?.startListening(intent)
                } catch (e: Exception) {
                    isMicBusy = false
                    SaahinBackgroundService.isPausedByForeground = false
                    runJs("onVoiceStateChange(false)")
                    Toast.makeText(this@MainActivity, "Mic error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun setBackgroundWake(enable: Boolean) {
            runOnUiThread {
                if (enable) {
                    if (!Settings.canDrawOverlays(this@MainActivity)) {
                        Toast.makeText(this@MainActivity, "Floating Cyan Ball ke liye 'Appear on top' allow karein", Toast.LENGTH_LONG).show()
                        startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
                        return@runOnUiThread
                    }
                    playWakeSound()
                    val serviceIntent = Intent(this@MainActivity, SaahinBackgroundService::class.java)
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(serviceIntent)
                    else startService(serviceIntent)
                    Toast.makeText(this@MainActivity, "Side Floating Cyan Ball Active!", Toast.LENGTH_SHORT).show()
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
        fun uploadFaceImageNative(base64Data: String): String {
        return try {
            val boundary = "----SaahinBoundary" + System.currentTimeMillis()
            val bytes = android.util.Base64.decode(base64Data, android.util.Base64.DEFAULT)
            val url = java.net.URL("https://litterbox.catbox.moe/resources/internals/api.php")
            val conn = (url.openConnection() as java.net.HttpURLConnection).apply {
                requestMethod = "POST"
                doOutput = true
                connectTimeout = 15000
                readTimeout = 20000
                setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
            }
            java.io.DataOutputStream(conn.outputStream).use { out ->
                out.writeBytes("--$boundary\r\nContent-Disposition: form-data; name=\"reqtype\"\r\n\r\nfileupload\r\n")
                out.writeBytes("--$boundary\r\nContent-Disposition: form-data; name=\"time\"\r\n\r\n1h\r\n")
                out.writeBytes("--$boundary\r\nContent-Disposition: form-data; name=\"fileToUpload\"; filename=\"face.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n")
                out.write(bytes)
                out.writeBytes("\r\n--$boundary--\r\n")
                out.flush()
            }
            val resp = conn.inputStream.bufferedReader().readText().trim()
            if (resp.startsWith("https://")) resp else ""
        } catch (_: Exception) { "" }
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
        fun getSecurityStatusesJson(): String {
            val dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
            val comp = ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
            val antiTheftOn = dpm.isAdminActive(comp)
            val accOn = SaahinAccessibilityService.instance != null
            val enabledListeners = Settings.Secure.getString(contentResolver, "enabled_notification_listeners") ?: ""
            val notifOn = enabledListeners.contains(packageName)
            val obj = JSONObject()
            obj.put("antiTheft", antiTheftOn)
            obj.put("accessibility", accOn)
            obj.put("notification", notifOn)
            return obj.toString()
        }

        @JavascriptInterface
        fun disableAntiTheftAdmin() {
            try {
                val dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
                val comp = ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
                if (dpm.isAdminActive(comp)) {
                    dpm.removeActiveAdmin(comp)
                }
                stopService(Intent(this@MainActivity, SaahinAntiTheftService::class.java))
                runOnUiThread {
                    Toast.makeText(this@MainActivity, "Anti-Theft Protection OFF kar diya gaya hai.", Toast.LENGTH_SHORT).show()
                }
            } catch (e: Exception) {
                runOnUiThread {
                    Toast.makeText(this@MainActivity, "Error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun recordAndCloneVoice(voiceName: String): String {
            return try {
                val outFile = File(cacheDir, "clone_sample.m4a")
                if (!isRecordingVoicePrint) {
                    voicePrintRecorder = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this@MainActivity) else @Suppress("DEPRECATION") MediaRecorder()).apply {
                        setAudioSource(MediaRecorder.AudioSource.MIC)
                        setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                        setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                        setAudioSamplingRate(44100)
                        setAudioEncodingBitRate(128000)
                        setOutputFile(outFile.absolutePath)
                        prepare()
                        start()
                    }
                    isRecordingVoicePrint = true
                    "RECORDING"
                } else {
                    voicePrintRecorder?.stop()
                    voicePrintRecorder?.release()
                    voicePrintRecorder = null
                    isRecordingVoicePrint = false
                    val cleanName = voiceName.trim().ifEmpty { "Cloned Voice" }
                    SaahinVoiceEngine.cloneVoiceOnElevenLabs(this@MainActivity, cleanName, outFile) { ok, res ->
                        runOnUiThread {
                            if (ok) {
                                runJs("onVoiceClonedSuccess(${JSONObject.quote(cleanName)}, ${JSONObject.quote(res)})")
                            } else {
                                runJs("onVoiceClonedError(${JSONObject.quote(res)})")
                            }
                        }
                    }
                    "CLONING"
                }
            } catch (e: Exception) {
                isRecordingVoicePrint = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun syncMyElevenLabsVoices() {
            SaahinVoiceEngine.fetchAvailableVoices(this@MainActivity) { ok, res ->
                runOnUiThread {
                    if (ok) runJs("onElevenVoicesLoaded(${org.json.JSONObject.quote(res)})")
                    else Toast.makeText(this@MainActivity, res, Toast.LENGTH_LONG).show()
                }
            }
        }


        @JavascriptInterface
        fun scheduleTimedDeviceAction(action: String, delaySeconds: Int) {
            runOnUiThread {
                executeDeviceActionNow(action, true)
                Toast.makeText(this@MainActivity, "$action ON — ${delaySeconds}s baad automatic OFF ho jayega", Toast.LENGTH_LONG).show()
                android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                    executeDeviceActionNow(action, false)
                    Toast.makeText(this@MainActivity, "$action timer complete: OFF kar diya gaya", Toast.LENGTH_SHORT).show()
                }, delaySeconds * 1000L)
            }
        }

        private fun executeDeviceActionNow(action: String, turnOn: Boolean) {
            if (action.lowercase().contains("flash") || action.lowercase().contains("torch")) {
                try {
                    val cm = getSystemService(android.content.Context.CAMERA_SERVICE) as android.hardware.camera2.CameraManager
                    val camId = cm.cameraIdList.firstOrNull() ?: return
                    cm.setTorchMode(camId, turnOn)
                } catch (_: Exception) {}
            }
        }

        @JavascriptInterface
        fun launchAnyInstalledApp(appNameQuery: String): Boolean {
            val pm = packageManager
            val packages = pm.getInstalledApplications(0)
            val q = appNameQuery.lowercase().trim()
            for (appInfo in packages) {
                val label = pm.getApplicationLabel(appInfo).toString().lowercase()
                if (label.contains(q) || q.contains(label)) {
                    val launchIntent = pm.getLaunchIntentForPackage(appInfo.packageName)
                    if (launchIntent != null) {
                        launchIntent.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                        startActivity(launchIntent)
                        return true
                    }
                }
            }
            return false
        }

        @JavascriptInterface
        fun performScreenGesture(cmd: String, param: String) {
            val acc = SaahinAccessibilityService.instance
            if (acc == null) {
                runOnUiThread {
                    Toast.makeText(this@MainActivity, "Pehle Settings mein Accessibility Service ON karein", Toast.LENGTH_LONG).show()
                }
                return
            }
            when (cmd) {
                "scroll_up" -> acc.performScroll("up")
                "scroll_down" -> acc.performScroll("down")
                "seek_forward" -> acc.seekVideoSeconds(param.toIntOrNull() ?: 10, true)
                "seek_back" -> acc.seekVideoSeconds(param.toIntOrNull() ?: 10, false)
                "zoom_in" -> acc.performPinchZoom(true)
                "zoom_out" -> acc.performPinchZoom(false)
                "tap_text" -> acc.tapNodeByText(param)
                "tap_xy" -> {
                    val parts = param.split(",")
                    if (parts.size == 2) acc.tapAt(parts[0].toFloatOrNull() ?: 500f, parts[1].toFloatOrNull() ?: 500f)
                }
                "nav" -> acc.performNavAction(param)
                "quality" -> acc.setVideoQuality(param)
            }
        }


        @JavascriptInterface
        fun verifyLiveSpeakerVoice() {
            kotlin.concurrent.thread {
                val sampleRate = 16000
                val bufSize = android.media.AudioRecord.getMinBufferSize(
                    sampleRate,
                    android.media.AudioFormat.CHANNEL_IN_MONO,
                    android.media.AudioFormat.ENCODING_PCM_16BIT
                ).coerceAtLeast(2048)
                var rec: android.media.AudioRecord? = null
                try {
                    rec = android.media.AudioRecord(
                        android.media.MediaRecorder.AudioSource.VOICE_RECOGNITION,
                        sampleRate,
                        android.media.AudioFormat.CHANNEL_IN_MONO,
                        android.media.AudioFormat.ENCODING_PCM_16BIT,
                        bufSize
                    )
                    rec.startRecording()
                    val buf = ShortArray(bufSize / 2)
                    var zcTotal = 0L
                    var rmsTotal = 0.0
                    var frames = 0
                    val end = System.currentTimeMillis() + 3500L
                    while (System.currentTimeMillis() < end) {
                        val r = rec.read(buf, 0, buf.size)
                        if (r > 1) {
                            var sq = 0.0
                            var zc = 0
                            for (i in 1 until r) {
                                sq += buf[i].toDouble() * buf[i].toDouble()
                                if ((buf[i - 1] >= 0 && buf[i] < 0) || (buf[i - 1] < 0 && buf[i] >= 0)) zc++
                            }
                            val rms = kotlin.math.sqrt(sq / r)
                            if (rms > 300.0) {
                                rmsTotal += rms
                                zcTotal += zc
                                frames++
                            }
                        }
                    }
                    try { rec.stop(); rec.release() } catch (_: Exception) {}
                    val prefs = getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                    val enrolled = prefs.getBoolean("voice_bio_enabled", false)
                    if (!enrolled) {
                        runOnUiThread { runJs("onVoiceVerifyResult('NOT_ENROLLED')") }
                    } else if (frames < 4) {
                        runOnUiThread { runJs("onVoiceVerifyResult('NO_SOUND')") }
                    } else {
                        val isAasim = SaahinBiometricGuard.isAasimVoice(
                            this@MainActivity,
                            (zcTotal.toDouble() / frames).toFloat(),
                            (rmsTotal / frames).toFloat()
                        )
                        val res = if (isAasim) "AASIM" else "STRANGER"
                        runOnUiThread { runJs("onVoiceVerifyResult('$res')") }
                    }
                } catch (_: Exception) {
                    try { rec?.release() } catch (_: Exception) {}
                    runOnUiThread { runJs("onVoiceVerifyResult('ERROR')") }
                }
            }
        }

        @JavascriptInterface
        fun openVideoEditorPicker(prompt: String) {
            runOnUiThread {
                getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                    .edit().putString("pending_video_prompt", prompt).apply()
                val intent = android.content.Intent(android.content.Intent.ACTION_GET_CONTENT).apply {
                    type = "video/*"
                    addCategory(android.content.Intent.CATEGORY_OPENABLE)
                }
                startActivityForResult(android.content.Intent.createChooser(intent, "Edit karne ke liye Video chunein"), 9091)
            }
        }

        @JavascriptInterface
        fun enrollAasimVoicePrint() {
            SaahinBiometricGuard.enrollVoicePrint(
                this@MainActivity,
                onProgress = { pct -> runOnUiThread { runJs("onBioEnrollProgress($pct)") } },
                onComplete = { ok, msg -> runOnUiThread { runJs("onBioEnrollDone($ok, ${org.json.JSONObject.quote(msg)})") } }
            )
        }

        @JavascriptInterface
        fun getVideoStudioCredits(): String {
            val c = SaahinVideoStudio.getCredits(this@MainActivity)
            val r = SaahinVideoStudio.getRemainingResetText(this@MainActivity)
            return "$c|$r"
        }


        @JavascriptInterface
        fun openAccessibilitySettings() {
            runOnUiThread {
                try {
                    val intent = android.content.Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
                        addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    startActivity(intent)
                    Toast.makeText(this@MainActivity, "Installed apps mein jaakar Saahin AI ko ON karein", Toast.LENGTH_LONG).show()
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Accessibility error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun openNotificationListenerSettings() {
            runOnUiThread {
                try {
                    val intent = android.content.Intent(android.provider.Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).apply {
                        addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    startActivity(intent)
                    Toast.makeText(this@MainActivity, "Saahin Smart Notification Reader ko Allow karein", Toast.LENGTH_LONG).show()
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Notification settings error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun openAntiTheftAdmin() {
            runOnUiThread {
                try {
                    val comp = android.content.ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
                    val dpm = getSystemService(android.content.Context.DEVICE_POLICY_SERVICE) as android.app.admin.DevicePolicyManager
                    if (!dpm.isAdminActive(comp)) {
                        val intent = android.content.Intent(android.app.admin.DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                            putExtra(android.app.admin.DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp)
                            putExtra(android.app.admin.DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Saahin AI Anti-Theft Protection ke liye Device Admin ON karein.")
                        }
                        startActivity(intent)
                    } else {
                        val prefs = getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                        val cur = prefs.getBoolean("anti_theft_enabled", true)
                        prefs.edit().putBoolean("anti_theft_enabled", !cur).apply()
                        val st = if (!cur) "ON" else "OFF"
                        Toast.makeText(this@MainActivity, "Anti-Theft Protection ab $st hai", Toast.LENGTH_SHORT).show()
                        runJs("if(typeof refreshStatusBadges==='function') refreshStatusBadges();")
                    }
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Anti-Theft error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }
    }
}
