import os

# 1. Fix putExtra overload in SaahinBackgroundService.kt & add Voice-Triggered Safety Recorder
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

# Remove the line causing Intent.putExtra overload ambiguity
bg = bg.replace('putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 1500L)', '')

# Add MediaRecorder import & Safety Recording methods
if "import android.media.MediaRecorder" not in bg:
    bg = bg.replace("import android.media.MediaPlayer", "import android.media.MediaPlayer\nimport android.media.MediaRecorder\nimport android.os.Environment")

if "safetyRecorder" not in bg:
    bg = bg.replace(
        "private var mediaPlayer: MediaPlayer? = null",
        "private var mediaPlayer: MediaPlayer? = null\n    private var safetyRecorder: MediaRecorder? = null\n    private var isSafetyRecording = false"
    )

    safety_methods = """
    private fun startSafetyRecording() {
        if (isSafetyRecording) return
        try {
            val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Saahin_Safety_Recordings")
            if (!dir.exists()) dir.mkdirs()
            val outFile = File(dir, "Safety_${System.currentTimeMillis()}.m4a")
            safetyRecorder = (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(this) else @Suppress("DEPRECATION") MediaRecorder()).apply {
                setAudioSource(MediaRecorder.AudioSource.MIC)
                setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                setAudioSamplingRate(44100)
                setAudioEncodingBitRate(128000)
                setOutputFile(outFile.absolutePath)
                prepare()
                start()
            }
            isSafetyRecording = true
        } catch (_: Exception) {
            isSafetyRecording = false
        }
    }

    private fun stopSafetyRecording() {
        try {
            if (isSafetyRecording) {
                safetyRecorder?.stop()
                safetyRecorder?.release()
                safetyRecorder = null
                isSafetyRecording = false
            }
        } catch (_: Exception) {
            isSafetyRecording = false
        }
    }
"""
    bg = bg.replace("    private fun startForegroundNotification() {", safety_methods + "\n    private fun startForegroundNotification() {")

    # Add offline voice triggers for Safety Recording
    old_offline = """        if (c.contains("study mode")) {"""
    new_offline = """        if (c.contains("safety recording on") || c.contains("self defence recording") || c.contains("start safety recording") || c.contains("recording shuru")) {
            startSafetyRecording()
            speak("Self defence audio recording shuru ho gayi hai aur Downloads folder mein save hogi.")
            return true
        }
        if (c.contains("safety recording off") || c.contains("stop safety recording") || c.contains("recording band")) {
            stopSafetyRecording()
            speak("Self defence recording save karke band kar di gayi hai.")
            return true
        }
        if (c.contains("study mode")) {"""
    bg = bg.replace(old_offline, new_offline)
    bg = bg.replace("mediaPlayer?.release()", "stopSafetyRecording()\n        mediaPlayer?.release()")

with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "w", encoding="utf-8") as f:
    f.write(bg)

# 2. Fix MainActivity.kt DeviceAdmin putExtra cast & add UI Safety Recorder toggle
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

ma = ma.replace(
    'putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp)',
    'putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp as android.os.Parcelable)'
)

if "toggleSafetyRecorder" not in ma:
    ma = ma.replace(
        "private var isRecordingSample = false",
        "private var isRecordingSample = false\n    private var safetyRecorderFg: MediaRecorder? = null\n    private var isSafetyRecordingFg = false"
    )
    fg_safety = """        @JavascriptInterface
        fun toggleSafetyRecorder(): String {
            return try {
                if (!isSafetyRecordingFg) {
                    val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Saahin_Safety_Recordings")
                    if (!dir.exists()) dir.mkdirs()
                    val outFile = File(dir, "Safety_${System.currentTimeMillis()}.m4a")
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
                    "STOPPED"
                }
            } catch (e: Exception) {
                isSafetyRecordingFg = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun openAntiTheftAdmin() {"""
    ma = ma.replace("        @JavascriptInterface\n        fun openAntiTheftAdmin() {", fg_safety)

with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "w", encoding="utf-8") as f:
    f.write(ma)

# 3. Add Self-Defence Recorder Button in index.html Settings Modal
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

if "toggleSafetyRecUI" not in html:
    safety_btn = """  <button class="drawer-btn" id="safetyRecBtn" onclick="toggleSafetyRecUI()">
    <svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="3"/></svg>
    <span id="safetyRecLabel">4. Self-Defence Audio Recorder (OFF)</span>
  </button>"""
    html = html.replace(
        '<button class="save-primary" onclick="saveSettings()">Save &amp; Sync All Settings</button>',
        safety_btn + '\n  <button class="save-primary" onclick="saveSettings()">Save &amp; Sync All Settings</button>'
    )
    safety_js = """function toggleSafetyRecUI() {
  if (!window.AndroidBridge || !AndroidBridge.toggleSafetyRecorder) return;
  const res = AndroidBridge.toggleSafetyRecorder();
  const lbl = document.getElementById('safetyRecLabel');
  const btn = document.getElementById('safetyRecBtn');
  if (res === 'STARTED') {
    lbl.textContent = '4. Self-Defence Audio Recorder (RECORDING...)';
    btn.style.borderColor = '#f43f5e';
    btn.style.color = '#f43f5e';
  } else if (res === 'STOPPED') {
    lbl.textContent = '4. Self-Defence Audio Recorder (Saved in Downloads)';
    btn.style.borderColor = '#10b981';
    btn.style.color = '#10b981';
  } else {
    alert(res);
  }
}
function saveSettings() {"""
    html = html.replace("function saveSettings() {", safety_js)

with open("app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("✅ Build fix & Self-Defence Audio Recorder applied!")
