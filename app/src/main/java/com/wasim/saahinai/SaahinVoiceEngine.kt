package com.wasim.saahinai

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
