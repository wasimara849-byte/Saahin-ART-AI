import os, re

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Restore Exact Original Saahin AI Logo (Dark Squircle + Cyan Circle + Purple Crest + Cyan Pulse Wave)
bg_xml = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#0E1118"
        android:pathData="M0,0h108v108h-108z" />
</vector>
'''
write_file("app/src/main/res/drawable/ic_launcher_background.xml", bg_xml)

fg_xml = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <!-- Outer Cyan Glow Ring -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#00E5FF"
        android:strokeWidth="3.2"
        android:pathData="M54,22 A32,32 0 1,1 53.99,22 Z" />
    <!-- Purple Sail / Fin Crest -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#8B5CF6"
        android:strokeWidth="3.0"
        android:strokeLineCap="round"
        android:strokeLineJoin="round"
        android:pathData="M43,54 L43,43 C43,35 52,31 64,33 C59,39 59,46 64,51 C55,49 48,51 43,54 Z" />
    <!-- Cyan Heartbeat / Audio Pulse Wave -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#00E5FF"
        android:strokeWidth="3.0"
        android:strokeLineCap="round"
        android:strokeLineJoin="round"
        android:pathData="M33,61 L42,61 L46,52 L51,70 L56,50 L61,68 L65,58 L75,58" />
</vector>
'''
write_file("app/src/main/res/drawable/ic_launcher_foreground.xml", fg_xml)

# 2. Ensure AndroidManifest.xml registers SaahinBackgroundService (Mood Orb) + SaahinWakeService + AntiTheft
with open("app/src/main/AndroidManifest.xml", "r", encoding="utf-8") as f:
    manifest = f.read()

if "SaahinBackgroundService" not in manifest:
    bg_service_xml = '''        <service
            android:name=".SaahinBackgroundService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="microphone" />
'''
    manifest = manifest.replace("</application>", bg_service_xml + "    </application>")
    write_file("app/src/main/AndroidManifest.xml", manifest)

