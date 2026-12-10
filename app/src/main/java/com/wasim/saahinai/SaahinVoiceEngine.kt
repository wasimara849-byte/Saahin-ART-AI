package com.wasim.saahinai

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
            preset == "el_tara" -> "TA6LGZpsqStKtSaGiXND"     // Tara
            preset == "el_nishi" -> "7wlfJf72PCt9FjPj0Beg"    // Nishi
            preset == "el_monika" -> "f1abxvIEijusskcPWE5x"   // Monika Sogam
            preset == "el_aria" -> "9BWtsMINqrJLrRacOk9x"     // Aria Express
            preset == "el_rachel" -> "21m00Tcm4TlvDq8ikWAM"   // 11Labs Classic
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
        if (!audioFile.exists() || audioFile.length() < 800) {
            callback(false, "Recording chhoti hai, kam se kam 5 second bolein.")
            return
        }

        thread {
            try {
                val boundary = "----SaahinClone${System.currentTimeMillis()}"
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
                    out.writeBytes("Content-Disposition: form-data; name=\"files\"; filename=\"voice_sample.mp4\"\r\n")
                    out.writeBytes("Content-Type: audio/mp4\r\n\r\n")
                    FileInputStream(audioFile).use { inp -> inp.copyTo(out) }
                    out.writeBytes("\r\n--$boundary--\r\n")
                }

                val code = conn.responseCode
                val respText = (if (code in 200..299) conn.inputStream else conn.errorStream)?.bufferedReader()?.readText() ?: "{}"
                val json = JSONObject(respText)
                if (code in 200..299 && json.has("voice_id")) {
                    callback(true, json.getString("voice_id"))
                } else {
                    val detailObj = json.optJSONObject("detail")
                    val err = detailObj?.optString("message")
                        ?: json.optString("detail", "HTTP $code: ElevenLabs key mein Voices=Write permission aur Starter plan check karein.")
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
        val preset = prefs.getString("voice_preset", "el_tara") ?: "el_tara"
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
                        put("similarity_boost", 0.85)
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
