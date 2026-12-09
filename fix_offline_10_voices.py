for path in [
    "app/src/main/java/com/wasim/saahinai/MainActivity.kt",
    "app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt"
]:
    with open(path, "r", encoding="utf-8") as f:
        code = f.read()

    old_fn_main = """    private fun applySelectedFemaleVoice() {
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "aria_expressive") ?: "aria_expressive"
        val loc = getSelectedLocale()
        tts?.setLanguage(loc)

        val hiaVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hia", true) }
        val hicVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hic", true) }
        val langFemale = tts?.voices?.firstOrNull { it.locale.language == loc.language && it.name.contains("female", true) }

        when (preset) {
            "mehnaz_soft" -> {
                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.30f)
                tts?.setSpeechRate(0.95f)
            }
            "saahin_natural" -> {
                (hiaVoice ?: langFemale ?: hicVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.20f)
                tts?.setSpeechRate(1.0f)
            }
            "kavya_sweet" -> {
                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.42f)
                tts?.setSpeechRate(1.03f)
            }
            "noor_bella" -> {
                (hicVoice ?: langFemale ?: hiaVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.24f)
                tts?.setSpeechRate(1.04f)
            }
            "zoya_calm" -> {
                (hiaVoice ?: langFemale ?: hicVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.08f)
                tts?.setSpeechRate(0.88f)
            }
            else -> {
                (hiaVoice ?: langFemale ?: hicVoice)?.let { tts?.voice = it }
                tts?.setPitch(1.22f)
                tts?.setSpeechRate(1.08f)
            }
        }
    }"""

    old_fn_bg = """    private fun applyVerifiedFemaleVoice() {
        val loc = getSelectedLocale()
        tts?.setLanguage(loc)
        val hiaVoice = tts?.voices?.firstOrNull { it.name.contains("hi-in-x-hia", true) }
        val langFemale = tts?.voices?.firstOrNull { it.locale.language == loc.language && it.name.contains("female", true) }
        (hiaVoice ?: langFemale)?.let { tts?.voice = it }
        tts?.setPitch(1.22f)
        tts?.setSpeechRate(1.05f)
    }"""

    fn_name = "applySelectedFemaleVoice" if "MainActivity.kt" in path else "applyVerifiedFemaleVoice"
    new_fn = f"""    private fun {fn_name}() {{
        val prefs = getSharedPreferences("SaahinPrefs", Context.MODE_PRIVATE)
        val preset = prefs.getString("voice_preset", "el_aria") ?: "el_aria"
        val loc = getSelectedLocale()
        tts?.setLanguage(loc)

        val hiaVoice = tts?.voices?.firstOrNull {{ it.name.contains("hi-in-x-hia", true) }}
        val hicVoice = tts?.voices?.firstOrNull {{ it.name.contains("hi-in-x-hic", true) }}
        val langFemale = tts?.voices?.firstOrNull {{ it.locale.language == loc.language && it.name.contains("female", true) }}

        when (preset) {{
            "el_aria" -> {{ (hiaVoice ?: langFemale)?.let {{ tts?.voice = it }}; tts?.setPitch(1.18f); tts?.setSpeechRate(1.02f) }}
            "el_rachel" -> {{ (hicVoice ?: langFemale ?: hiaVoice)?.let {{ tts?.voice = it }}; tts?.setPitch(1.25f); tts?.setSpeechRate(0.96f) }}
            "el_bella" -> {{ (hicVoice ?: langFemale ?: hiaVoice)?.let {{ tts?.voice = it }}; tts?.setPitch(1.36f); tts?.setSpeechRate(0.94f) }}
            "el_charlotte" -> {{ (hiaVoice ?: langFemale)?.let {{ tts?.voice = it }}; tts?.setPitch(1.06f); tts?.setSpeechRate(0.92f) }}
            "el_sarah" -> {{ (hiaVoice ?: langFemale)?.let {{ tts?.voice = it }}; tts?.setPitch(1.22f); tts?.setSpeechRate(1.06f) }}
            "el_alice" -> {{ (hicVoice ?: langFemale ?: hiaVoice)?.let {{ tts?.voice = it }}; tts?.setPitch(1.32f); tts?.setSpeechRate(1.00f) }}
            "el_jessica" -> {{ (hicVoice ?: langFemale ?: hiaVoice)?.let {{ tts?.voice = it }}; tts?.setPitch(1.42f); tts?.setSpeechRate(1.10f) }}
            "el_lily" -> {{ (hicVoice ?: langFemale ?: hiaVoice)?.let {{ tts?.voice = it }}; tts?.setPitch(1.28f); tts?.setSpeechRate(0.90f) }}
            "el_matilda" -> {{ (hiaVoice ?: langFemale)?.let {{ tts?.voice = it }}; tts?.setPitch(1.34f); tts?.setSpeechRate(1.12f) }}
            "el_serena" -> {{ (hiaVoice ?: langFemale)?.let {{ tts?.voice = it }}; tts?.setPitch(1.04f); tts?.setSpeechRate(0.86f) }}
            else -> {{ (hiaVoice ?: langFemale)?.let {{ tts?.voice = it }}; tts?.setPitch(1.22f); tts?.setSpeechRate(1.04f) }}
        }}
    }}"""

    if old_fn_main in code:
        code = code.replace(old_fn_main, new_fn)
    elif old_fn_bg in code:
        code = code.replace(old_fn_bg, new_fn)

    with open(path, "w", encoding="utf-8") as f:
        f.write(code)

print("✅ All 10 female voices tuned for offline fallback too!")
