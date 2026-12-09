package com.wasim.saahinai

import android.content.Context
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import java.util.Locale

object SaahinVoiceEngine {

    fun applyVoice(context: Context, tts: TextToSpeech?) {
        if (tts == null) return
        val prefs = context.getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "nv_swara") ?: "nv_swara"
        val voices = try { tts.voices?.toList() ?: emptyList() } catch (_: Exception) { emptyList() }

        fun pickVoice(lang: String, country: String, hints: List<String>): Voice? {
            for (h in hints) {
                val found = voices.firstOrNull { it.name.contains(h, true) }
                if (found != null) return found
            }
            return voices.firstOrNull {
                it.locale.language.equals(lang, true) &&
                (country.isEmpty() || it.locale.country.equals(country, true)) &&
                !it.name.contains("male", true)
            } ?: voices.firstOrNull { it.locale.language.equals(lang, true) }
        }

        when (preset) {
            "nv_swara" -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hia", "hi-in-x-hie"))?.let { tts.voice = it }
                tts.setPitch(1.16f)
                tts.setSpeechRate(1.02f)
            }
            "nv_neerja" -> {
                tts.language = Locale("en", "IN")
                pickVoice("en", "IN", listOf("en-in-x-ena", "en-in-x-enc"))?.let { tts.voice = it }
                tts.setPitch(1.22f)
                tts.setSpeechRate(1.00f)
            }
            "nv_ava" -> {
                tts.language = Locale("en", "US")
                pickVoice("en", "US", listOf("en-us-x-sfg", "en-us-x-tpf"))?.let { tts.voice = it }
                tts.setPitch(1.05f)
                tts.setSpeechRate(0.95f)
            }
            "nv_aria" -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hic", "hi-in-x-hid"))?.let { tts.voice = it }
                tts.setPitch(1.28f)
                tts.setSpeechRate(1.06f)
            }
            "nv_jenny" -> {
                tts.language = Locale("en", "US")
                pickVoice("en", "US", listOf("en-us-x-iob", "en-us-x-tpc"))?.let { tts.voice = it }
                tts.setPitch(1.34f)
                tts.setSpeechRate(1.02f)
            }
            "nv_sonia" -> {
                tts.language = Locale("en", "GB")
                pickVoice("en", "GB", listOf("en-gb-x-gba", "en-gb-x-gbc"))?.let { tts.voice = it }
                tts.setPitch(1.12f)
                tts.setSpeechRate(0.94f)
            }
            "nv_uzma" -> {
                tts.language = Locale("ur", "PK")
                pickVoice("ur", "PK", listOf("ur-pk-x", "hi-in-x-hic"))?.let { tts.voice = it }
                tts.setPitch(1.24f)
                tts.setSpeechRate(0.96f)
            }
            "nv_pallavi" -> {
                tts.language = Locale("en", "IN")
                pickVoice("en", "IN", listOf("en-in-x-ene", "en-in-x-end"))?.let { tts.voice = it }
                tts.setPitch(1.32f)
                tts.setSpeechRate(1.04f)
            }
            "nv_emma" -> {
                tts.language = Locale("en", "AU")
                pickVoice("en", "AU", listOf("en-au-x-aua", "en-au-x-auc"))?.let { tts.voice = it }
                tts.setPitch(1.36f)
                tts.setSpeechRate(1.08f)
            }
            "nv_maya" -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hic", "hi-in-x-hia"))?.let { tts.voice = it }
                tts.setPitch(0.96f)
                tts.setSpeechRate(0.86f)
            }
            else -> {
                tts.language = Locale("hi", "IN")
                pickVoice("hi", "IN", listOf("hi-in-x-hia"))?.let { tts.voice = it }
                tts.setPitch(1.16f)
                tts.setSpeechRate(1.02f)
            }
        }
    }
}
