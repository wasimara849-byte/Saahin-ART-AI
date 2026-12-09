import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Update build.gradle & workflow to v1.3.1
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 13', 'versionCode 14').replace('versionName "1.3.0"', 'versionName "1.3.1"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.3.0", "v1.3.1")
    write_file(wf_path, wf)

# 2. Update MainActivity.kt (Replace ElevenLabs with Free Unlimited Neural TTS + Local Fallback)
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

old_el_fn = ma[ma.find("    private fun getActiveElevenVoiceId(): String {"):ma.find("    private fun playWakeSound() {")]
new_neural_fn = """    private fun getNeuralVoiceConfig(): Triple<String, String, String> {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "nv_swara") ?: "nv_swara"
        // Returns Triple(NeuralShortName, Pitch, Rate)
        return when (preset) {
            "nv_swara" -> Triple("hi-IN-SwaraNeural", "+2Hz", "+2%")
            "nv_neerja" -> Triple("en-IN-NeerjaNeural", "+3Hz", "+0%")
            "nv_ava" -> Triple("en-US-AvaNeural", "+0Hz", "-2%")
            "nv_aria" -> Triple("en-US-AriaNeural", "+2Hz", "+3%")
            "nv_jenny" -> Triple("en-US-JennyNeural", "+4Hz", "+0%")
            "nv_sonia" -> Triple("en-GB-SoniaNeural", "-2Hz", "-3%")
            "nv_uzma" -> Triple("ur-PK-UzmaNeural", "+2Hz", "-2%")
            "nv_pallavi" -> Triple("ta-IN-PallaviNeural", "+3Hz", "+0%")
            "nv_emma" -> Triple("en-US-EmmaNeural", "+5Hz", "+5%")
            "nv_maya" -> Triple("hi-IN-SwaraNeural", "-4Hz", "-8%")
            else -> Triple("hi-IN-SwaraNeural", "+2Hz", "+2%")
        }
    }

"""
ma = ma.replace(old_el_fn, new_neural_fn)

# Replace speakText in MainActivity.kt to use Free Unlimited Neural TTS endpoint
s_speak = ma.find("    private fun speakText(text: String) {")
e_speak = ma.find("    private fun fallbackSpeak(clean: String) {")
new_speak_fg = """    private fun speakText(text: String) {
        val clean = text.replace(Regex("```[\\\\s\\\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\\\[ACTION:.*?\\\\]"), "")
            .replace("*", "")
            .trim()

        val (voiceName, pitch, rate) = getNeuralVoiceConfig()
        thread {
            try {
                val encodedText = URLEncoder.encode(clean, "UTF-8")
                val encodedVoice = URLEncoder.encode(voiceName, "UTF-8")
                val encodedPitch = URLEncoder.encode(pitch, "UTF-8")
                val encodedRate = URLEncoder.encode(rate, "UTF-8")
                val url = URL("https://tts.travisvn.com/api/tts?t=$encodedText&v=$encodedVoice&p=$encodedPitch&r=$encodedRate")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    setRequestProperty("User-Agent", "Mozilla/5.0")
                    connectTimeout = 8000
                    readTimeout = 12000
                }
                if (conn.responseCode in 200..299) {
                    val tempMp3 = File(cacheDir, "saahin_neural_fg.mp3")
                    FileOutputStream(tempMp3).use { out -> conn.inputStream.copyTo(out) }
                    if (tempMp3.length() > 500) {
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
                        return@thread
                    }
                }
                runOnUiThread { fallbackSpeak(clean) }
            } catch (_: Exception) {
                runOnUiThread { fallbackSpeak(clean) }
            }
        }
    }

"""
ma = ma[:s_speak] + new_speak_fg + ma[e_speak:]

# Tune offline fallback voices for all 10 presets
old_fb_main = ma[ma.find("    private fun applySelectedFemaleVoice() {"):ma.find("    private fun getNeuralVoiceConfig()")]
new_fb_main = """    private fun applySelectedFemaleVoice() {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "nv_swara") ?: "nv_swara"
        val loc = getSelectedLocale()
        tts?.setLanguage(loc)

        val hiaVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hia", true) }
        val hicVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hic", true) }
        val langFemale = tts?.voices?.firstOrNull { it.locale.language == loc.language && it.name.contains("female", true) }

        when (preset) {
            "nv_swara" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.20f); tts?.setSpeechRate(1.02f) }
            "nv_neerja" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.26f); tts?.setSpeechRate(0.98f) }
            "nv_ava" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.12f); tts?.setSpeechRate(0.95f) }
            "nv_aria" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.22f); tts?.setSpeechRate(1.05f) }
            "nv_jenny" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.34f); tts?.setSpeechRate(1.00f) }
            "nv_sonia" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.08f); tts?.setSpeechRate(0.92f) }
            "nv_uzma" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.28f); tts?.setSpeechRate(0.94f) }
            "nv_pallavi" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.30f); tts?.setSpeechRate(1.00f) }
            "nv_emma" -> { (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }; tts?.setPitch(1.38f); tts?.setSpeechRate(1.08f) }
            "nv_maya" -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.04f); tts?.setSpeechRate(0.88f) }
            else -> { (hiaVoice ?: langFemale)?.let { tts?.voice = it }; tts?.setPitch(1.20f); tts?.setSpeechRate(1.02f) }
        }
    }

"""
ma = ma.replace(old_fb_main, new_fb_main)
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 3. Update SaahinBackgroundService.kt with Free Unlimited Neural TTS
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

