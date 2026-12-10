import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update SaahinVoiceEngine.kt: Auto-picks working free-tier ElevenLabs voice on 402 + 4 distinct local voices
voice_kt = r'''package com.wasim.saahinai

import android.content.Context
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.widget.Toast
import org.json.JSONArray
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
    private val mainHandler = Handler(Looper.getMainLooper())

    fun resolveVoiceId(preset: String): String {
        return when {
            preset.startsWith("custom:") -> preset.removePrefix("custom:")
            preset == "el_alice" -> "Xb7hH8MSUJpSbSDYk0k2"     // Alice (Default Premade)
            preset == "el_matilda" -> "XrExE9yKIg1WjnnlVkGX"   // Matilda (Default Premade)
            preset == "el_jessica" -> "cgSgspJ2msm6clMCkdW9"   // Jessica (Default Premade)
            preset == "el_lily" -> "pFZP5JQG7iQjIQuC4Bku"      // Lily (Default Premade)
            preset == "el_laura" -> "FGY2WhTYpPnrIDTdsKH5"     // Laura (Default Premade)
            preset == "el_aria" -> "9BWtsMINqrJLrRacOk9x"
            preset == "el_rachel" -> "21m00Tcm4TlvDq8ikWAM"
            preset == "el_tara" -> "TA6LGZpsqStKtSaGiXND"
            preset == "el_nishi" -> "7wlfJf72PCt9FjPj0Beg"
            preset == "el_monika" -> "f1abxvIEijusskcPWE5x"
            else -> ""
        }
    }

    fun applyLocalTts(tts: TextToSpeech?, preset: String = "local_hi_1") {
        if (tts == null) return
        val voices = try { tts.voices?.toList() ?: emptyList() } catch (_: Exception) { emptyList() }
        val hiVoices = voices.filter { it.locale.language.equals("hi", true) }
        val enInVoices = voices.filter { it.locale.language.equals("en", true) && it.locale.country.equals("IN", true) }

        when (preset) {
            "local_hi_2" -> {
                tts.language = Locale("hi", "IN")
                if (hiVoices.size > 1) tts.voice = hiVoices[1]
                tts.setPitch(1.28f)
                tts.setSpeechRate(1.04f)
            }
            "local_en_1" -> {
                tts.language = Locale("en", "IN")
                enInVoices.firstOrNull()?.let { tts.voice = it }
                tts.setPitch(1.12f)
                tts.setSpeechRate(0.98f)
            }
            "local_en_2" -> {
                tts.language = Locale("en", "IN")
                if (enInVoices.size > 1) tts.voice = enInVoices[1]
                tts.setPitch(0.95f)
                tts.setSpeechRate(1.02f)
            }
            else -> {
                tts.language = Locale("hi", "IN")
                hiVoices.firstOrNull()?.let { tts.voice = it }
                tts.setPitch(1.05f)
                tts.setSpeechRate(0.96f)
            }
        }
    }

    fun stopSpeaking(tts: TextToSpeech?) {
        try { activePlayer?.stop(); activePlayer?.release(); activePlayer = null } catch (_: Exception) {}
        try { tts?.stop() } catch (_: Exception) {}
    }

    private fun showToast(context: Context, msg: String) {
        mainHandler.post {
            Toast.makeText(context.applicationContext, msg, Toast.LENGTH_LONG).show()
        }
    }

    fun fetchAvailableVoices(context: Context, callback: (Boolean, String) -> Unit) {
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val elKey = prefs.getString("eleven_key", "")?.trim() ?: ""
        if (elKey.isEmpty()) {
            callback(false, "Pehle ElevenLabs API Key save karein.")
            return
        }
        thread {
            try {
                val url = URL("https://api.elevenlabs.io/v1/voices")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    setRequestProperty("xi-api-key", elKey)
                    connectTimeout = 15000
                    readTimeout = 20000
                }
                val code = conn.responseCode
                val resp = (if (code in 200..299) conn.inputStream else conn.errorStream)?.bufferedReader()?.readText() ?: "{}"
                if (code in 200..299) {
                    val voicesArr = JSONObject(resp).optJSONArray("voices") ?: JSONArray()
                    val outArr = JSONArray()
                    for (i in 0 until voicesArr.length()) {
                        val v = voicesArr.getJSONObject(i)
                        val cat = v.optString("category", "")
                        if (cat == "premade" || cat == "cloned" || cat == "generated") {
                            outArr.put(JSONObject().apply {
                                put("id", v.getString("voice_id"))
                                put("name", v.getString("name"))
                                put("category", cat)
                            })
                        }
                    }
                    callback(true, outArr.toString())
                } else {
                    callback(false, "HTTP $code: Invalid ElevenLabs API key")
                }
            } catch (e: Exception) {
                callback(false, "Network error: ${e.message}")
            }
        }
    }

    private fun findFirstWorkingPremadeId(elKey: String): String? {
        return try {
            val conn = (URL("https://api.elevenlabs.io/v1/voices").openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                setRequestProperty("xi-api-key", elKey)
                connectTimeout = 10000
                readTimeout = 12000
            }
            if (conn.responseCode in 200..299) {
                val arr = JSONObject(conn.inputStream.bufferedReader().readText()).optJSONArray("voices") ?: JSONArray()
                for (i in 0 until arr.length()) {
                    val v = arr.getJSONObject(i)
                    val cat = v.optString("category", "")
                    val labels = v.optJSONObject("labels")
                    val gender = labels?.optString("gender", "") ?: ""
                    if ((cat == "premade" || cat == "cloned") && gender.equals("female", true)) {
                        return v.getString("voice_id")
                    }
                }
                if (arr.length() > 0) arr.getJSONObject(0).getString("voice_id") else null
            } else null
        } catch (_: Exception) { null }
    }

    private fun requestElevenTtsAudio(elKey: String, voiceId: String, text: String): Pair<Int, ByteArray?> {
        val url = URL("https://api.elevenlabs.io/v1/text-to-speech/$voiceId")
        val conn = (url.openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            setRequestProperty("xi-api-key", elKey)
            setRequestProperty("Content-Type", "application/json")
            setRequestProperty("Accept", "audio/mpeg")
            connectTimeout = 15000
            readTimeout = 25000
            doOutput = true
        }
        val body = JSONObject().apply {
            put("text", text)
            put("model_id", "eleven_multilingual_v2")
            put("voice_settings", JSONObject().apply {
                put("stability", 0.45)
                put("similarity_boost", 0.85)
            })
        }
        OutputStreamWriter(conn.outputStream).use { it.write(body.toString()) }
        val code = conn.responseCode
        return if (code in 200..299) {
            Pair(code, conn.inputStream.readBytes())
        } else {
            Pair(code, conn.errorStream?.readBytes())
        }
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
                        ?: json.optString("detail", "HTTP $code: ElevenLabs Free plan mein Voice Cloning allow nahi hai.")
                    callback(false, err)
                }
            } catch (e: Exception) {
                callback(false, "Network error: ${e.message}")
            }
        }
    }

    fun speak(context: Context, tts: TextToSpeech?, rawText: String, isTest: Boolean = false, onStart: (() -> Unit)? = null, onDone: (() -> Unit)? = null) {
        val clean = rawText.replace(Regex("```[\\s\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
            .replace("*", "")
            .trim()
        if (clean.isEmpty()) return

        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val elKey = prefs.getString("eleven_key", "")?.trim() ?: ""
        val preset = prefs.getString("voice_preset", "el_alice") ?: "el_alice"
        val voiceId = resolveVoiceId(preset)

        if (preset.startsWith("local_") || voiceId.isEmpty()) {
            stopSpeaking(tts)
            applyLocalTts(tts, preset)
            onStart?.invoke()
            tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
            return
        }

        if (elKey.isEmpty()) {
            if (isTest) showToast(context, "ElevenLabs API Key khali hai! Local voice chal rahi hai.")
            stopSpeaking(tts)
            applyLocalTts(tts, "local_hi_1")
            onStart?.invoke()
            tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
            return
        }

        thread {
            try {
                var (code, bytes) = requestElevenTtsAudio(elKey, voiceId, clean)

                // If chosen voice returns 402 (Library voice blocked on free tier), auto-switch to first working Premade Female voice in user's account
                if (code == 402) {
                    val fallbackFreeId = findFirstWorkingPremadeId(elKey)
                    if (fallbackFreeId != null && fallbackFreeId != voiceId) {
                        val retry = requestElevenTtsAudio(elKey, fallbackFreeId, clean)
                        code = retry.first
                        bytes = retry.second
                        if (code in 200..299 && isTest) {
                            showToast(context, "Library voice Free key par block thi, isliye ElevenLabs Free Female voice chala di hai!")
                        }
                    }
                }

                if (code in 200..299 && bytes != null) {
                    val tempMp3 = File(context.cacheDir, "saahin_el_${System.currentTimeMillis()}.mp3")
                    context.cacheDir.listFiles()?.filter { it.name.startsWith("saahin_el_") }?.forEach { it.delete() }
                    FileOutputStream(tempMp3).use { it.write(bytes) }
                    mainHandler.post {
                        stopSpeaking(tts)
                        val mp = MediaPlayer().apply {
                            setDataSource(tempMp3.absolutePath)
                            setOnPreparedListener { onStart?.invoke(); start() }
                            setOnCompletionListener { it.release(); activePlayer = null; onDone?.invoke() }
                            prepareAsync()
                        }
                        activePlayer = mp
                    }
                } else {
                    val errStr = bytes?.toString(Charsets.UTF_8) ?: ""
                    val msg = try {
                        JSONObject(errStr).optJSONObject("detail")?.optString("message")
                            ?: JSONObject(errStr).optString("detail", "HTTP $code")
                    } catch (_: Exception) { "HTTP $code" }
                    if (isTest) showToast(context, "ElevenLabs ($code): $msg")
                    mainHandler.post {
                        stopSpeaking(tts)
                        applyLocalTts(tts, "local_hi_1")
                        onStart?.invoke()
                        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
                    }
                }
            } catch (e: Exception) {
                if (isTest) showToast(context, "Network Error: ${e.message}")
                mainHandler.post {
                    stopSpeaking(tts)
                    applyLocalTts(tts, "local_hi_1")
                    onStart?.invoke()
                    tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
                }
            }
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", voice_kt)

# 2. Update MainActivity.kt test dialogue to: "Meri voice kaisi hai Aasim?"
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

ma = ma.replace(
    'SaahinVoiceEngine.speak(this@MainActivity, tts, "Assalam-o-Alaikum Aasim. Meri nayi voice ab active hai. Bataiye main aapki kya madad karun?", isTest = true)',
    'SaahinVoiceEngine.speak(this@MainActivity, tts, "Meri voice kaisi hai Aasim?", isTest = true)'
)
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 3. Update index.html voice options to working Default Premade voices + 4 distinct local voices
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

old_block = """  sel.innerHTML = `
    <option value="el_aria">1. Aria Express (Free Key - Hindi/Eng Female)</option>
    <option value="el_sarah">2. Sarah Soft (Free Key - Sweet Hindi/Eng)</option>
    <option value="el_alice">3. Alice Clear (Free Key - Crisp Female)</option>
    <option value="el_matilda">4. Matilda Warm (Free Key - Natural Female)</option>
    <option value="el_rachel">5. Rachel Classic (Free Key - 11Labs Original)</option>
    <option value="local_hi">6. Local Hindi Female (Offline)</option>
    <option value="local_en">7. Local English-India Female (Offline)</option>
    <option value="el_tara">8. Tara (Paid 11Labs Plan Only)</option>
    <option value="el_nishi">9. Nishi (Paid 11Labs Plan Only)</option>
    <option value="el_monika">10. Monika Sogam (Paid 11Labs Plan Only)</option>
  `;"""

new_block = """  sel.innerHTML = `
    <option value="el_alice">1. Alice (ElevenLabs Default Hindi/Eng Female)</option>
    <option value="el_matilda">2. Matilda (ElevenLabs Warm Hindi/Eng)</option>
    <option value="el_jessica">3. Jessica (ElevenLabs Expressive Female)</option>
    <option value="el_lily">4. Lily (ElevenLabs Sweet Female)</option>
    <option value="el_laura">5. Laura (ElevenLabs Energetic Female)</option>
    <option value="local_hi_1">6. Local Hindi Voice 1 (Natural Female)</option>
    <option value="local_hi_2">7. Local Hindi Voice 2 (Sweet High-Pitch)</option>
    <option value="local_en_1">8. Local English-India Voice 1 (Clear)</option>
    <option value="local_en_2">9. Local English-India Voice 2 (Deep)</option>
  `;"""

html = html.replace(old_block, new_block)
html = html.replace("localStorage.getItem('saahin_voice_preset') || 'el_aria'", "localStorage.getItem('saahin_voice_preset') || 'el_alice'")
html = html.replace("sel.value = 'el_aria';", "sel.value = 'el_alice';")

write_file("app/src/main/assets/index.html", html)
print("v2.0.3 Auto-Working ElevenLabs Voices & Test Dialogue Done!")
