package com.wasim.saahinai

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
                    try { speechRecognizer?.cancel() } catch (_: Exception) {}; scheduleRestart(6500)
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
