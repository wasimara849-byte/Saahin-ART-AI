import os

# 1. Update versionCode & versionName to 1.0.1 in app/build.gradle
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()

gradle = gradle.replace('versionCode 3', 'versionCode 2')
gradle = gradle.replace('versionName "3.0-Ultra"', 'versionName "1.0.1"')
with open("app/build.gradle", "w", encoding="utf-8") as f:
    f.write(gradle)

# 2. Update SaahinBackgroundService.kt with default Voice ID PStJ2DzQnh8zxG5PDf1s & Voice Pitch/Style modes
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

bg = bg.replace(
    'val voiceId = prefs.getString("eleven_voice_id", "")?.trim() ?: ""',
    'val voiceId = prefs.getString("eleven_voice_id", "PStJ2DzQnh8zxG5PDf1s")?.trim().let { if (it.isNullOrEmpty()) "PStJ2DzQnh8zxG5PDf1s" else it }'
)
bg = bg.replace(
    'val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }',
    '''val pitch = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).getFloat("voice_pitch", 1.12f)
        tts?.setPitch(pitch)
        val params = Bundle().apply { putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, "saahin_bg") }'''
)
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "w", encoding="utf-8") as f:
    f.write(bg)

# 3. Update MainActivity.kt with Voice Style/Pitch Changer & Default Voice ID PStJ2DzQnh8zxG5PDf1s
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

ma = ma.replace(
    'val voiceId = prefs.getString("eleven_voice_id", "")?.trim() ?: ""',
    'val voiceId = prefs.getString("eleven_voice_id", "PStJ2DzQnh8zxG5PDf1s")?.trim().let { if (it.isNullOrEmpty()) "PStJ2DzQnh8zxG5PDf1s" else it }'
)
ma = ma.replace(
    'fun syncSettings(apiKey: String, userInfo: String, allowedAppsJson: String, elevenKey: String, elevenVoiceId: String) {',
    '''fun setVoicePitch(pitch: Float) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit().putFloat("voice_pitch", pitch).apply()
            runOnUiThread { tts?.setPitch(pitch) }
        }

        @JavascriptInterface
        fun syncSettings(apiKey: String, userInfo: String, allowedAppsJson: String, elevenKey: String, elevenVoiceId: String) {'''
)
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "w", encoding="utf-8") as f:
    f.write(ma)

# 4. Update index.html with Version 1.0.1 badge, Default Voice ID & Voice Style Changer
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('>PRO</span>', '>v1.0.1</span>')

voice_selector_ui = """  <div class="field-group">
    <label>3. Voice Changer & ElevenLabs Voice (Default: PStJ2DzQnh8zxG5PDf1s)</label>
    <select id="voiceStyleSelect" onchange="changeVoicePitch(this.value)" style="background:rgba(128,128,128,0.08); border:1px solid var(--border-col); color:var(--text-main); padding:12px 14px; border-radius:12px; font-size:14px;">
      <option value="1.12">🎙️ Natural Female Hindi (Default)</option>
      <option value="1.35">✨ Sweet / High Pitch Female</option>
      <option value="0.88">🎧 Calm / Deep Voice</option>
      <option value="0.72">🤖 Deep AI / Male Tone</option>
    </select>
    <input type="password" id="elevenKeyInput" placeholder="ElevenLabs API Key (sk_...)">
    <input type="text" id="elevenVoiceIdInput" value="PStJ2DzQnh8zxG5PDf1s" placeholder="Voice ID">
    <button type="button" id="recSampleBtn" class="drawer-btn" onclick="recordVoiceSample()">🎙️ Record 30s Voice Sample (Downloads mein save hoga)</button>
  </div>"""

old_section_3 = """  <div class="field-group">
    <label>3. ElevenLabs Voice Clone (Optional - Khud Ki Aawaz)</label>
    <input type="password" id="elevenKeyInput" placeholder="ElevenLabs API Key (sk_...)">
    <input type="text" id="elevenVoiceIdInput" placeholder="Cloned Voice ID (e.g. 21m00Tcm4TlvDq8ikWAM)">
    <button type="button" id="recSampleBtn" class="drawer-btn" onclick="recordVoiceSample()">🎙️ Record 30s Voice Sample (Downloads mein save hoga)</button>
  </div>"""

html = html.replace(old_section_3, voice_selector_ui)

html = html.replace(
    "document.getElementById('elevenVoiceIdInput').value = localStorage.getItem('saahin_eleven_voice_id') || '';",
    "document.getElementById('elevenVoiceIdInput').value = localStorage.getItem('saahin_eleven_voice_id') || 'PStJ2DzQnh8zxG5PDf1s'; document.getElementById('voiceStyleSelect').value = localStorage.getItem('saahin_voice_pitch') || '1.12';"
)

pitch_fn = """function changeVoicePitch(val) {
  localStorage.setItem('saahin_voice_pitch', val);
  if (window.AndroidBridge) AndroidBridge.setVoicePitch(parseFloat(val));
}
function recordVoiceSample() {"""

html = html.replace("function recordVoiceSample() {", pitch_fn)

with open("app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ Saahin AI v1.0.1 Ready with Voice Changer & Voice ID PStJ2DzQnh8zxG5PDf1s!")
