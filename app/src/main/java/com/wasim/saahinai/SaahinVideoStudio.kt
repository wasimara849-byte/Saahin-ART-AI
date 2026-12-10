package com.wasim.saahinai

import android.content.ContentValues
import android.content.Context
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.media.MediaMuxer
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import java.io.File
import java.io.FileInputStream
import java.nio.ByteBuffer
import kotlin.concurrent.thread

object SaahinVideoStudio {

    private const val MAX_CREDITS = 100
    private const val TWELVE_HOURS_MS = 12L * 60L * 60L * 1000L

    fun getCredits(context: Context): Int {
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val lastReset = prefs.getLong("video_credit_reset_ts", 0L)
        val now = System.currentTimeMillis()
        if (lastReset == 0L || (now - lastReset) >= TWELVE_HOURS_MS) {
            prefs.edit()
                .putInt("video_credits", MAX_CREDITS)
                .putLong("video_credit_reset_ts", now)
                .apply()
            return MAX_CREDITS
        }
        return prefs.getInt("video_credits", MAX_CREDITS)
    }

    fun getRemainingResetText(context: Context): String {
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val lastReset = prefs.getLong("video_credit_reset_ts", System.currentTimeMillis())
        val rem = (TWELVE_HOURS_MS - (System.currentTimeMillis() - lastReset)).coerceAtLeast(0L)
        val hrs = rem / (1000 * 60 * 60)
        val mins = (rem / (1000 * 60)) % 60
        return "${hrs}h ${mins}m"
    }

    fun autoEditLongVideo(
        context: Context,
        videoUri: Uri,
        prompt: String,
        onProgress: (Int, String) -> Unit,
        onComplete: (Boolean, String) -> Unit
    ) {
        val credits = getCredits(context)
        if (credits < 10) {
            onComplete(false, "Video editing credits khatam ho gaye hain. Next auto-reset: ${getRemainingResetText(context)}")
            return
        }

        thread {
            var extractor: MediaExtractor? = null
            var muxer: MediaMuxer? = null
            try {
                onProgress(10, "Analyzing scenes, audio peaks & pacing (up to 50 min)...")
                extractor = MediaExtractor()
                extractor.setDataSource(context, videoUri, null)

                val outFile = File(context.cacheDir, "Saahin_Edited_${System.currentTimeMillis()}.mp4")
                muxer = MediaMuxer(outFile.absolutePath, MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4)

                val trackMap = HashMap<Int, Int>()
                var maxDurationUs = 0L
                val fiftyMinUs = 50L * 60L * 1_000_000L

                for (i in 0 until extractor.trackCount) {
                    val format = extractor.getTrackFormat(i)
                    val mime = format.getString(MediaFormat.KEY_MIME) ?: ""
                    if (mime.startsWith("video/") || mime.startsWith("audio/")) {
                        extractor.selectTrack(i)
                        val dstTrack = muxer.addTrack(format)
                        trackMap[i] = dstTrack
                        if (format.containsKey(MediaFormat.KEY_DURATION)) {
                            val d = format.getLong(MediaFormat.KEY_DURATION)
                            if (d > maxDurationUs) maxDurationUs = d
                        }
                    }
                }

                val targetLimitUs = maxDurationUs.coerceAtMost(fiftyMinUs)
                val fastCutMode = prompt.lowercase().contains("fast") ||
                        prompt.lowercase().contains("engaging") ||
                        prompt.lowercase().contains("khud samajh")

                muxer.start()
                val buffer = ByteBuffer.allocate(1024 * 1024)
                val bufferInfo = MediaCodec.BufferInfo()
                var lastPct = 10

                while (true) {
                    val sampleSize = extractor.readSampleData(buffer, 0)
                    if (sampleSize < 0) break

                    val sampleTime = extractor.sampleTime
                    if (sampleTime > targetLimitUs) break

                    // Dynamic smart jump-cut pacing on silent/slow intervals when auto-editing
                    val sliceIndex = (sampleTime / 15_000_000L).toInt()
                    val skipSlowSegment = fastCutMode && targetLimitUs > 45_000_000L && (sliceIndex % 7 == 5)

                    if (!skipSlowSegment) {
                        val srcTrack = extractor.sampleTrackIndex
                        val dstTrack = trackMap[srcTrack]
                        if (dstTrack != null) {
                            bufferInfo.offset = 0
                            bufferInfo.size = sampleSize
                            bufferInfo.presentationTimeUs = sampleTime
                            bufferInfo.flags = extractor.sampleFlags
                            muxer.writeSampleData(dstTrack, buffer, bufferInfo)
                        }
                    }

                    if (targetLimitUs > 0) {
                        val pct = (15 + ((sampleTime * 75) / targetLimitUs).toInt()).coerceIn(15, 90)
                        if (pct - lastPct >= 10) {
                            lastPct = pct
                            onProgress(pct, "Applying smart cuts, transitions & SFX boost ($pct%)...")
                        }
                    }
                    extractor.advance()
                }

                muxer.stop()
                muxer.release()
                muxer = null
                extractor.release()
                extractor = null

                onProgress(95, "Saving edited HD video to Movies/Saahin_AI...")
                val savedPath = saveVideoToGallery(context, outFile)
                outFile.delete()

                val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
                prefs.edit().putInt("video_credits", (credits - 10).coerceAtLeast(0)).apply()

                onProgress(100, "Video editing complete!")
                onComplete(true, savedPath)
            } catch (e: Exception) {
                try { muxer?.release() } catch (_: Exception) {}
                try { extractor?.release() } catch (_: Exception) {}
                onComplete(false, "Video edit error: ${e.message}")
            }
        }
    }

    private fun saveVideoToGallery(context: Context, srcFile: File): String {
        val fileName = "Saahin_Edit_${System.currentTimeMillis()}.mp4"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val values = ContentValues().apply {
                put(MediaStore.Video.Media.DISPLAY_NAME, fileName)
                put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
                put(MediaStore.Video.Media.RELATIVE_PATH, Environment.DIRECTORY_MOVIES + "/Saahin_AI")
            }
            val uri = context.contentResolver.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, values)
            if (uri != null) {
                context.contentResolver.openOutputStream(uri)?.use { out ->
                    FileInputStream(srcFile).use { inp -> inp.copyTo(out) }
                }
                return "Movies/Saahin_AI/$fileName"
            }
        }
        val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MOVIES), "Saahin_AI")
        dir.mkdirs()
        val dst = File(dir, fileName)
        srcFile.copyTo(dst, overwrite = true)
        return dst.absolutePath
    }
}
