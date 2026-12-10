import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update build.gradle & workflow to v1.8.0
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace("versionCode 18", "versionCode 19").replace('versionName "1.7.0"', 'versionName "1.8.0"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.7.0", "v1.8.0")
    write_file(wf_path, wf)

# 2. SaahinVoiceEngine.kt (2 Old ElevenLabs: Rachel & Bella + 2 New ElevenLabs: Aria & Charlotte)
voice_kt = r'''package com.wasim.saahinai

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
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", voice_kt)

# 3. Update MainActivity.kt to use ElevenLabs 4-voice engine
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

ma = ma.replace(
    'SaahinVoiceEngine.applyVoice(this, tts)',
    'SaahinVoiceEngine.applyFallbackTts(tts)'
).replace(
    'SaahinVoiceEngine.applyVoice(this@MainActivity, tts)',
    'SaahinVoiceEngine.applyFallbackTts(tts)'
).replace(
    'tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_tts")',
    'SaahinVoiceEngine.speak(this, tts, clean)'
).replace(
    'speakText("Assalam-o-Alaikum Aasim! Meri nayi voice ab set ho gayi hai. Bataiye main aapki kya madad karun?")',
    'SaahinVoiceEngine.speak(this@MainActivity, tts, "Assalam-o-Alaikum Aasim. Meri ElevenLabs voice ab active hai. Bataiye main aapki kya madad karun?")'
)
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 4. Update SaahinBackgroundService.kt to use ElevenLabs speak & expanded offline commands
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

bg = bg.replace('SaahinVoiceEngine.applyVoice(this, tts)', 'SaahinVoiceEngine.applyFallbackTts(tts)')
bg = bg.replace(
    'tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, params, "saahin_bg")',
    'SaahinVoiceEngine.speak(this, tts, clean, onStart = { isSpeakingNow = true; handler.post(rippleRunnable) }, onDone = { isSpeakingNow = false })'
)
bg = bg.replace('tts?.stop()', 'SaahinVoiceEngine.stopSpeaking(tts)')
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

print("Part 1 v1.8.0 Done: 4 ElevenLabs Voices (Rachel, Bella, Aria, Charlotte) integrated!")
