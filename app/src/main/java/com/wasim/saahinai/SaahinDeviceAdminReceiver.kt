package com.wasim.saahinai

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.Ringtone
import android.media.RingtoneManager
import android.os.Build
import android.os.UserHandle
import android.speech.tts.TextToSpeech
import android.widget.Toast
import java.util.Locale

class SaahinDeviceAdminReceiver : DeviceAdminReceiver() {

    companion object {
        var activeRingtone: Ringtone? = null
        var alertTts: TextToSpeech? = null

        fun stopAlarm() {
            try {
                activeRingtone?.stop()
                activeRingtone = null
                alertTts?.stop()
                alertTts?.shutdown()
                alertTts = null
            } catch (_: Exception) {}
        }
    }

    override fun onPasswordFailed(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordFailed(context, intent, user)
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val failedCount = dpm.currentFailedPasswordAttempts

        if (failedCount >= 3) {
            try {
                // Capture both Front & Back camera photos silently
                val camIntent = Intent(context.applicationContext, IntruderCameraActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.applicationContext.startActivity(camIntent)

                val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                am.setStreamVolume(AudioManager.STREAM_ALARM, am.getStreamMaxVolume(AudioManager.STREAM_ALARM), 0)
                am.setStreamVolume(AudioManager.STREAM_MUSIC, am.getStreamMaxVolume(AudioManager.STREAM_MUSIC), 0)

                if (activeRingtone?.isPlaying != true) {
                    val alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
                        ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE)
                    activeRingtone = RingtoneManager.getRingtone(context.applicationContext, alarmUri)
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                        activeRingtone?.isLooping = true
                    }
                    activeRingtone?.audioAttributes = AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                    activeRingtone?.play()
                }

                alertTts = TextToSpeech(context.applicationContext) { status ->
                    if (status == TextToSpeech.SUCCESS) {
                        alertTts?.setLanguage(Locale("hi", "IN"))
                        alertTts?.setPitch(1.2f)
                        alertTts?.speak(
                            "Savdhaan! Teen baar galat password dala gaya hai. Aage aur peechhe ke camera se photo capture ho gayi hai.",
                            TextToSpeech.QUEUE_FLUSH,
                            null,
                            "theft_alert"
                        )
                    }
                }
            } catch (_: Exception) {}
            Toast.makeText(context, "ANTI-THEFT: Front & Back Photo Saved in Gallery > Saahin_Intruder!", Toast.LENGTH_LONG).show()
        }
    }

    override fun onPasswordSucceeded(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordSucceeded(context, intent, user)
        stopAlarm()
    }
}