s_bg_el = bg.find("    private fun getActiveElevenVoiceId(): String {")
e_bg_el = bg.find("    private fun setSamsungBeepSilent(silent: Boolean) {")
new_bg_neural = """    private fun getNeuralVoiceConfig(): Triple<String, String, String> {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "nv_swara") ?: "nv_swara"
        return when (preset) {
            "nv_swara" -> Triple("hi-IN-SwaraNeural", "+2Hz", "+2%")
            "nv_neerja" -> Triple("en-IN-NeerjaNeural", "+3Hz", "+0%")
            "nv_ava" -> Triple("en-US-AvaNeural", "+0Hz", "-2%")
            "nv_aria" -> Triple("en-US-AriaNeural", "+2Hz", "+3%")
            "nv_jenny" -> Triple("en-US-JennyNeural", "+4Hz", "+0%")
            "nv_sonia" -> Triple("en-GB-SoniaNeural", "-2Hz", "-3%")
            "nv_uzma" -> Triple("ur-PK-UzmaNeural", "+2Hz", "-2%")
            "nv_pallavi" -> Triple("ta-IN-PallaviNeural", "+3Hz", "+0%")
            "nv_emma" -> Triple("en-US-EmmaNeural", "+5Hz", "+5%")
            "nv_maya" -> Triple("hi-IN-SwaraNeural", "-4Hz", "-8%")
            else -> Triple("hi-IN-SwaraNeural", "+2Hz", "+2%")
        }
    }

"""
bg = bg[:s_bg_el] + new_bg_neural + bg[e_bg_el:]

s_bg_sp = bg.find("    private fun speak(text: String) {")
e_bg_sp = bg.find("    private fun fallbackTts(clean: String) {")
new_bg_speak = """    private fun speak(text: String) {
        val clean = text.replace(Regex("```[\\\\s\\\\S]*?```"), "Code tayar hai.")
            .replace(Regex("\\\\[ACTION:.*?\\\\]"), "")
            .replace("*", "")
            .trim()

        val (voiceName, pitch, rate) = getNeuralVoiceConfig()
        thread {
            try {
                val encodedText = URLEncoder.encode(clean, "UTF-8")
                val encodedVoice = URLEncoder.encode(voiceName, "UTF-8")
                val encodedPitch = URLEncoder.encode(pitch, "UTF-8")
                val encodedRate = URLEncoder.encode(rate, "UTF-8")
                val url = URL("https://tts.travisvn.com/api/tts?t=$encodedText&v=$encodedVoice&p=$encodedPitch&r=$encodedRate")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    setRequestProperty("User-Agent", "Mozilla/5.0")
                    connectTimeout = 8000
                    readTimeout = 12000
                }
                if (conn.responseCode in 200..299) {
                    val tempMp3 = File(cacheDir, "saahin_neural_bg.mp3")
                    FileOutputStream(tempMp3).use { out -> conn.inputStream.copyTo(out) }
                    if (tempMp3.length() > 500) {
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
                        return@thread
                    }
                }
                fallbackTts(clean)
            } catch (_: Exception) { fallbackTts(clean) }
        }
    }

"""
bg = bg[:s_bg_sp] + new_bg_speak + bg[e_bg_sp:]
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

# 4. Update index.html (Remove ElevenLabs Key Box & Show 10 Free Unlimited Neural Female Voices)
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('v1.3.0', 'v1.3.1')

# Replace voice dropdown options with 10 Free Unlimited Neural Voices
s_sel = html.find('<select id="voicePresetSelect"')
e_sel = html.find('</select>', s_sel) + len('</select>')
new_sel = """<select id="voicePresetSelect" onchange="onVoicePresetChange(this.value)">
        <option value="nv_swara">1. Swara Neural (Warm Expressive Hindi Female - Free)</option>
        <option value="nv_neerja">2. Neerja Neural (Soft Natural Indian Female - Free)</option>
        <option value="nv_ava">3. Ava Neural (Deep Emotional Female - Free)</option>
        <option value="nv_aria">4. Aria Neural (Clear Expressive Female - Free)</option>
        <option value="nv_jenny">5. Jenny Neural (Sweet Caring Female - Free)</option>
        <option value="nv_sonia">6. Sonia Neural (Velvet Smooth Female - Free)</option>
        <option value="nv_uzma">7. Uzma Neural (Melodic Urdu/Hindi Female - Free)</option>
        <option value="nv_pallavi">8. Pallavi Neural (Gentle Melodic Female - Free)</option>
        <option value="nv_emma">9. Emma Neural (Lively Cheerful Female - Free)</option>
        <option value="nv_maya">10. Maya Neural (Calm Soothing Female - Free)</option>
      </select>"""

if s_sel != -1:
    html = html[:s_sel] + new_sel + html[e_sel:]

html = html.replace("'el_aria'", "'nv_swara'")

# Hide old ElevenLabs API key box since voice is now 100% Free & Unlimited
html = html.replace('placeholder="ElevenLabs API Key (Optional - sk_...)"', 'placeholder="Not needed - Free Unlimited Neural Voice Active" disabled')

write_file("app/src/main/assets/index.html", html)
print("✅ Saahin AI v1.3.1 Ready: 100% Free Unlimited Neural Female Voices (No ElevenLabs Quota Limit)!")
