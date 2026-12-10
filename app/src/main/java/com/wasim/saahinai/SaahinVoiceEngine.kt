package com.wasim.saahinai

import android.content.Context
import android.media.MediaPlayer
import android.speech.tts.TextToSpeech
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

object SaahinVoiceEngine {

    private var activePlayer: MediaPlayer? = null

    fun resolveVoiceId(preset: String): String {
        return when (preset) {
            "el_rachel" -> "21m00Tcm4TlvDq8ikWAM"    // Old 1: Rachel
            "el_bella" -> "EXAVITQu4vr4xnSDxMaL"     // Old 2: Bella
            "el_aria" -> "9BWtsMINqrJLrRacOk9x"      // New 1: Aria
            "el_charlotte" -> "XB0fDUnXU5powFXDhCwa" // New 2: Charlotte
            else -> "21m00Tcm4TlvDq8ikWAM"
        }
    }

    fun applyFallbackTts(tts: TextToSpeech?) {
        if (tts == null) return
        tts.language = Locale("hi", "IN")
        val voices = try { tts.voices?.toList() ?: emptyList() } catch (_: Exception) { emptyList() }
        voices.firstOrNull { it.name.contains("hi-in-x-hia", true) }?.let { tts.voice = it }
        tts.setPitch(1.15f)
        tts.setSpeechRate(1.0f)
    }

    fun stopSpeaking(tts: TextToSpeech?) {
        try { activePlayer?.stop(); activePlayer?.release(); activePlayer = null } catch (_: Exception) {}
        try { tts?.stop() } catch (_: Exception) {}
    }

    fun speak(context: Context, tts: TextToSpeech?, rawText: String, onStart: (() -> Unit)? = null, onDone: (() -> Unit)? = null) {
        val clean = rawText.replace(Regex("```[\\s\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
            .replace("*", "")
            .trim()
        if (clean.isEmpty()) return

        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val elKey = prefs.getString("eleven_key", "")?.trim() ?: ""
        val preset = prefs.getString("voice_preset", "el_rachel") ?: "el_rachel"
        val voiceId = resolveVoiceId(preset)

        if (elKey.isEmpty()) {
            applyFallbackTts(tts)
            onStart?.invoke()
            tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_fallback")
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
                        put("similarity_boost", 0.80)
                    })
                }
                OutputStreamWriter(conn.outputStream).use { it.write(body.toString()) }

                if (conn.responseCode in 200..299) {
                    val tempMp3 = File(context.cacheDir, "saahin_el_voice.mp3")
                    conn.inputStream.use { inp ->
                        FileOutputStream(tempMp3).use { out -> inp.copyTo(out) }
                    }
                    stopSpeaking(tts)
                    val mp = MediaPlayer().apply {
                        setDataSource(tempMp3.absolutePath)
                        setOnPreparedListener {
                            onStart?.invoke()
                            start()
                        }
                        setOnCompletionListener {
                            it.release()
                            activePlayer = null
                            onDone?.invoke()
                        }
                        prepareAsync()
                    }
                    activePlayer = mp
                } else {
                    applyFallbackTts(tts)
                    onStart?.invoke()
                    tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_fallback")
                }
            } catch (_: Exception) {
                applyFallbackTts(tts)
                onStart?.invoke()
                tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_fallback")
            }
        }
    }
}
