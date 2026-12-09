import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
for vc in ["versionCode 15", "versionCode 16"]:
    gradle = gradle.replace(vc, "versionCode 17")
for vn in ['versionName "1.4.0"', 'versionName "1.5.0"']:
    gradle = gradle.replace(vn, 'versionName "1.6.0"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    for v in ["v1.4.0", "v1.5.0"]:
        wf = wf.replace(v, "v1.6.0")
    write_file(wf_path, wf)

voice_engine_kt = r'''package com.wasim.saahinai

import android.content.Context
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import java.util.Locale

object SaahinVoiceEngine {

    fun applyVoice(context: Context, tts: TextToSpeech?) {
        if (tts == null) return
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "hi_saahin") ?: "hi_saahin"
        val voices = try { tts.voices?.toList() ?: emptyList() } catch (_: Exception) { emptyList() }

        fun pickIndianVoice(hints: List<String>, fallbackLang: String): Voice? {
            for (h in hints) {
                val found = voices.firstOrNull { it.name.contains(h, true) }
                if (found != null) return found
            }
            return voices.firstOrNull {
                it.locale.language.equals(fallbackLang, true) &&
                it.locale.country.equals("IN", true) &&
                !it.name.contains("male", true)
            } ?: voices.firstOrNull { it.locale.language.equals(fallbackLang, true) }
        }

        when (preset) {
            "hi_saahin" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hia", "hi-in-x-hie"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.16f)
                tts.setSpeechRate(1.00f)
            }
            "hi_mehnaz" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hic", "hi-in-x-hid"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.26f)
                tts.setSpeechRate(0.95f)
            }
            "hi_noor" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hic", "hi-in-x-hia"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.34f)
                tts.setSpeechRate(0.98f)
            }
            "hi_zoya" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hia", "hi-in-x-hic"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.04f)
                tts.setSpeechRate(0.90f)
            }
            "hi_kavya" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hic", "hi-in-x-hia"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.38f)
                tts.setSpeechRate(1.04f)
            }
            "hi_aanya" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hia", "hi-in-x-hie"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.22f)
                tts.setSpeechRate(1.05f)
            }
            "in_neerja" -> {
                tts.language = Locale("en", "IN")
                pickIndianVoice(listOf("en-in-x-ena", "en-in-x-enc"), "en")?.let { tts.voice = it }
                tts.setPitch(1.18f)
                tts.setSpeechRate(0.98f)
            }
            "in_priya" -> {
                tts.language = Locale("en", "IN")
                pickIndianVoice(listOf("en-in-x-enc", "en-in-x-ene"), "en")?.let { tts.voice = it }
                tts.setPitch(1.28f)
                tts.setSpeechRate(1.02f)
            }
            "ur_uzma" -> {
                tts.language = Locale("ur", "PK")
                pickIndianVoice(listOf("ur-pk-x", "hi-in-x-hic"), "ur")?.let { tts.voice = it }
                tts.setPitch(1.20f)
                tts.setSpeechRate(0.94f)
            }
            "hi_calm" -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hia"), "hi")?.let { tts.voice = it }
                tts.setPitch(0.96f)
                tts.setSpeechRate(0.86f)
            }
            else -> {
                tts.language = Locale("hi", "IN")
                pickIndianVoice(listOf("hi-in-x-hia"), "hi")?.let { tts.voice = it }
                tts.setPitch(1.16f)
                tts.setSpeechRate(1.00f)
            }
        }
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", voice_engine_kt)

anti_theft_service_kt = r'''package com.wasim.saahinai

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.Ringtone
import android.media.RingtoneManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.speech.tts.TextToSpeech
import androidx.core.app.NotificationCompat
import java.util.Locale

class SaahinAntiTheftService : Service() {

    private var ringtone: Ringtone? = null
    private var tts: TextToSpeech? = null
    private val handler = Handler(Looper.getMainLooper())
    private var isAlarmActive = false

    private val unlockReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == Intent.ACTION_USER_PRESENT) {
                stopSelf()
            }
        }
    }

    private val sirenKeepAlive = object : Runnable {
        override fun run() {
            if (!isAlarmActive) return
            try {
                val am = getSystemService(Context.AUDIO_SERVICE) as AudioManager
                am.setStreamVolume(AudioManager.STREAM_ALARM, am.getStreamMaxVolume(AudioManager.STREAM_ALARM), 0)
                am.setStreamVolume(AudioManager.STREAM_MUSIC, am.getStreamMaxVolume(AudioManager.STREAM_MUSIC), 0)
                if (ringtone?.isPlaying != true) {
                    ringtone?.play()
                }
            } catch (_: Exception) {}
            handler.postDelayed(this, 1400)
        }
    }

    override fun onCreate() {
        super.onCreate()
        registerReceiver(unlockReceiver, IntentFilter(Intent.ACTION_USER_PRESENT))
        val channelId = "saahin_antitheft_channel"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(channelId, "Saahin Anti-Theft Alarm", NotificationManager.IMPORTANCE_HIGH)
            getSystemService(NotificationManager::class.java)?.createNotificationChannel(ch)
        }
        val notif: Notification = NotificationCompat.Builder(this, channelId)
            .setContentTitle("ANTI-THEFT ALERT ACTIVE")
            .setContentText("Unlock phone with correct PIN/Fingerprint to stop alarm")
            .setSmallIcon(R.drawable.ic_saahin_logo)
            .setOngoing(true)
            .build()
        startForeground(2002, notif)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!isAlarmActive) {
            isAlarmActive = true
            startSirenAndVoice()
        }
        return START_STICKY
    }

    private fun startSirenAndVoice() {
        try {
            val alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
                ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)
            ringtone = RingtoneManager.getRingtone(applicationContext, alarmUri)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                ringtone?.isLooping = true
            }
            ringtone?.audioAttributes = AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ALARM)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build()
            ringtone?.play()
            handler.post(sirenKeepAlive)

            tts = TextToSpeech(applicationContext) { status ->
                if (status == TextToSpeech.SUCCESS) {
                    tts?.setLanguage(Locale("hi", "IN"))
                    tts?.setPitch(1.18f)
                    tts?.speak(
                        "Savdhaan! Teen baar galat password dala gaya hai. Aage aur peechhe ke camera se photo capture ho gayi hai.",
                        TextToSpeech.QUEUE_FLUSH,
                        null,
                        "antitheft_voice"
                    )
                }
            }
        } catch (_: Exception) {}
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        isAlarmActive = false
        handler.removeCallbacksAndMessages(null)
        try { unregisterReceiver(unlockReceiver) } catch (_: Exception) {}
        try {
            ringtone?.stop()
            tts?.stop()
            tts?.shutdown()
        } catch (_: Exception) {}
        super.onDestroy()
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinAntiTheftService.kt", anti_theft_service_kt)

anti_theft_receiver_kt = r'''package com.wasim.saahinai

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.UserHandle

class SaahinDeviceAdminReceiver : DeviceAdminReceiver() {

    override fun onPasswordFailed(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordFailed(context, intent, user)
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val failedCount = dpm.currentFailedPasswordAttempts

        if (failedCount >= 3) {
            try {
                val svcIntent = Intent(context.applicationContext, SaahinAntiTheftService::class.java)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    context.applicationContext.startForegroundService(svcIntent)
                } else {
                    context.applicationContext.startService(svcIntent)
                }

                val camIntent = Intent(context.applicationContext, IntruderCameraActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.applicationContext.startActivity(camIntent)
            } catch (_: Exception) {}
        }
    }

    override fun onPasswordSucceeded(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordSucceeded(context, intent, user)
        context.applicationContext.stopService(Intent(context.applicationContext, SaahinAntiTheftService::class.java))
    }
}
'''
write_file("app/src/main/java/com/wasim/saahinai/SaahinDeviceAdminReceiver.kt", anti_theft_receiver_kt)
print("Part 1 Done!")
