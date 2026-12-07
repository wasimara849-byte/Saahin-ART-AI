import os

files = {
    ".github/workflows/build_apk.yml": """name: Build Saahin AI APK

on:
  push:
    branches: [ "main" ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'
      - name: Setup Android SDK
        uses: android-actions/setup-android@v3
      - name: Generate Gradle Wrapper & Build Debug APK
        run: |
          gradle wrapper --gradle-version 8.5
          chmod +x gradlew
          ./gradlew assembleDebug
      - name: Upload Saahin-AI APK
        uses: actions/upload-artifact@v4
        with:
          name: Saahin-AI-APK
          path: app/build/outputs/apk/debug/app-debug.apk
""",

    "settings.gradle": """pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "SaahinAI"
include ':app'
""",

    "build.gradle": """plugins {
    id 'com.android.application' version '8.2.2' apply false
    id 'org.jetbrains.kotlin.android' version '1.9.22' apply false
}
""",

    "gradle.properties": """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
""",

    "app/build.gradle": """plugins {
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
}

android {
    namespace 'com.wasim.saahinai'
    compileSdk 34

    defaultConfig {
        applicationId "com.wasim.saahinai"
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName "1.0"
    }

    buildTypes {
        release {
            minifyEnabled false
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
        }
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = '17'
    }
}

dependencies {
    implementation 'androidx.core:core-ktx:1.12.0'
    implementation 'androidx.appcompat:appcompat:1.6.1'
    implementation 'com.google.android.material:material:1.11.0'
    implementation 'androidx.webkit:webkit:1.10.0'
}
""",

    "app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.CALL_PHONE" />
    <uses-permission android:name="android.permission.READ_CONTACTS" />
    <uses-permission android:name="android.permission.QUERY_ALL_PACKAGES" tools:ignore="QueryAllPackagesPermission" />

    <application
        android:allowBackup="true"
        android:label="Saahin AI"
        android:supportsRtl="true"
        android:theme="@style/Theme.Material3.DayNight.NoActionBar">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".SaahinAccessibilityService"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"
            android:exported="true">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/accessibility_service_config" />
        </service>
    </application>
</manifest>
""",

    "app/src/main/res/xml/accessibility_service_config.xml": """<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/accessibility_desc"
    android:accessibilityEventTypes="typeAllMask"
    android:accessibilityFlags="flagDefault|flagRetrieveInteractiveWindows"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:canRetrieveWindowContent="true"
    android:canPerformGestures="true" />
""",

    "app/src/main/res/values/strings.xml": """<resources>
    <string name="app_name">Saahin AI</string>
    <string name="accessibility_desc">Saahin AI ko aapke bolne par apps kholne aur screen control karne ki anumati deta hai.</string>
</resources>
""",

    "app/src/main/java/com/wasim/saahinai/SaahinAccessibilityService.kt": """package com.wasim.saahinai

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class SaahinAccessibilityService : AccessibilityService() {

    companion object {
        var instance: SaahinAccessibilityService? = null
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}

    override fun onInterrupt() {}

    fun clickByText(targetText: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val nodes = root.findAccessibilityNodeInfosByText(targetText)
        for (node in nodes) {
            var current: AccessibilityNodeInfo? = node
            while (current != null) {
                if (current.isClickable) {
                    return current.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                }
                current = current.parent
            }
        }
        return false
    }

    override fun onDestroy() {
        super.onDestroy()
        instance = null
    }
}
""",

    "app/src/main/java/com/wasim/saahinai/MainActivity.kt": """package com.wasim.saahinai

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
            val result = tts?.setLanguage(Locale("hi", "IN"))
            tts?.setPitch(1.12f) // Natural Female Tone
            tts?.setSpeechRate(1.0f)
            // Try selecting female voice if available
            tts?.voices?.firstOrNull {
                it.locale.language == "hi" && (it.name.contains("female", true) || it.name.contains("hi-in-x-hie", true) || it.name.contains("hi-in-x-hia", true))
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
                val cleaned = text.replace(Regex("(?i)(hey\\s*saahin|saahin|हे\\s*साहिन|साहिन)"), "").trim()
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
        val clean = text.replace(Regex("```[\\s\\S]*?```"), "Code screen par likh diya hai.")
            .replace(Regex("\\[ACTION:.*?\\]"), "")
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
            val cleanNum = number.replace(Regex("[^0-9+]"), "")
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
""",

    "app/src/main/assets/index.html": """<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Saahin AI</title>
<style>
  :root {
    --bg-main: #090d16;
    --bg-card: #111827;
    --accent: #00e5ff;
    --accent-glow: rgba(0, 229, 255, 0.4);
    --text-main: #f3f4f6;
    --text-sub: #9ca3af;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: var(--bg-main); color: var(--text-main); height: 100vh; display: flex; flex-direction: column; overflow: hidden; transition: background 0.3s; }

  /* Header */
  .header { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; background: rgba(0,0,0,0.35); border-bottom: 1px solid rgba(255,255,255,0.08); }
  .brand { display: flex; align-items: center; gap: 10px; }
  .logo-badge { width: 34px; height: 34px; border-radius: 50%; background: radial-gradient(circle, var(--accent), #7c3aed); display: flex; align-items: center; justify-content: center; font-weight: bold; color: #000; box-shadow: 0 0 12px var(--accent-glow); }
  .status-line { font-size: 11px; color: #34d399; }
  .hf-pill { font-size: 11px; padding: 5px 10px; border-radius: 20px; border: 1px solid var(--accent); background: rgba(0,229,255,0.1); color: var(--accent); cursor: pointer; }
  .hf-pill.active { background: var(--accent); color: #000; font-weight: 600; box-shadow: 0 0 12px var(--accent-glow); }

  /* Left Floating Dot */
  .side-dot { position: fixed; left: 10px; top: 82px; width: 34px; height: 34px; border-radius: 50%; background: rgba(17,24,39,0.9); border: 2px solid var(--accent); box-shadow: 0 0 14px var(--accent-glow); display: flex; align-items: center; justify-content: center; z-index: 100; cursor: pointer; }
  .side-dot span { width: 10px; height: 10px; border-radius: 50%; background: var(--accent); }

  /* Side Drawer */
  .drawer-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.65); display: none; z-index: 150; }
  .drawer { position: fixed; left: 0; top: 0; bottom: 0; width: 280px; background: var(--bg-card); border-right: 1px solid rgba(255,255,255,0.1); padding: 18px; display: flex; flex-direction: column; gap: 14px; z-index: 160; transform: translateX(-100%); transition: transform 0.25s ease; }
  .drawer.open { transform: translateX(0); }
  .drawer-btn { width: 100%; padding: 11px 14px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.04); color: var(--text-main); text-align: left; font-size: 14px; cursor: pointer; display: flex; align-items: center; gap: 10px; }
  .drawer-btn:active { background: var(--accent); color: #000; }
  .history-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin-top: 6px; }
  .history-item { padding: 9px 12px; border-radius: 8px; background: rgba(255,255,255,0.03); font-size: 13px; color: var(--text-sub); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; }

  /* Chat Area */
  .chat-box { flex: 1; overflow-y: auto; padding: 16px 14px 16px 48px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 86%; padding: 11px 14px; border-radius: 16px; font-size: 14px; line-height: 1.48; word-wrap: break-word; }
  .msg.user { align-self: flex-end; background: rgba(255,255,255,0.1); border-bottom-right-radius: 4px; }
  .msg.ai { align-self: flex-start; background: var(--bg-card); border: 1px solid rgba(255,255,255,0.08); border-bottom-left-radius: 4px; }
  .search-tag { display: inline-block; margin-top: 6px; font-size: 11px; color: var(--accent); background: rgba(0,229,255,0.1); padding: 2px 8px; border-radius: 10px; }
  pre { background: #05080f; padding: 10px; border-radius: 8px; overflow-x: auto; margin: 8px 0; border: 1px solid rgba(255,255,255,0.1); position: relative; }
  code { font-family: monospace; font-size: 12.5px; color: #7dd3fc; }
  .copy-btn { position: absolute; right: 6px; top: 6px; background: var(--accent); color: #000; border: none; padding: 3px 8px; border-radius: 5px; font-size: 11px; font-weight: bold; cursor: pointer; }

  /* Bottom Bar + Cyan Voice Ball */
  .input-bar { padding: 10px 12px; background: rgba(0,0,0,0.4); border-top: 1px solid rgba(255,255,255,0.08); display: flex; align-items: center; gap: 10px; }
  .text-input { flex: 1; background: var(--bg-card); border: 1px solid rgba(255,255,255,0.15); color: var(--text-main); padding: 12px 15px; border-radius: 24px; font-size: 14px; outline: none; }
  .send-btn { background: rgba(255,255,255,0.1); border: none; color: var(--text-main); width: 42px; height: 42px; border-radius: 50%; font-size: 16px; cursor: pointer; }
  .cyan-ball { width: 48px; height: 48px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #80f5ff, #00bcd4); border: none; box-shadow: 0 0 18px rgba(0, 229, 255, 0.75); color: #000; font-size: 20px; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: transform 0.2s; }
  .cyan-ball.listening { animation: pulse 1s infinite; background: radial-gradient(circle, #ff5252, #d50000); box-shadow: 0 0 22px rgba(255, 82, 82, 0.9); color: #fff; }
  @keyframes pulse { 0% { transform: scale(1); } 50% { transform: scale(1.12); } 100% { transform: scale(1); } }

  /* Modal (Settings & App Permissions) */
  .modal { position: fixed; inset: 0; background: var(--bg-main); z-index: 200; display: none; flex-direction: column; overflow-y: auto; padding: 18px; gap: 16px; }
  .modal.open { display: flex; }
  .modal-top { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 12px; }
  .field-group { display: flex; flex-direction: column; gap: 6px; }
  .field-group label { font-size: 13px; color: var(--accent); font-weight: 600; }
  .field-group input, .field-group textarea { background: var(--bg-card); border: 1px solid rgba(255,255,255,0.15); color: var(--text-main); padding: 11px; border-radius: 10px; font-size: 14px; }
  .theme-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
  .theme-swatch { height: 40px; border-radius: 10px; border: 2px solid rgba(255,255,255,0.2); cursor: pointer; }
  .app-row { display: flex; justify-content: space-between; align-items: center; padding: 10px; background: var(--bg-card); border-radius: 10px; margin-bottom: 8px; }
  .save-primary { background: var(--accent); color: #000; font-weight: bold; border: none; padding: 13px; border-radius: 12px; font-size: 15px; cursor: pointer; }
</style>
</head>
<body>

<div class="header">
  <div class="brand">
    <div class="logo-badge">S</div>
    <div>
      <div style="font-weight:700; font-size:16px;">Saahin AI</div>
      <div class="status-line">● Online • Google Search Connected</div>
    </div>
  </div>
  <button id="hfToggle" class="hf-pill" onclick="toggleHandsFree()">🎙️ Hey Saahin: OFF</button>
</div>

<!-- Left Side Dot -->
<div class="side-dot" onclick="openDrawer()"><span></span></div>

<!-- Side Drawer -->
<div class="drawer-overlay" id="drawerOverlay" onclick="closeDrawer()"></div>
<div class="drawer" id="drawer">
  <div style="font-weight:bold; font-size:17px; color:var(--accent);">Saahin Menu</div>
  <button class="drawer-btn" onclick="startNewChat()">➕ New Chat</button>
  <button class="drawer-btn" onclick="openSettingsModal()">⚙️ Settings & Theme</button>
  <button class="drawer-btn" onclick="openAppsModal()">📱 App Access Permissions</button>
  <div style="font-size:12px; color:var(--text-sub); margin-top:6px;">Chat History</div>
  <div class="history-list" id="historyList"></div>
</div>

<!-- Chat Box -->
<div class="chat-box" id="chatBox"></div>

<!-- Bottom Input + Cyan Voice Ball -->
<div class="input-bar">
  <input type="text" id="userInput" class="text-input" placeholder="Saahin se kuchh bhi poochhein..." onkeypress="if(event.key==='Enter') sendMessage()">
  <button class="send-btn" onclick="sendMessage()">➤</button>
  <button id="cyanBall" class="cyan-ball" onclick="triggerVoiceBall()">🎙️</button>
</div>

<!-- Settings Modal -->
<div class="modal" id="settingsModal">
  <div class="modal-top">
    <h3>⚙️ Settings & Personalization</h3>
    <button onclick="closeModals()" style="background:none;border:none;color:#fff;font-size:20px;">✕</button>
  </div>

  <div class="field-group">
    <label>1. Gemini API Key (Required)</label>
    <input type="password" id="apiKeyInput" placeholder="AIzaSy... yahan apni key paste karein">
  </div>

  <div class="field-group">
    <label>2. Mere Baare Mein (Optional - User Info)</label>
    <textarea id="userInfoInput" rows="4" placeholder="Apna naam, kaam, shehar, pasand ya rules likhein taaki Saahin aapko hamesha yaad rakhe..."></textarea>
  </div>

  <div class="field-group">
    <label>3. Chat Background Color Theme</label>
    <div class="theme-grid">
      <div class="theme-swatch" style="background:#090d16;" onclick="applyTheme('#090d16','#111827','#00e5ff')"></div>
      <div class="theme-swatch" style="background:#14091f;" onclick="applyTheme('#14091f','#221036','#d946ef')"></div>
      <div class="theme-swatch" style="background:#061a15;" onclick="applyTheme('#061a15','#0d2b23','#10b981')"></div>
      <div class="theme-swatch" style="background:#1f0d0d;" onclick="applyTheme('#1f0d0d','#331515','#f43f5e')"></div>
      <div class="theme-swatch" style="background:#0c192c;" onclick="applyTheme('#0c192c','#152842','#38bdf8')"></div>
      <div class="theme-swatch" style="background:#1c1608;" onclick="applyTheme('#1c1608','#2e240d','#f59e0b')"></div>
      <div class="theme-swatch" style="background:#121212;" onclick="applyTheme('#121212','#1e1e1e','#a3e635')"></div>
      <div class="theme-swatch" style="background:#0f172a;" onclick="applyTheme('#0f172a','#1e293b','#818cf8')"></div>
    </div>
  </div>

  <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAccessibilitySettings()">🔓 Enable Screen Control (Accessibility)</button>
  <button class="save-primary" onclick="saveSettings()">Save Settings</button>
</div>

<!-- App Permissions Modal -->
<div class="modal" id="appsModal">
  <div class="modal-top">
    <h3>📱 Allowed Apps (Customize)</h3>
    <button onclick="closeModals()" style="background:none;border:none;color:#fff;font-size:20px;">✕</button>
  </div>
  <p style="font-size:12px; color:var(--text-sub);">Sirf wahi apps ON rakhein jinhe Saahin aapke bolne par khol sake:</p>
  <div id="appsContainer"></div>
</div>

<script>
let chats = JSON.parse(localStorage.getItem('saahin_chats') || '[]');
let currentChatId = null;
let handsFree = false;

function init() {
  const savedTheme = JSON.parse(localStorage.getItem('saahin_theme') || 'null');
  if (savedTheme) applyTheme(savedTheme.bg, savedTheme.card, savedTheme.accent, false);
  if (chats.length === 0) startNewChat();
  else loadChat(chats[0].id);
  renderHistory();
}

function applyTheme(bg, card, accent, save = true) {
  document.documentElement.style.setProperty('--bg-main', bg);
  document.documentElement.style.setProperty('--bg-card', card);
  document.documentElement.style.setProperty('--accent', accent);
  if (save) localStorage.setItem('saahin_theme', JSON.stringify({ bg, card, accent }));
}

function openDrawer() {
  document.getElementById('drawer').classList.add('open');
  document.getElementById('drawerOverlay').style.display = 'block';
  renderHistory();
}

function closeDrawer() {
  document.getElementById('drawer').classList.remove('open');
  document.getElementById('drawerOverlay').style.display = 'none';
}

function openSettingsModal() {
  closeDrawer();
  document.getElementById('apiKeyInput').value = localStorage.getItem('saahin_api_key') || '';
  document.getElementById('userInfoInput').value = localStorage.getItem('saahin_user_info') || '';
  document.getElementById('settingsModal').classList.add('open');
}

function saveSettings() {
  localStorage.setItem('saahin_api_key', document.getElementById('apiKeyInput').value.trim());
  localStorage.setItem('saahin_user_info', document.getElementById('userInfoInput').value.trim());
  closeModals();
  alert('Settings save ho gayi hain!');
}

function openAppsModal() {
  closeDrawer();
  const container = document.getElementById('appsContainer');
  container.innerHTML = '';
  const allowed = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
  let apps = [];
  if (window.AndroidBridge) {
    apps = JSON.parse(AndroidBridge.getInstalledApps());
  }
  apps.sort((a, b) => a.name.localeCompare(b.name));
  apps.forEach(app => {
    const row = document.createElement('div');
    row.className = 'app-row';
    const checked = allowed[app.pkg] ? 'checked' : '';
    row.innerHTML = `<span>${app.name}</span><input type="checkbox" ${checked} onchange="toggleAppPerm('${app.pkg}', '${app.name.replace(/'/g,"")}', this.checked)">`;
    container.appendChild(row);
  });
  document.getElementById('appsModal').classList.add('open');
}

function toggleAppPerm(pkg, name, isAllowed) {
  const allowed = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
  if (isAllowed) allowed[pkg] = name;
  else delete allowed[pkg];
  localStorage.setItem('saahin_allowed_apps', JSON.stringify(allowed));
}

function closeModals() {
  document.getElementById('settingsModal').classList.remove('open');
  document.getElementById('appsModal').classList.remove('open');
}

function startNewChat() {
  closeDrawer();
  const id = Date.now().toString();
  chats.unshift({ id, title: 'New Chat', messages: [] });
  saveChats();
  loadChat(id);
  renderHistory();
}

function loadChat(id) {
  currentChatId = id;
  const chat = chats.find(c => c.id === id);
  const box = document.getElementById('chatBox');
  box.innerHTML = '';
  if (chat && chat.messages.length === 0) {
    appendBubble('ai', 'Namaste! Main Saahin hoon. Mujhse Hindi, Hinglish ya English mein kuchh bhi poochhein, Termux code banwayein, ya "Hey Saahin" bolkar phone control karein.');
  } else if (chat) {
    chat.messages.forEach(m => appendBubble(m.role, m.text, m.searched));
  }
}

function renderHistory() {
  const list = document.getElementById('historyList');
  list.innerHTML = '';
  chats.forEach(c => {
    const div = document.createElement('div');
    div.className = 'history-item';
    div.textContent = c.title;
    div.onclick = () => { loadChat(c.id); closeDrawer(); };
    list.appendChild(div);
  });
}

function saveChats() {
  localStorage.setItem('saahin_chats', JSON.stringify(chats));
}

function formatMessage(text) {
  let html = text.replace(/</g, '&lt;').replace(/>/g, '&gt;');
  html = html.replace(/```(\\w*)\\n([\\s\\S]*?)```/g, (m, lang, code) => {
    return `<pre><button class="copy-btn" onclick="copyCode(this)">Copy</button><code>${code}</code></pre>`;
  });
  return html.replace(/\\n/g, '<br>');
}

function copyCode(btn) {
  const code = btn.nextElementSibling.innerText;
  navigator.clipboard.writeText(code);
  btn.textContent = 'Copied!';
  setTimeout(() => btn.textContent = 'Copy', 1500);
}

function appendBubble(role, text, searched = false) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  const cleanDisplay = text.replace(/\\[ACTION:.*?\\]/g, '').trim();
  div.innerHTML = formatMessage(cleanDisplay) + (searched ? '<br><span class="search-tag">🌐 Google Search Verified</span>' : '');
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function toggleHandsFree() {
  handsFree = !handsFree;
  const btn = document.getElementById('hfToggle');
  btn.textContent = handsFree ? '🎙️ Hey Saahin: ON' : '🎙️ Hey Saahin: OFF';
  btn.classList.toggle('active', handsFree);
  if (window.AndroidBridge) AndroidBridge.setHandsFree(handsFree);
}

function triggerVoiceBall() {
  if (window.AndroidBridge) AndroidBridge.startSingleVoice();
}

function onVoiceStateChange(listening) {
  document.getElementById('cyanBall').classList.toggle('listening', listening);
}

function onVoiceInputReceived(spokenText) {
  document.getElementById('userInput').value = spokenText;
  sendMessage(true);
}

async function sendMessage(fromVoice = false) {
  const input = document.getElementById('userInput');
  const text = input.value.trim();
  if (!text) return;
  input.value = '';

  const apiKey = localStorage.getItem('saahin_api_key');
  if (!apiKey) {
    appendBubble('ai', 'Pehle side dot par click karke Settings mein apni Gemini API Key save karein.');
    return;
  }

  const chat = chats.find(c => c.id === currentChatId);
  if (chat.messages.length === 0) chat.title = text.slice(0, 28);
  chat.messages.push({ role: 'user', text });
  appendBubble('user', text);
  saveChats();

  const userInfo = localStorage.getItem('saahin_user_info') || 'Not provided';
  const allowedApps = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
  const allowedList = Object.entries(allowedApps).map(([pkg, name]) => `${name} (${pkg})`).join(', ') || 'None';

  const systemInstruction = `Tumhara naam Saahin (female AI assistant) hai.
Rules:
1. User Hinglish, Hindi ya English mein baat karega, tumhe natural Hindi/Hinglish mein jawab dena hai.
2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai, logically analyze karo aur tabhi sahi salah do.
3. Tum Termux, Linux aur coding ke expert ho. User jo bhi code maange, bina mana kiye poora code markdown block mein do.
4. User ke baare mein jaankari: ${userInfo}
5. Allowed Apps jinhe tum khol sakte ho: ${allowedList}
6. Agar user allowed app kholne ko kahe to reply ke end mein likho: [ACTION:OPEN_APP|package_name]
7. Agar user kisi ko call karne ko kahe to reply ke end mein likho: [ACTION:CALL|phone_number]
8. Agar user screen par kisi button par click karne ko kahe to end mein likho: [ACTION:CLICK|button_text]`;

  const contents = chat.messages.slice(-10).map(m => ({
    role: m.role === 'user' ? 'user' : 'model',
    parts: [{ text: m.text }]
  }));

  try {
    const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        system_instruction: { parts: [{ text: systemInstruction }] },
        contents: contents,
        tools: [{ google_search: {} }]
      })
    });
    const data = await res.json();
    const reply = data?.candidates?.[0]?.content?.parts?.[0]?.text || 'Maaf kijiye, network ya API key mein kuchh dikkat hai.';
    const usedSearch = !!(data?.candidates?.[0]?.groundingMetadata?.webSearchQueries);

    chat.messages.push({ role: 'ai', text: reply, searched: usedSearch });
    saveChats();
    appendBubble('ai', reply, usedSearch);

    if (fromVoice && window.AndroidBridge) {
      AndroidBridge.speak(reply);
    }
    handleActionTag(reply);
  } catch (e) {
    appendBubble('ai', 'Internet connection check karein: ' + e.message);
  }
}

function handleActionTag(reply) {
  const match = reply.match(/\\[ACTION:(.*?)\\]/);
  if (!match || !window.AndroidBridge) return;
  const [cmd, param] = match[1].split('|');
  if (cmd === 'OPEN_APP') AndroidBridge.openApp(param.trim());
  else if (cmd === 'CALL') AndroidBridge.makeCall(param.trim());
  else if (cmd === 'CLICK') AndroidBridge.clickOnScreen(param.trim());
}

init();
</script>
</body>
</html>
"""
}

for path, content in files.items():
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("✅ Saahin AI ke saare files aur GitHub Actions workflow ban gaye hain!")
