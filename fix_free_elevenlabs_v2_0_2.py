import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update SaahinVoiceEngine.kt with Free-Tier Premade ElevenLabs IDs + Account Voice Fetcher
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

    // ElevenLabs Premade Multilingual Voices (Work on Free Tier API Keys)
    fun resolveVoiceId(preset: String): String {
        return when {
            preset.startsWith("custom:") -> preset.removePrefix("custom:")
            preset == "el_aria" -> "9BWtsMINqrJLrRacOk9x"      // Aria Express (Premade)
            preset == "el_sarah" -> "EXAVITQu4vr4xnSDxMaL"     // Sarah Soft Hindi/Eng (Premade)
            preset == "el_alice" -> "Xb7hH8MSUJpSbSDYk0k2"     // Alice Clear Female (Premade)
            preset == "el_matilda" -> "XrExE9yKIg1WjnnlVkGX"   // Matilda Warm Female (Premade)
            preset == "el_rachel" -> "21m00Tcm4TlvDq8ikWAM"    // Rachel Classic (Premade)
            preset == "el_tara" -> "TA6LGZpsqStKtSaGiXND"      // Library ID (Requires Paid Plan)
            preset == "el_nishi" -> "7wlfJf72PCt9FjPj0Beg"     // Library ID (Requires Paid Plan)
            preset == "el_monika" -> "f1abxvIEijusskcPWE5x"    // Library ID (Requires Paid Plan)
            else -> ""
        }
    }

    fun applyLocalTts(tts: TextToSpeech?, preset: String = "local_hi") {
        if (tts == null) return
        val voices = try { tts.voices?.toList() ?: emptyList() } catch (_: Exception) { emptyList() }
        if (preset == "local_en") {
            tts.language = Locale("en", "IN")
            voices.firstOrNull { it.name.contains("en-in-x-ena", true) || it.name.contains("en-in-x-enc", true) }?.let { tts.voice = it }
            tts.setPitch(1.12f)
            tts.setSpeechRate(1.02f)
        } else {
            tts.language = Locale("hi", "IN")
            voices.firstOrNull { it.name.contains("hi-in-x-hia", true) || it.name.contains("hi-in-x-hid", true) }?.let { tts.voice = it }
            tts.setPitch(1.18f)
            tts.setSpeechRate(1.00f)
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
                    callback(false, "HTTP $code: Invalid API key")
                }
            } catch (e: Exception) {
                callback(false, "Network error: ${e.message}")
            }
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
        val preset = prefs.getString("voice_preset", "el_aria") ?: "el_aria"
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
            applyLocalTts(tts, "local_hi")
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
                    connectTimeout = 15000
                    readTimeout = 25000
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

                val code = conn.responseCode
                if (code in 200..299) {
                    val tempMp3 = File(context.cacheDir, "saahin_el_${System.currentTimeMillis()}.mp3")
                    context.cacheDir.listFiles()?.filter { it.name.startsWith("saahin_el_") }?.forEach { it.delete() }
                    conn.inputStream.use { inp -> FileOutputStream(tempMp3).use { out -> inp.copyTo(out) } }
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
                    val errStr = conn.errorStream?.bufferedReader()?.readText() ?: ""
                    val msg = try {
                        JSONObject(errStr).optJSONObject("detail")?.optString("message")
                            ?: JSONObject(errStr).optString("detail", "HTTP $code")
                    } catch (_: Exception) { "HTTP $code" }
                    if (isTest) {
                        showToast(context, "ElevenLabs ($code): $msg — Aria Express ya Sarah select karein!")
                    }
                    mainHandler.post {
                        stopSpeaking(tts)
                        applyLocalTts(tts, "local_hi")
                        onStart?.invoke()
                        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
                    }
                }
            } catch (e: Exception) {
                if (isTest) showToast(context, "Network Error: ${e.message}")
                mainHandler.post {
                    stopSpeaking(tts)
                    applyLocalTts(tts, "local_hi")
                    onStart?.invoke()
                    tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_local")
                }
            }
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", voice_kt)

