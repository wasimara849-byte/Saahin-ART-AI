import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Bump version to 1.9.0
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace("versionCode 19", "versionCode 20").replace('versionName "1.8.0"', 'versionName "1.9.0"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.8.0", "v1.9.0")
    write_file(wf_path, wf)

# 2. SaahinVoiceEngine.kt (Aria Express + 11Labs Rachel + Local Hindi + Real ElevenLabs Voice Cloning)
voice_kt = r'''package com.wasim.saahinai

import android.content.Context
import android.media.MediaPlayer
import android.speech.tts.TextToSpeech
import org.json.JSONObject
import java.io.DataOutputStream
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

object SaahinVoiceEngine {

    private var activePlayer: MediaPlayer? = null

    fun resolveVoiceId(preset: String): String {
        return when {
            preset.startsWith("custom:") -> preset.removePrefix("custom:")
            preset == "el_aria" -> "9BWtsMINqrJLrRacOk9x"   // Aria Express
            preset == "el_rachel" -> "21m00Tcm4TlvDq8ikWAM" // 11Labs Classic
            else -> ""
        }
    }

    fun applyLocalTts(tts: TextToSpeech?) {
        if (tts == null) return
        tts.language = Locale("hi", "IN")
        val voices = try { tts.voices?.toList() ?: emptyList() } catch (_: Exception) { emptyList() }
        voices.firstOrNull { it.name.contains("hi-in-x-hia", true) }?.let { tts.voice = it }
        tts.setPitch(1.16f)
        tts.setSpeechRate(1.00f)
    }

    fun stopSpeaking(tts: TextToSpeech?) {
        try { activePlayer?.stop(); activePlayer?.release(); activePlayer = null } catch (_: Exception) {}
        try { tts?.stop() } catch (_: Exception) {}
    }

    fun cloneVoiceOnElevenLabs(context: Context, voiceName: String, audioFile: File, callback: (Boolean, String) -> Unit) {
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val elKey = prefs.getString("eleven_key", "")?.trim() ?: ""
        if (elKey.isEmpty()) {
            callback(false, "Pehle Settings mein apni ElevenLabs API Key save karein.")
            return
        }
        if (!audioFile.exists() || audioFile.length() < 1000) {
            callback(false, "Voice sample bahut chhota hai, kam se kam 5 second record karein.")
            return
        }

        thread {
            try {
                val boundary = "----SaahinCloneBoundary${System.currentTimeMillis()}"
                val url = URL("https://api.elevenlabs.io/v1/voices/add")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    setRequestProperty("xi-api-key", elKey)
                    setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
                    doOutput = true
                    connectTimeout = 20000
                    readTimeout = 30000
                }

                DataOutputStream(conn.outputStream).use { out ->
                    out.writeBytes("--$boundary\r\n")
                    out.writeBytes("Content-Disposition: form-data; name=\"name\"\r\n\r\n")
                    out.writeBytes("$voiceName\r\n")

                    out.writeBytes("--$boundary\r\n")
                    out.writeBytes("Content-Disposition: form-data; name=\"files\"; filename=\"sample.m4a\"\r\n")
                    out.writeBytes("Content-Type: audio/mp4\r\n\r\n")
                    FileInputStream(audioFile).use { inp -> inp.copyTo(out) }
                    out.writeBytes("\r\n--$boundary--\r\n")
                }

                val code = conn.responseCode
                val respText = (if (code in 200..299) conn.inputStream else conn.errorStream)?.bufferedReader()?.readText() ?: "{}"
                val json = JSONObject(respText)
                if (code in 200..299 && json.has("voice_id")) {
                    val newVoiceId = json.getString("voice_id")
                    callback(true, newVoiceId)
                } else {
                    val err = json.optJSONObject("detail")?.optString("message")
                        ?: json.optString("detail", "ElevenLabs cloning failed (Creator plan ya valid key check karein)")
                    callback(false, err)
                }
            } catch (e: Exception) {
                callback(false, "Network error: ${e.message}")
            }
        }
    }

    fun speak(context: Context, tts: TextToSpeech?, rawText: String, onStart: (() -> Unit)? = null, onDone: (() -> Unit)? = null) {
        val clean = rawText.replace(Regex("```[\\s\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
            .replace("*", "")
            .trim()
        if (clean.isEmpty()) return

        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val elKey = prefs.getString("eleven_key", "")?.trim() ?: ""
        val preset = prefs.getString("voice_preset", "el_aria") ?: "el_aria"
        val voiceId = resolveVoiceId(preset)

        if (preset == "local_hi" || elKey.isEmpty() || voiceId.isEmpty()) {
            applyLocalTts(tts)
            onStart?.invoke()
            tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
            return
        }

        thread {
            try {
                val url = URL("https://api.elevenlabs.io/v1/text-to-speech/$voiceId")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    setRequestProperty("xi-api-key", elKey)
                    setRequestProperty("Content-Type", "application/json")
                    setRequestProperty("Accept", "audio/mpeg")
                    connectTimeout = 12000
                    readTimeout = 20000
                    doOutput = true
                }
                val body = JSONObject().apply {
                    put("text", clean)
                    put("model_id", "eleven_multilingual_v2")
                    put("voice_settings", JSONObject().apply {
                        put("stability", 0.45)
                        put("similarity_boost", 0.82)
                    })
                }
                OutputStreamWriter(conn.outputStream).use { it.write(body.toString()) }

                if (conn.responseCode in 200..299) {
                    val tempMp3 = File(context.cacheDir, "saahin_el_voice.mp3")
                    conn.inputStream.use { inp -> FileOutputStream(tempMp3).use { out -> inp.copyTo(out) } }
                    stopSpeaking(tts)
                    val mp = MediaPlayer().apply {
                        setDataSource(tempMp3.absolutePath)
                        setOnPreparedListener { onStart?.invoke(); start() }
                        setOnCompletionListener { it.release(); activePlayer = null; onDone?.invoke() }
                        prepareAsync()
                    }
                    activePlayer = mp
                } else {
                    applyLocalTts(tts)
                    onStart?.invoke()
                    tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
                }
            } catch (_: Exception) {
                applyLocalTts(tts)
                onStart?.invoke()
                tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
            }
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", voice_kt)

# 3. Update SaahinBackgroundService.kt (gemini-3.5-flash-lite + Hands-Free "Hey Saahin" Wake-Word + Floating Orb)
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

bg = bg.replace("gemini-2.5-flash", "gemini-3.5-flash-lite")
bg = bg.replace("SaahinVoiceEngine.applyFallbackTts(tts)", "SaahinVoiceEngine.applyLocalTts(tts)")

# Enable continuous Hey Saahin wake-word loop when not paused by foreground mic
if "setupFloatingCyanBall()\n    }" in bg:
    bg = bg.replace("setupFloatingCyanBall()\n    }", "setupFloatingCyanBall()\n        handler.postDelayed({ startListeningOnce(directCommandMode = false) }, 600)\n    }")

old_on_res = """                    override fun onResults(results: Bundle?) {
                        isListeningNow = false
                        val best = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                        if (best.isNotEmpty()) {
                            val wakeRegex = Regex("(?i)(hey\\\\s*|ok\\\\s*|hello\\\\s*)?(saahin|sahin|mehnaz)")
                            val cleaned = best.replace(wakeRegex, "").trim().ifEmpty { best }
                            if (!handleZeroLatencyOfflineCommand(cleaned)) {
                                askGeminiInBackground(cleaned)
                            }
                        }
                    }"""

new_on_res = """                    override fun onResults(results: Bundle?) {
                        isListeningNow = false
                        val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                        val joined = matches.joinToString(" ").lowercase(Locale.getDefault())
                        val best = matches.firstOrNull() ?: ""
                        val wakeWords = listOf("hey saahin", "ok saahin", "hello saahin", "saahin", "sahin", "mehnaz", "साहिन", "मेहनाज")
                        val hasWake = wakeWords.any { joined.contains(it) }
                        if (best.isNotEmpty() && (directCommandMode || hasWake)) {
                            val wakeRegex = Regex("(?i)(hey\\\\s*|ok\\\\s*|hello\\\\s*|wake\\\\s*up\\\\s*)?(saahin|sahin|mehnaz|साहिन|मेहनाज)")
                            val cleaned = best.replace(wakeRegex, "").trim()
                            if (cleaned.isEmpty()) {
                                speak("Ji Aasim, boliye!")
                            } else if (!handleZeroLatencyOfflineCommand(cleaned)) {
                                askGeminiInBackground(cleaned)
                            }
                        }
                        if (!isPausedByForeground) {
                            handler.postDelayed({ startListeningOnce(directCommandMode = false) }, 500)
                        }
                    }"""

bg = bg.replace(old_on_res, new_on_res)
bg = bg.replace(
    "override fun onError(error: Int) {\n                        isListeningNow = false\n                    }",
    "override fun onError(error: Int) {\n                        isListeningNow = false\n                        if (!isPausedByForeground) handler.postDelayed({ startListeningOnce(directCommandMode = false) }, 1100)\n                    }"
)
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

# 4. Update MainActivity.kt (Live Permission Statuses + Turn Off Anti-Theft + Clone Voice Recorder & Uploader)
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

ma = ma.replace("SaahinVoiceEngine.applyFallbackTts(tts)", "SaahinVoiceEngine.applyLocalTts(tts)")

extra_bridges = """        @JavascriptInterface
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
        fun openAntiTheftAdmin() {"""

ma = ma.replace("        @JavascriptInterface\n        fun openAntiTheftAdmin() {", extra_bridges)
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

print("Part 1 v1.9.0 Done!")
