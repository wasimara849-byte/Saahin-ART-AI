package com.wasim.saahinai

import android.Manifest
import android.annotation.SuppressLint
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

class MainActivity : AppCompatActivity(), TextToSpeech.OnInitListener {

    private lateinit var webView: WebView
    private var tts: TextToSpeech? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var isHandsFreeActive = false
    private var isDirectListening = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        requestAppPermissions()
        tts = TextToSpeech(this, this)

        webView = WebView(this)
        setContentView(webView)

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = true
        }
        webView.webViewClient = WebViewClient()
        webView.webChromeClient = WebChromeClient()
        webView.addJavascriptInterface(AndroidBridge(), "AndroidBridge")
        webView.loadUrl("file:///android_asset/index.html")

        setupSpeechRecognizer()
    }

    private fun requestAppPermissions() {
        val perms = arrayOf(
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.CALL_PHONE,
            Manifest.permission.READ_CONTACTS
        )
        val needed = perms.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        if (needed.isNotEmpty()) {
            ActivityCompat.requestPermissions(this, needed.toTypedArray(), 101)
        }
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            tts?.setLanguage(Locale("hi", "IN"))
            tts?.setPitch(1.12f)
            tts?.setSpeechRate(1.0f)
            tts?.voices?.firstOrNull {
                it.locale.language == "hi" && (
                    it.name.contains("female", true) ||
                    it.name.contains("hi-in-x-hie", true) ||
                    it.name.contains("hi-in-x-hia", true)
                )
            }?.let { tts?.voice = it }
        }
    }

    private fun setupSpeechRecognizer() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) return
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
        speechRecognizer?.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {}
            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() {}

            override fun onError(error: Int) {
                if (isHandsFreeActive) restartListening()
                else {
                    isDirectListening = false
                    runJs("onVoiceStateChange(false)")
                }
            }

            override fun onResults(results: Bundle?) {
                val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                val spoken = matches?.firstOrNull() ?: ""
                if (spoken.isNotEmpty()) {
                    handleSpokenText(spoken)
                }
                if (isHandsFreeActive) restartListening()
                else {
                    isDirectListening = false
                    runJs("onVoiceStateChange(false)")
                }
            }

            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
    }

    private fun handleSpokenText(text: String) {
        val lower = text.lowercase(Locale.getDefault())
        if (isDirectListening) {
            isDirectListening = false
            runJs("onVoiceInputReceived(${JSONObject.quote(text)})")
            return
        }
        if (isHandsFreeActive) {
            if (lower.contains("hey saahin") || lower.contains("saahin") || lower.contains("साहिन") || lower.contains("हे साहिन")) {
                val wakeRegex = Regex("""(?i)(hey\s*saahin|saahin|हे\s*साहिन|साहिन)""")
                val cleaned = text.replace(wakeRegex, "").trim()
                if (cleaned.isEmpty()) {
                    speakText("Ji boliye, main sun rahi hoon.")
                    isDirectListening = true
                } else {
                    runJs("onVoiceInputReceived(${JSONObject.quote(cleaned)})")
                }
            }
        }
    }

    private fun startListeningNow() {
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
        }
        try {
            speechRecognizer?.startListening(intent)
        } catch (_: Exception) {}
    }

    private fun restartListening() {
        webView.postDelayed({
            if (isHandsFreeActive || isDirectListening) startListeningNow()
        }, 400)
    }

    private fun speakText(text: String) {
        val codeRegex = Regex("""```[\s\S]*?```""")
        val actionRegex = Regex("""\[ACTION:.*?\]""")
        val clean = text.replace(codeRegex, "Code screen par likh diya hai.")
            .replace(actionRegex, "")
            .replace("*", "")
            .trim()
        tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, "saahin_tts")
    }

    private fun runJs(script: String) {
        webView.post { webView.evaluateJavascript(script, null) }
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun speak(text: String) {
            runOnUiThread { speakText(text) }
        }

        @JavascriptInterface
        fun stopSpeaking() {
            runOnUiThread { tts?.stop() }
        }

        @JavascriptInterface
        fun startSingleVoice() {
            runOnUiThread {
                tts?.stop()
                isDirectListening = true
                runJs("onVoiceStateChange(true)")
                startListeningNow()
            }
        }

        @JavascriptInterface
        fun setHandsFree(enable: Boolean) {
            runOnUiThread {
                isHandsFreeActive = enable
                if (enable) startListeningNow()
                else speechRecognizer?.stopListening()
            }
        }

        @JavascriptInterface
        fun getInstalledApps(): String {
            val pm = packageManager
            val intent = Intent(Intent.ACTION_MAIN, null).apply {
                addCategory(Intent.CATEGORY_LAUNCHER)
            }
            val apps = pm.queryIntentActivities(intent, 0)
            val arr = JSONArray()
            for (info in apps) {
                val obj = JSONObject()
                obj.put("name", info.loadLabel(pm).toString())
                obj.put("pkg", info.activityInfo.packageName)
                arr.put(obj)
            }
            return arr.toString()
        }

        @JavascriptInterface
        fun openApp(packageName: String): Boolean {
            val launchIntent = packageManager.getLaunchIntentForPackage(packageName)
            return if (launchIntent != null) {
                startActivity(launchIntent)
                true
            } else false
        }

        @JavascriptInterface
        fun makeCall(number: String) {
            val numRegex = Regex("""[^0-9+]""")
            val cleanNum = number.replace(numRegex, "")
            if (cleanNum.isNotEmpty()) {
                val intent = Intent(Intent.ACTION_CALL, Uri.parse("tel:$cleanNum"))
                startActivity(intent)
            }
        }

        @JavascriptInterface
        fun clickOnScreen(text: String): Boolean {
            return SaahinAccessibilityService.instance?.clickByText(text) ?: false
        }

        @JavascriptInterface
        fun openAccessibilitySettings() {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        }
    }

    override fun onDestroy() {
        tts?.shutdown()
        speechRecognizer?.destroy()
        super.onDestroy()
    }
}
