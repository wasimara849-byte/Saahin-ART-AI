anti_theft_kt = r'''package com.wasim.saahinai

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.media.Ringtone
import android.media.RingtoneManager
import android.os.UserHandle
import android.widget.Toast

class SaahinDeviceAdminReceiver : DeviceAdminReceiver() {

    companion object {
        var activeRingtone: Ringtone? = null

        fun stopAlarm() {
            try {
                activeRingtone?.stop()
                activeRingtone = null
            } catch (_: Exception) {}
        }
    }

    override fun onPasswordFailed(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordFailed(context, intent, user)
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val failedCount = dpm.currentFailedPasswordAttempts

        if (failedCount >= 3) {
            try {
                val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                val maxVol = am.getStreamMaxVolume(AudioManager.STREAM_ALARM)
                am.setStreamVolume(AudioManager.STREAM_ALARM, maxVol, 0)
                if (activeRingtone?.isPlaying != true) {
                    val alarmUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
                    activeRingtone = RingtoneManager.getRingtone(context, alarmUri)
                    activeRingtone?.play()
                }
            } catch (_: Exception) {}
            Toast.makeText(context, "ALERT: 3 Galat Password! Unlock karke alarm band karein.", Toast.LENGTH_LONG).show()
        }
    }

    override fun onPasswordSucceeded(context: Context, intent: Intent, user: UserHandle) {
        super.onPasswordSucceeded(context, intent, user)
        // Sahi password/PIN dalte hi alarm turant off ho jayega
        stopAlarm()
    }
}
'''

with open("app/src/main/java/com/wasim/saahinai/SaahinDeviceAdminReceiver.kt", "w", encoding="utf-8") as f:
    f.write(anti_theft_kt)

with open("app/src/main/AndroidManifest.xml", "r", encoding="utf-8") as f:
    manifest = f.read()

if "ACTION_PASSWORD_SUCCEEDED" not in manifest:
    manifest = manifest.replace(
        '<action android:name="android.app.action.ACTION_PASSWORD_FAILED" />',
        '<action android:name="android.app.action.ACTION_PASSWORD_FAILED" />\n                <action android:name="android.app.action.ACTION_PASSWORD_SUCCEEDED" />'
    )
    with open("app/src/main/AndroidManifest.xml", "w", encoding="utf-8") as f:
        f.write(manifest)

print("✅ Auto-stop alarm on correct unlock added!")