# 2. Add syncMyElevenLabsVoices bridge to MainActivity.kt
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

if "syncMyElevenLabsVoices" not in ma:
    fetch_bridge = """        @JavascriptInterface
        fun syncMyElevenLabsVoices() {
            SaahinVoiceEngine.fetchAvailableVoices(this@MainActivity) { ok, res ->
                runOnUiThread {
                    if (ok) runJs("onElevenVoicesLoaded(${org.json.JSONObject.quote(res)})")
                    else Toast.makeText(this@MainActivity, res, Toast.LENGTH_LONG).show()
                }
            }
        }

        @JavascriptInterface
        fun openAntiTheftAdmin() {"""
    ma = ma.replace("        @JavascriptInterface\n        fun openAntiTheftAdmin() {", fetch_bridge)
    write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 3. Update index.html dropdown with Free-Plan Compatible ElevenLabs Premade Voices + Sync My Voices button
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

old_dd = """  sel.innerHTML = `
    <option value="el_tara">1. Tara (Original Indian Hindi Female)</option>
    <option value="el_nishi">2. Nishi (Original Indian Soft Female)</option>
    <option value="el_monika">3. Monika Sogam (Original Indian Expressive)</option>
    <option value="el_aria">4. Aria Express (ElevenLabs Expressive)</option>
    <option value="el_rachel">5. 11Labs Classic (Rachel Warm Female)</option>
    <option value="local_hi">6. Local Hindi Female (Offline)</option>
    <option value="local_en">7. Local English-India Female (Offline)</option>
  `;"""

new_dd = """  sel.innerHTML = `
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

html = html.replace(old_dd, new_dd)
html = html.replace("localStorage.getItem('saahin_voice_preset') || 'el_tara'", "localStorage.getItem('saahin_voice_preset') || 'el_aria'")
html = html.replace("sel.value = 'el_tara';", "sel.value = 'el_aria';")

old_sec2 = """    <div class="pro-card">
      <div class="card-title">2. Active Voice Selection</div>
      <div class="row-flex">
        <select id="voicePresetSelect" onchange="onVoicePresetChange(this.value)" style="flex:1"></select>
        <button class="drawer-btn" style="width:auto;background:var(--accent);color:#000" onclick="testVoiceNow()">Test</button>
      </div>
    </div>"""

new_sec2 = """    <div class="pro-card">
      <div class="card-title">2. Active Voice Selection</div>
      <div class="row-flex">
        <select id="voicePresetSelect" onchange="onVoicePresetChange(this.value)" style="flex:1"></select>
        <button class="drawer-btn" style="width:auto;background:var(--accent);color:#000" onclick="testVoiceNow()">Test</button>
      </div>
      <button class="drawer-btn" onclick="fetchAccountVoices()">
        <span>Load All Voices From My ElevenLabs Account</span>
        <span style="color:var(--accent)">Sync</span>
      </button>
    </div>"""

html = html.replace(old_sec2, new_sec2)

sync_js = """function fetchAccountVoices() {
  saveSettings(false);
  if (window.AndroidBridge && AndroidBridge.syncMyElevenLabsVoices) {
    AndroidBridge.syncMyElevenLabsVoices();
  }
}

function onElevenVoicesLoaded(jsonStr) {
  try {
    const list = JSON.parse(jsonStr);
    clonedVoices = list.map(v => ({ name: v.name + ' (' + v.category + ')', id: v.id }));
    localStorage.setItem('saahin_cloned_voices', JSON.stringify(clonedVoices));
    populateVoiceDropdown();
    alert(list.length + ' ElevenLabs voices aapki list mein load ho gayi hain!');
  } catch (e) {}
}

function testVoiceNow() {"""

html = html.replace("function testVoiceNow() {", sync_js)
write_file("app/src/main/assets/index.html", html)

print("v2.0.2 Free-Tier ElevenLabs Voices + Account Voice Sync Done!")