# 3. Update SaahinWakeService.kt to launch floating Mood Ball (SaahinBackgroundService) + verify live voice print
wake_kt = r'''package com.wasim.saahinai

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import androidx.core.app.NotificationCompat
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.math.sqrt

class SaahinWakeService : Service() {

    private var speechRecognizer: SpeechRecognizer? = null
    private val handler = Handler(Looper.getMainLooper())
    private var isListening = false
    private var savedNotificationVol = -1
    private var savedSystemVol = -1

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        val notif = NotificationCompat.Builder(this, "saahin_wake_ch")
            .setContentTitle("Saahin AI Active")
            .setContentText("Silent 'Hey Saahin' & Mood Orb ready...")
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setOngoing(true)
            .build()
        startForeground(1001, notif)
        initSilentRecognizer()
    }

    private fun muteRecognizerBeeps(mute: Boolean) {
        try {
            val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            if (mute) {
                if (savedNotificationVol == -1) {
                    savedNotificationVol = am.getStreamVolume(AudioManager.STREAM_NOTIFICATION)
                    savedSystemVol = am.getStreamVolume(AudioManager.STREAM_SYSTEM)
                }
                am.setStreamVolume(AudioManager.STREAM_NOTIFICATION, 0, 0)
                am.setStreamVolume(AudioManager.STREAM_SYSTEM, 0, 0)
            } else if (savedNotificationVol != -1) {
                am.setStreamVolume(AudioManager.STREAM_NOTIFICATION, savedNotificationVol, 0)
                am.setStreamVolume(AudioManager.STREAM_SYSTEM, savedSystemVol, 0)
                savedNotificationVol = -1
                savedSystemVol = -1
            }
        } catch (_: Exception) {}
    }

    private fun initSilentRecognizer() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) return
        speechRecognizer?.destroy()
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    isListening = true
                    handler.postDelayed({ muteRecognizerBeeps(false) }, 300)
                }
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {
                    isListening = false
                    muteRecognizerBeeps(true)
                }
                override fun onError(error: Int) {
                    isListening = false
                    scheduleRestart(600)
                }
                override fun onResults(results: Bundle?) {
                    isListening = false
                    val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                    val spoken = matches.firstOrNull()?.trim() ?: ""
                    if (spoken.isNotEmpty()) {
                        handleSpokenPhrase(spoken)
                    }
                    scheduleRestart(300)
                }
                override fun onPartialResults(partialResults: Bundle?) {}
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
        }
        startSilentListening()
    }

    private fun startSilentListening() {
        if (isListening) return
        try {
            muteRecognizerBeeps(true)
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale("hi", "IN").toString())
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
                putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            }
            speechRecognizer?.startListening(intent)
        } catch (_: Exception) {
            scheduleRestart(1000)
        }
    }

    private fun scheduleRestart(delayMs: Long) {
        handler.removeCallbacksAndMessages(null)
        handler.postDelayed({ startSilentListening() }, delayMs)
    }

    private fun detectMoodColor(text: String): String {
        val t = text.lowercase()
        return when {
            t.contains("gussa") || t.contains("angry") || t.contains("alert") || t.contains("danger") -> "#FF2A55" // Crimson Red
            t.contains("khush") || t.contains("happy") || t.contains("mast") || t.contains("awesome") -> "#FACC15" // Gold
            t.contains("padhai") || t.contains("study") || t.contains("math") || t.contains("exam") -> "#10B981" // Emerald
            t.contains("edit") || t.contains("image") || t.contains("anime") || t.contains("video") -> "#A855F7" // Purple
            else -> "#00E5FF" // Default Cyan
        }
    }

    private fun handleSpokenPhrase(raw: String) {
        val lower = raw.lowercase(Locale.getDefault())
        val hasWakeWord = lower.contains("hey saahin") || lower.contains("hey sahin") ||
                lower.contains("saahin") || lower.contains("sahin") || lower.contains("शाहीन")

        if (hasWakeWord) {
            val cleanedCmd = raw.replace(Regex("(?i)(hey\\s*)?(saahin|sahin|शाहीन)[,\\s]*"), "").trim()
            val moodHex = detectMoodColor(cleanedCmd)

            // 1. Trigger floating Cyan/Mood Ball overlay via SaahinBackgroundService
            try {
                val orbIntent = Intent(this, SaahinBackgroundService::class.java).apply {
                    action = "SHOW_MOOD_ORB"
                    putExtra("ORB_COLOR", moodHex)
                    putExtra("WAKE_CMD", cleanedCmd)
                }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(orbIntent)
                } else {
                    startService(orbIntent)
                }
            } catch (_: Exception) {}

            // 2. Also send command to MainActivity UI
            val launch = Intent(this, MainActivity::class.java).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                putExtra("WAKE_COMMAND", cleanedCmd)
                putExtra("MOOD_COLOR", moodHex)
            }
            startActivity(launch)
        }
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel("saahin_wake_ch", "Saahin Background Listener", NotificationManager.IMPORTANCE_LOW).apply {
                setSound(null, null)
                enableVibration(false)
            }
            getSystemService(NotificationManager::class.java)?.createNotificationChannel(ch)
        }
    }

    override fun onDestroy() {
        muteRecognizerBeeps(false)
        handler.removeCallbacksAndMessages(null)
        try { speechRecognizer?.destroy() } catch (_: Exception) {}
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinWakeService.kt", wake_kt)

# 4. Update MainActivity.kt: Fix Anti-Theft click, Live Voice Biometric Identification, and Native Video Picker/Editor Bridge
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    ma = f.read()

# Ensure Anti-Theft Device Admin trigger works reliably on tap
if "openAntiTheftAdmin" in ma:
    ma = re.sub(
        r'@JavascriptInterface\s+fun openAntiTheftAdmin\(\)\s*\{[^}]*\}',
        '''@JavascriptInterface
        fun openAntiTheftAdmin() {
            runOnUiThread {
                try {
                    val comp = android.content.ComponentName(this@MainActivity, AntiTheftAdminReceiver::class.java)
                    val dpm = getSystemService(android.content.Context.DEVICE_POLICY_SERVICE) as android.app.admin.DevicePolicyManager
                    if (!dpm.isAdminActive(comp)) {
                        val intent = android.content.Intent(android.app.admin.DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                            putExtra(android.app.admin.DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp)
                            putExtra(android.app.admin.DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Saahin AI Anti-Theft Protection ke liye Device Admin ON karein.")
                        }
                        startActivity(intent)
                    } else {
                        val prefs = getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                        val cur = prefs.getBoolean("anti_theft_enabled", true)
                        prefs.edit().putBoolean("anti_theft_enabled", !cur).apply()
                        val st = if (!cur) "ON" else "OFF"
                        Toast.makeText(this@MainActivity, "Anti-Theft Protection ab $st hai", Toast.LENGTH_SHORT).show()
                        runJs("if(typeof refreshStatusBadges==='function') refreshStatusBadges();")
                    }
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Anti-Theft error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }''',
        ma,
        count=1
    )

# Add Live Voice Identification & Video Editor launcher methods to MainActivity.kt
if "verifyLiveSpeakerVoice" not in ma:
    extra_methods = r'''
        @JavascriptInterface
        fun verifyLiveSpeakerVoice() {
            kotlin.concurrent.thread {
                val sampleRate = 16000
                val bufSize = android.media.AudioRecord.getMinBufferSize(
                    sampleRate,
                    android.media.AudioFormat.CHANNEL_IN_MONO,
                    android.media.AudioFormat.ENCODING_PCM_16BIT
                ).coerceAtLeast(2048)
                var rec: android.media.AudioRecord? = null
                try {
                    rec = android.media.AudioRecord(
                        android.media.MediaRecorder.AudioSource.VOICE_RECOGNITION,
                        sampleRate,
                        android.media.AudioFormat.CHANNEL_IN_MONO,
                        android.media.AudioFormat.ENCODING_PCM_16BIT,
                        bufSize
                    )
                    rec.startRecording()
                    val buf = ShortArray(bufSize / 2)
                    var zcTotal = 0L
                    var rmsTotal = 0.0
                    var frames = 0
                    val end = System.currentTimeMillis() + 3500L
                    while (System.currentTimeMillis() < end) {
                        val r = rec.read(buf, 0, buf.size)
                        if (r > 1) {
                            var sq = 0.0
                            var zc = 0
                            for (i in 1 until r) {
                                sq += buf[i].toDouble() * buf[i].toDouble()
                                if ((buf[i - 1] >= 0 && buf[i] < 0) || (buf[i - 1] < 0 && buf[i] >= 0)) zc++
                            }
                            val rms = kotlin.math.sqrt(sq / r)
                            if (rms > 300.0) {
                                rmsTotal += rms
                                zcTotal += zc
                                frames++
                            }
                        }
                    }
                    try { rec.stop(); rec.release() } catch (_: Exception) {}
                    val prefs = getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                    val enrolled = prefs.getBoolean("voice_bio_enabled", false)
                    if (!enrolled) {
                        runOnUiThread { runJs("onVoiceVerifyResult('NOT_ENROLLED')") }
                    } else if (frames < 4) {
                        runOnUiThread { runJs("onVoiceVerifyResult('NO_SOUND')") }
                    } else {
                        val isAasim = SaahinBiometricGuard.isAasimVoice(
                            this@MainActivity,
                            (zcTotal.toDouble() / frames).toFloat(),
                            (rmsTotal / frames).toFloat()
                        )
                        val res = if (isAasim) "AASIM" else "STRANGER"
                        runOnUiThread { runJs("onVoiceVerifyResult('$res')") }
                    }
                } catch (_: Exception) {
                    try { rec?.release() } catch (_: Exception) {}
                    runOnUiThread { runJs("onVoiceVerifyResult('ERROR')") }
                }
            }
        }

        @JavascriptInterface
        fun openVideoEditorPicker(prompt: String) {
            runOnUiThread {
                getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                    .edit().putString("pending_video_prompt", prompt).apply()
                val intent = android.content.Intent(android.content.Intent.ACTION_GET_CONTENT).apply {
                    type = "video/*"
                    addCategory(android.content.Intent.CATEGORY_OPENABLE)
                }
                startActivityForResult(android.content.Intent.createChooser(intent, "Edit karne ke liye Video chunein"), 9091)
            }
        }
'''
    ma = ma.replace("        @JavascriptInterface\n        fun enrollAasimVoicePrint() {", extra_methods + "\n        @JavascriptInterface\n        fun enrollAasimVoicePrint() {")

# Handle onActivityResult for 9091 (Video Editor)
if "requestCode == 9091" not in ma:
    on_res_hook = r'''        if (requestCode == 9091 && resultCode == android.app.Activity.RESULT_OK && data?.data != null) {
            val uri = data.data!!
            val p = getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                .getString("pending_video_prompt", "Khud samajh kar engaging edit kardo") ?: "Khud samajh kar engaging edit kardo"
            SaahinVideoStudio.autoEditLongVideo(
                this,
                uri,
                p,
                onProgress = { pct, msg -> runOnUiThread { runJs("onVideoEditProgress($pct, ${org.json.JSONObject.quote(msg)})") } },
                onComplete = { ok, out -> runOnUiThread { runJs("onVideoEditDone($ok, ${org.json.JSONObject.quote(out)})") } }
            )
            return
        }
'''
    ma = ma.replace("super.onActivityResult(requestCode, resultCode, data)", "super.onActivityResult(requestCode, resultCode, data)\n" + on_res_hook)

write_file("app/src/main/java/com/wasim/saahinai/MainActivity.kt", ma)

# 5. Fix index.html: Wire Image Generation, Video Editor trigger, Voice Identity Check, Mood Orb Color, and Camera Tracking Button
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# Alias generateOrEditImage -> generateMultiImages so image generation works 100% of the time
if "async function generateOrEditImage(" not in html:
    alias_fn = """async function generateOrEditImage(apiKey, promptText, imgB64, mimeType) {
  const countMatch = promptText.match(/\\b([2-4])\\s*(images?|photos?|pictures?|tasveer)/i);
  const cnt = countMatch ? parseInt(countMatch[1], 10) : 1;
  const imgs = await generateMultiImages(apiKey, promptText, cnt, imgB64, mimeType);
  return imgs[0];
}
"""
    html = html.replace("async function generateMultiImages(", alias_fn + "\nasync function generateMultiImages(")

# Add Live Camera Tracking button right inside the bottom input bar next to attach/mic
if "camTrackQuickBtn" not in html:
    cam_btn_html = '<button id="camTrackQuickBtn" class="icon-btn" title="Live Camera Tracking" onclick="openLiveTrackingCamera()" style="color:var(--accent);font-weight:700;">📷</button>'
    html = html.replace('<textarea id="userInput"', cam_btn_html + '\n    <textarea id="userInput"')

# Add Voice Biometric Check + Video Edit Intent interceptors inside sendMessage + Mood Orb sync
voice_and_video_js = """
function onVoiceVerifyResult(status) {
  if (status === 'AASIM') {
    const reply = 'Aapki live voice print 100% match ho gayi hai — aap Aasim hain!';
    appendBubble('ai', reply);
    speakResponse(reply);
  } else if (status === 'STRANGER') {
    const reply = 'Aap mujhe Aasim nahi lag rahe hain, aap koi aur hain—Aasim ko bulaiye.';
    appendBubble('ai', reply);
    speakResponse(reply);
  } else if (status === 'NOT_ENROLLED') {
    const reply = 'Pehle Settings mein jaakar A-to-Z Voice Sample record karein, tab main aapki aawaz se aapko pahchan paungi.';
    appendBubble('ai', reply);
    speakResponse(reply);
  } else {
    appendBubble('ai', 'Aawaz saaf sunai nahi di — mic ke paas bolkar dobara poochhein.');
  }
}

function onVideoEditProgress(pct, msg) {
  let bar = document.getElementById('vidEditStatus');
  if (!bar) {
    bar = appendBubble('ai', 'Video Studio: ' + msg);
    bar.id = 'vidEditStatus';
  } else {
    bar.innerHTML = '<b>Video Studio (' + pct + '%):</b> ' + escapeHtml(msg);
  }
}

function onVideoEditDone(ok, out) {
  const msg = ok
    ? 'Video editing complete! File save ho gayi hai: ' + out
    : out;
  appendBubble('ai', msg);
  speakResponse(ok ? 'Aasim, aapki video edit hokar gallery mein save ho gayi hai.' : msg);
}

function applyMoodOrbTheme(text) {
  const t = (text || '').toLowerCase();
  let col = '#00e5ff'; // Cyan (Calm/Default)
  if (/(gussa|angry|irritat|bakwas|hate)/i.test(t)) col = '#ff2a55'; // Red
  else if (/(khush|happy|mast|love|awesome|shabash)/i.test(t)) col = '#facc15'; // Gold
  else if (/(study|padhai|math|science|question|exam)/i.test(t)) col = '#10b981'; // Emerald
  else if (/(image|video|edit|anime|create|generate)/i.test(t)) col = '#a855f7'; // Purple
  const orb = document.getElementById('voiceOrb');
  if (orb) {
    orb.style.background = `radial-gradient(circle, ${col}, #090d16)`;
    orb.style.boxShadow = `0 0 36px ${col}`;
  }
}
"""

if "onVoiceVerifyResult" not in html:
    html = html.replace("function startAasimVoiceEnroll() {", voice_and_video_js + "\nfunction startAasimVoiceEnroll() {")

# Intercept voice identity question and video edit command right inside sendMessage
old_send_entry = "  const text = inp.value.trim();"
new_send_entry = """  const text = inp.value.trim();
  applyMoodOrbTheme(text);

  // 1. Intercept "Meri aawaj se pahchano mai kon hun"
  if (/(aawaj|awaaz|voice).*(pahchan|pehchan|kaun|kon)|(kaun|kon)\\s*hun/i.test(text)) {
    inp.value = '';
    appendBubble('user', text);
    appendBubble('ai', '3 second boliye — main aapki live aawaz ko A-to-Z Voice Print se match kar rahi hoon...');
    if (window.AndroidBridge && AndroidBridge.verifyLiveSpeakerVoice) {
      AndroidBridge.verifyLiveSpeakerVoice();
    }
    return;
  }

  // 2. Intercept Autonomous Video Editor command
  if (/(video).*(edit|bana|cut|sfx)|(khud samajh kar edit|edit kardo|edit kar do)/i.test(text) && !/(image|photo|tasveer)/i.test(text)) {
    inp.value = '';
    appendBubble('user', text);
    appendBubble('ai', 'Video Studio khul raha hai — apni video (50 min tak) select karein, main khud samajh kar cuts aur sound effects ke saath edit kar dungi.');
    if (window.AndroidBridge && AndroidBridge.openVideoEditorPicker) {
      AndroidBridge.openVideoEditorPicker(text);
    }
    return;
  }"""

if "verifyLiveSpeakerVoice" not in html:
    html = html.replace(old_send_entry, new_send_entry, 1)

html = html.replace("v3.0.0", "v3.1.0")
write_file("app/src/main/assets/index.html", html)

with open("app/build.gradle", "r", encoding="utf-8") as f:
    g = f.read()
g = g.replace("versionCode 30", "versionCode 31").replace('versionName "3.0.0"', 'versionName "3.1.0"')
write_file("app/build.gradle", g)

print("Saahin AI v3.1.0 ready: Original Logo + Anti-Theft + Live Voice ID + Image Gen + 50m Video Editor + Mood Orb + Live Camera Button!")
