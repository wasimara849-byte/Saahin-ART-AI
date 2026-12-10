with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

if "getSecurityStatusesJson" not in ma:
    bridge_code = """        @JavascriptInterface
        fun getSecurityStatusesJson(): String {
            val dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
            val comp = ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
            val antiTheftOn = dpm.isAdminActive(comp)
            val accOn = SaahinAccessibilityService.instance != null
            val enabledListeners = Settings.Secure.getString(contentResolver, "enabled_notification_listeners") ?: ""
            val notifOn = enabledListeners.contains(packageName)
            val obj = JSONObject()
            obj.put("antiTheft", antiTheftOn)
            obj.put("accessibility", accOn)
            obj.put("notification", notifOn)
            return obj.toString()
        }

        @JavascriptInterface
        fun disableAntiTheftAdmin() {
            try {
                val dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
                val comp = ComponentName(this@MainActivity, SaahinDeviceAdminReceiver::class.java)
                if (dpm.isAdminActive(comp)) dpm.removeActiveAdmin(comp)
                stopService(Intent(this@MainActivity, SaahinAntiTheftService::class.java))
                runOnUiThread { Toast.makeText(this@MainActivity, "Anti-Theft OFF kar diya gaya hai.", Toast.LENGTH_SHORT).show() }
            } catch (_: Exception) {}
        }

        @JavascriptInterface
        fun recordAndCloneVoice(voiceName: String): String {
            return try {
                val outFile = File(cacheDir, "clone_sample.m4a")
                if (!isRecordingVoicePrint) {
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
                    val cleanName = voiceName.trim().ifEmpty { "Cloned Voice" }
                    SaahinVoiceEngine.cloneVoiceOnElevenLabs(this@MainActivity, cleanName, outFile) { ok, res ->
                        runOnUiThread {
                            if (ok) runJs("onVoiceClonedSuccess(${JSONObject.quote(cleanName)}, ${JSONObject.quote(res)})")
                            else runJs("onVoiceClonedError(${JSONObject.quote(res)})")
                        }
                    }
                    "CLONING"
                }
            } catch (e: Exception) {
                isRecordingVoicePrint = false
                "ERROR: ${e.message}"
            }
        }

        @JavascriptInterface
        fun openAntiTheftAdmin() {"""
    ma = ma.replace("        @JavascriptInterface\n        fun openAntiTheftAdmin() {", bridge_code)
    with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "w", encoding="utf-8") as f:
        f.write(ma)

with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace("v1.9.0", "v2.0.0")

old_dropdown = """  sel.innerHTML = `
    <option value="el_aria">1. Aria Express (ElevenLabs Expressive)</option>
    <option value="el_rachel">2. 11Labs Classic (Rachel Warm Female)</option>
    <option value="local_hi">3. Local Voice (Offline Hindi Female)</option>
  `;"""

new_dropdown = """  sel.innerHTML = `
    <option value="el_tara">1. Tara (Original Indian Hindi Female)</option>
    <option value="el_nishi">2. Nishi (Original Indian Soft Female)</option>
    <option value="el_monika">3. Monika Sogam (Original Indian Expressive)</option>
    <option value="el_aria">4. Aria Express (ElevenLabs Expressive)</option>
    <option value="el_rachel">5. 11Labs Classic (Rachel Warm Female)</option>
    <option value="local_hi">6. Local Voice (Offline Hindi Female)</option>
  `;"""

html = html.replace(old_dropdown, new_dropdown)
html = html.replace("localStorage.getItem('saahin_voice_preset') || 'el_aria'", "localStorage.getItem('saahin_voice_preset') || 'el_tara'")
html = html.replace("sel.value = 'el_aria';", "sel.value = 'el_tara';")

# Auto-refresh permission badges every 1.2s while Settings modal is open so turning ON/OFF updates immediately
if "setInterval(() => { if (document.getElementById('settingsModal').classList.contains('open')) refreshSecurityStatuses(); }, 1200);" not in html:
    html = html.replace(
        "window.addEventListener('focus', refreshSecurityStatuses);",
        "window.addEventListener('focus', refreshSecurityStatuses);\nsetInterval(() => { if (document.getElementById('settingsModal').classList.contains('open')) refreshSecurityStatuses(); }, 1200);"
    )

with open("app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Part 2 v2.0.0 Done!")
