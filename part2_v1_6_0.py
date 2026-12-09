def write_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

with open("app/src/main/AndroidManifest.xml", "r", encoding="utf-8") as f:
    manifest = f.read()

if "SaahinAntiTheftService" not in manifest:
    manifest = manifest.replace(
        "</application>",
        """
        <service
            android:name=".SaahinAntiTheftService"
            android:exported="false" />
    </application>"""
    )
    write_file("app/src/main/AndroidManifest.xml", manifest)

with open("app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt", "r", encoding="utf-8") as f:
    acc = f.read()

old_stage3 = """            3 -> {
                if (clickOrTapFirstVideo(root)) {
                    stage = 0
                    runPostActionsChain()
                    return
                }
                if (attempts >= 5) {
                    val dm = resources.displayMetrics
                    tapAtCoordinates(dm.widthPixels * 0.5f, dm.heightPixels * 0.35f)
                    stage = 0
                    runPostActionsChain()
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 800)
            }"""

new_stage3 = """            3 -> {
                val dm = resources.displayMetrics
                if (clickOrTapFirstVideo(root)) {
                    stage = 0
                    runPostActionsChain()
                    return
                }
                if (attempts >= 3) {
                    tapAtCoordinates(dm.widthPixels * 0.5f, dm.heightPixels * 0.44f)
                    stage = 0
                    runPostActionsChain()
                    return
                }
                handler.postDelayed({ runAutomationStep() }, 850)
            }"""

acc = acc.replace(old_stage3, new_stage3)
write_file("app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt", acc)

with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

if "toggleVoicePrintEnrollment" not in ma:
    ma = ma.replace(
        "private var isMicBusy = false",
        "private var isMicBusy = false\n    private var voicePrintRecorder: MediaRecorder? = null\n    private var isRecordingVoicePrint = false"
    )
    vp_bridge = """        @JavascriptInterface
        fun toggleVoicePrintEnrollment(): String {
            return try {
                val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
                if (!isRecordingVoicePrint) {
                    val outFile = File(filesDir, "aasim_voice_print.m4a")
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
                    prefs.edit().putBoolean("voice_lock_enrolled", true).apply()
                    "ENROLLED"
                }
            } catch (e: Exception) {
                isRecordingVoicePrint = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun setVoiceLockEnabled(enabled: Boolean) {
            getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE).edit().putBoolean("voice_lock_enabled", enabled).apply()
        }

        @JavascriptInterface
        fun toggleSafetyRecorder(): String {"""
    ma = ma.replace("        @JavascriptInterface\n        fun toggleSafetyRecorder(): String {", vp_bridge)
    write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

print("Part 2 Done!")
