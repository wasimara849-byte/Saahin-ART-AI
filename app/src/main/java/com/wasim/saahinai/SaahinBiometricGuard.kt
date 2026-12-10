package com.wasim.saahinai

import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.math.sqrt

object SaahinBiometricGuard {

    @Volatile
    private var isRecordingSample = false

    fun enrollVoicePrint(context: Context, onProgress: (Int) -> Unit, onComplete: (Boolean, String) -> Unit) {
        if (isRecordingSample) return
        isRecordingSample = true

        thread {
            val sampleRate = 16000
            val bufSize = AudioRecord.getMinBufferSize(
                sampleRate,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT
            ).coerceAtLeast(2048)

            var recorder: AudioRecord? = null
            try {
                recorder = AudioRecord(
                    MediaRecorder.AudioSource.VOICE_RECOGNITION,
                    sampleRate,
                    AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT,
                    bufSize
                )
                recorder.startRecording()
                val buffer = ShortArray(bufSize / 2)
                var totalZeroCrossings = 0L
                var totalEnergy = 0.0
                var activeFrames = 0

                val startTime = System.currentTimeMillis()
                val durationMs = 10000L // 10 seconds for A-to-Z recitation

                while (isRecordingSample && (System.currentTimeMillis() - startTime) < durationMs) {
                    val elapsed = System.currentTimeMillis() - startTime
                    onProgress(((elapsed * 100) / durationMs).toInt().coerceIn(0, 100))
                    val read = recorder.read(buffer, 0, buffer.size)
                    if (read > 1) {
                        var sumSq = 0.0
                        var zc = 0
                        for (i in 1 until read) {
                            sumSq += buffer[i].toDouble() * buffer[i].toDouble()
                            if ((buffer[i - 1] >= 0 && buffer[i] < 0) || (buffer[i - 1] < 0 && buffer[i] >= 0)) {
                                zc++
                            }
                        }
                        val rms = sqrt(sumSq / read)
                        if (rms > 350.0) {
                            totalEnergy += rms
                            totalZeroCrossings += zc
                            activeFrames++
                        }
                    }
                }

                isRecordingSample = false
                try { recorder.stop(); recorder.release() } catch (_: Exception) {}

                if (activeFrames < 12) {
                    onComplete(false, "Aawaz saaf nahi aayi. Kripya A se Z tak zor se padhein.")
                    return@thread
                }

                val avgZcr = (totalZeroCrossings.toDouble() / activeFrames).toFloat()
                val avgRms = (totalEnergy / activeFrames).toFloat()

                val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
                prefs.edit()
                    .putBoolean("voice_bio_enabled", true)
                    .putFloat("voice_bio_zcr", avgZcr)
                    .putFloat("voice_bio_rms", avgRms)
                    .apply()

                onComplete(true, "Aasim ka A-to-Z Voice Print save ho gaya hai! Stranger Guard ON.")
            } catch (e: Exception) {
                isRecordingSample = false
                try { recorder?.release() } catch (_: Exception) {}
                onComplete(false, "Mic error: ${e.message}")
            }
        }
    }

    fun stopEnrollment() {
        isRecordingSample = false
    }

    fun isAasimVoice(context: Context, liveZcr: Float, liveRms: Float): Boolean {
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        if (!prefs.getBoolean("voice_bio_enabled", false)) return true
        val savedZcr = prefs.getFloat("voice_bio_zcr", -1f)
        val savedRms = prefs.getFloat("voice_bio_rms", -1f)
        if (savedZcr <= 0f || savedRms <= 0f) return true

        val zcrDiffRatio = abs(liveZcr - savedZcr) / savedZcr
        val rmsDiffRatio = abs(liveRms - savedRms) / savedRms
        return zcrDiffRatio <= 0.42f && rmsDiffRatio <= 0.65f
    }
}
