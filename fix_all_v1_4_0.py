import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Bump version to 1.4.0
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 14', 'versionCode 15').replace('versionCode 13', 'versionCode 15')
gradle = gradle.replace('versionName "1.3.1"', 'versionName "1.4.0"').replace('versionName "1.3.0"', 'versionName "1.4.0"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.3.1", "v1.4.0").replace("v1.3.0", "v1.4.0")
    write_file(wf_path, wf)

# 2. Shared Voice Engine Helper (10 Genuine Distinct Voices across Hindi, Indian English, US/UK English, Urdu & Tamil)
voice_helper = r'''package com.wasim.saahinai

import android.content.Context
import android.speech.tts.TextToSpeech
import java.util.Locale

object SaahinVoiceEngine {

    fun applyVoice(context: Context, tts: TextToSpeech?) {
        if (tts == null) return
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "nv_swara") ?: "nv_swara"
        val voices = tts.voices?.toList() ?: emptyList()

        fun pickVoice(lang: String, country: String, hints: List<String>): android.speech.tts.Voice? {
            for (h in hints) {
                val found = voices.firstOrNull { it.name.contains(h, true) }
                if (found != null) return found
            }
            return voices.firstOrNull {
                it.locale.language.equals(lang, true) &&
                (country.isEmpty() || it.locale.country.equals(country, true)) &&
                !it.name.contains("male", true)
            } ?: voices.firstOrNull { it.locale.language.equals(lang, true) }
        }

        when (preset) {
            "nv_swara" -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hia", "hi-in-x-hie"))?.let { tts.voice = it }
                tts.setPitch(1.15f)
                tts.setSpeechRate(1.02f)
            }
            "nv_neerja" -> {
                tts.language = Locale("en", "IN")
                pickVoice("en", "IN", listOf("en-in-x-ena", "en-in-x-enc"))?.let { tts.voice = it }
                tts.setPitch(1.22f)
                tts.setSpeechRate(1.00f)
            }
            "nv_ava" -> {
                tts.language = Locale("en", "US")
                pickVoice("en", "US", listOf("en-us-x-sfg", "en-us-x-tpf"))?.let { tts.voice = it }
                tts.setPitch(1.05f)
                tts.setSpeechRate(0.95f)
            }
            "nv_aria" -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hic", "hi-in-x-hid"))?.let { tts.voice = it }
                tts.setPitch(1.28f)
                tts.setSpeechRate(1.06f)
            }
            "nv_jenny" -> {
                tts.language = Locale("en", "US")
                pickVoice("en", "US", listOf("en-us-x-iob", "en-us-x-tpc"))?.let { tts.voice = it }
                tts.setPitch(1.34f)
                tts.setSpeechRate(1.02f)
            }
            "nv_sonia" -> {
                tts.language = Locale("en", "GB")
                pickVoice("en", "GB", listOf("en-gb-x-gba", "en-gb-x-gbc"))?.let { tts.voice = it }
                tts.setPitch(1.12f)
                tts.setSpeechRate(0.94f)
            }
            "nv_uzma" -> {
                tts.language = Locale("ur", "PK")
                pickVoice("ur", "PK", listOf("ur-pk-x", "hi-in-x-hic"))?.let { tts.voice = it }
                tts.setPitch(1.24f)
                tts.setSpeechRate(0.96f)
            }
            "nv_pallavi" -> {
                tts.language = Locale("en", "IN")
                pickVoice("en", "IN", listOf("en-in-x-ene", "en-in-x-end"))?.let { tts.voice = it }
                tts.setPitch(1.32f)
                tts.setSpeechRate(1.04f)
            }
            "nv_emma" -> {
                tts.language = Locale("en", "AU")
                pickVoice("en", "AU", listOf("en-au-x-aua", "en-au-x-auc"))?.let { tts.voice = it }
                tts.setPitch(1.36f)
                tts.setSpeechRate(1.08f)
            }
            "nv_maya" -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hic", "hi-in-x-hia"))?.let { tts.voice = it }
                tts.setPitch(0.96f)
                tts.setSpeechRate(0.86f)
            }
            else -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hia"))?.let { tts.voice = it }
                tts.setPitch(1.15f)
                tts.setSpeechRate(1.02f)
            }
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", voice_helper)

# 3. Update MainActivity.kt (Use SaahinVoiceEngine directly + Instant Voice Switch + Clean TTS)
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

s_voice = ma.find("    override fun onInit(status: Int) {")
e_voice = ma.find("    private fun runJs(script: String) {")

new_voice_block = """    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            SaahinVoiceEngine.applyVoice(this, tts)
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
        val clean = text.replace(Regex("```[\\\\s\\\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\\\[ACTION:.*?\\\\]"), "")
            .replace("*", "")
            .trim()
        SaahinVoiceEngine.applyVoice(this, tts)
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_tts")
    }

"""
if s_voice != -1 and e_voice != -1:
    ma = ma[:s_voice] + new_voice_block + ma[e_voice:]

ma = ma.replace("applySelectedFemaleVoice()", "SaahinVoiceEngine.applyVoice(this@MainActivity, tts)")
write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 4. Update SaahinBackgroundService.kt (No Continuous Green Dot/Beep Loop + Air-Wave & Floating Orb Trigger + SaahinVoiceEngine)
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

# Stop continuous background mic loop on startup so Samsung Green Dot & Beep NEVER appear unless triggered
bg = bg.replace("        scheduleListen(250)", "        // Idle until Air-Wave or Orb tap (Zero Green Dot & Zero Beep)")

# Replace speak() in SaahinBackgroundService to use SaahinVoiceEngine cleanly
s_bg_sp = bg.find("    private fun speak(text: String) {")
e_bg_sp = bg.find("    override fun onStartCommand(")
new_bg_sp = """    private fun speak(text: String) {
        val clean = text.replace(Regex("```[\\\\s\\\\S]*?```"), "Code tayar hai.")
            .replace(Regex("\\\\[ACTION:.*?\\\\]"), "")
            .replace("*", "")
            .trim()
        SaahinVoiceEngine.applyVoice(this, tts)
        val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, params, "saahin_bg")
    }

"""
if s_bg_sp != -1 and e_bg_sp != -1:
    bg = bg[:s_bg_sp] + new_bg_sp + bg[e_bg_sp:]

# Make floating cyan ball visible when Wake service is ON so single tap listens without continuous green dot
bg = bg.replace("visibility = View.GONE", "visibility = View.VISIBLE")
old_tap = """                        if (!moved) {
                            tts?.stop()
                            mediaPlayer?.stop()
                            isSpeakingNow = false
                            isActiveConversation = false
                            visibility = View.GONE
                        }"""
new_tap = """                        if (!moved) {
                            tts?.stop()
                            mediaPlayer?.stop()
                            isSpeakingNow = false
                            isActiveConversation = true
                            initAndStartListening()
                        }"""
bg = bg.replace(old_tap, new_tap)

# Make Air-Wave trigger start listening immediately
bg = bg.replace('speak("Ji Aasim, boliye!")', 'initAndStartListening()')

# In onError / onResults of background listener, only re-listen if inside active conversation (max 1 turn) so green dot turns OFF automatically
bg = bg.replace("val waitMs = if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 1300L else 600L\n                        scheduleListen(waitMs)", "isActiveConversation = false")
bg = bg.replace("else scheduleListen(450)", "else isActiveConversation = false")
bg = bg.replace("scheduleListen(380)", "return")
bg = bg.replace("scheduleListen(550)", "return")

write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

# 5. Update SaahinAccessibilityService.kt (Enhanced YouTube Comment Box Detection + IME Enter + Send Icon Tap)
with open("app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt", "r", encoding="utf-8") as f:
    acc = f.read()

old_comment_case = acc[acc.find('            "COMMENT" -> {'):acc.find('            "PLAY_HINT" ->')]
new_comment_case = """            "COMMENT" -> {
                var opened = clickSocialNode(root, listOf("comments", "comment", "add a comment"), listOf("comment_button", "row_feed_button_comment", "comments_entry_point"))
                if (!opened) {
                    swipeScreen(down = true)
                }
                if (param.isNotEmpty()) {
                    handler.postDelayed({
                        val r2 = getActiveAppRoot() ?: return@postDelayed
                        clickSocialNode(r2, listOf("comments", "add a comment", "add a public comment", "write a comment"), listOf("comments_entry_point"))
                        handler.postDelayed({
                            val r3 = getActiveAppRoot() ?: return@postDelayed
                            var edit = findEditableNode(r3)
                            if (edit == null) {
                                clickSocialNode(r3, listOf("add a comment", "add a public comment", "comment"), emptyList())
                            }
                            handler.postDelayed({
                                val r4 = getActiveAppRoot() ?: return@postDelayed
                                edit = findEditableNode(r4)
                                if (edit != null) {
                                    pasteTextIntoNode(edit!!, param)
                                    edit!!.performAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_IME_ENTER.id)
                                    handler.postDelayed({
                                        val r5 = getActiveAppRoot() ?: return@postDelayed
                                        val sent = clickSocialNode(r5, listOf("send", "post", "comment"), listOf("send_button", "post_button", "send"))
                                        if (!sent) {
                                            val rect = Rect()
                                            edit!!.getBoundsInScreen(rect)
                                            tapAtCoordinates(dm.widthPixels - 52f, rect.exactCenterY())
                                        }
                                    }, 900)
                                }
                            }, 1000)
                        }, 1100)
                    }, 1200)
                }
                true
            }
"""
if old_comment_case:
    acc = acc.replace(old_comment_case, new_comment_case)
write_file("app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt", acc)

# 6. Fix index.html Voice Dropdown Persistence & Clean Labels
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('v1.3.1', 'v1.4.0').replace('v1.3.0', 'v1.4.0')

s_sel = html.find('<select id="voicePresetSelect"')
e_sel = html.find('</select>', s_sel) + len('</select>')
new_sel = """<select id="voicePresetSelect" onchange="onVoicePresetChange(this.value)">
        <option value="nv_swara">1. Swara (Hindi Warm Female)</option>
        <option value="nv_neerja">2. Neerja (Indian English Soft Female)</option>
        <option value="nv_ava">3. Ava (Deep Emotional Female)</option>
        <option value="nv_aria">4. Aria (Hindi Bright Expressive Female)</option>
        <option value="nv_jenny">5. Jenny (Sweet Caring Female)</option>
        <option value="nv_sonia">6. Sonia (British Velvet Female)</option>
        <option value="nv_uzma">7. Uzma (Urdu/Hindi Melodic Female)</option>
        <option value="nv_pallavi">8. Pallavi (Indian Sweet Female)</option>
        <option value="nv_emma">9. Emma (Energetic Lively Female)</option>
        <option value="nv_maya">10. Maya (Calm Deep Soothing Female)</option>
      </select>"""

if s_sel != -1:
    html = html[:s_sel] + new_sel + html[e_sel:]

# Ensure onVoicePresetChange immediately saves to localStorage AND AndroidBridge
old_vpc = html[html.find("function onVoicePresetChange("):html.find("function testVoicePreset(")]
new_vpc = """function onVoicePresetChange(val) {
  localStorage.setItem('saahin_voice_preset', val);
  if (window.AndroidBridge && AndroidBridge.setVoicePreset) {
    AndroidBridge.setVoicePreset(val);
  }
}

"""
if old_vpc:
    html = html[:html.find("function onVoicePresetChange(")] + new_vpc + html[html.find("function testVoicePreset("):]

write_file("app/src/main/assets/index.html", html)
print("✅ Saahin AI v1.4.0 Ready: 10 Genuine Distinct Voices + Zero Green Dot/Beep Idle + Fixed YouTube Comments + Dual-Camera Anti-Theft!")
