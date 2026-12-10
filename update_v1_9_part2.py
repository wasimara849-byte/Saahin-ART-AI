clean_html = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Saahin AI v1.9.0</title>
<style>
  :root {
    --bg-main: #060912;
    --bg-card: rgba(16, 23, 41, 0.90);
    --bg-drawer: #0b1020;
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
    --accent: #00e5ff;
    --accent-soft: rgba(0, 229, 255, 0.14);
    --accent-glow: rgba(0, 229, 255, 0.45);
    --border-col: rgba(255, 255, 255, 0.12);
  }
  body.theme-white { --bg-main: #f8fafc; --bg-card: rgba(255,255,255,0.95); --bg-drawer: #ffffff; --text-main: #0f172a; --text-muted: #475569; --accent: #0284c7; --accent-soft: rgba(2,132,199,0.12); --accent-glow: rgba(2,132,199,0.35); --border-col: rgba(15,23,42,0.14); }
  body.theme-emerald { --bg-main: #04130e; --bg-card: rgba(10,34,26,0.90); --bg-drawer: #071c15; --accent: #10b981; --accent-soft: rgba(16,185,129,0.15); --accent-glow: rgba(16,185,129,0.45); }
  body.theme-purple { --bg-main: #0d071a; --bg-card: rgba(26,15,48,0.90); --bg-drawer: #130b24; --accent: #a855f7; --accent-soft: rgba(168,85,247,0.15); --accent-glow: rgba(168,85,247,0.45); }
  body.theme-rose { --bg-main: #17060d; --bg-card: rgba(43,12,25,0.90); --bg-drawer: #210913; --accent: #f43f5e; --accent-soft: rgba(244,63,94,0.15); --accent-glow: rgba(244,63,94,0.45); }
  body.theme-amber { --bg-main: #160e04; --bg-card: rgba(41,27,9,0.90); --bg-drawer: #1f1406; --accent: #f59e0b; --accent-soft: rgba(245,158,11,0.15); --accent-glow: rgba(245,158,11,0.45); }
  body.theme-indigo { --bg-main: #070a1c; --bg-card: rgba(16,22,54,0.90); --bg-drawer: #0b0f29; --accent: #6366f1; --accent-soft: rgba(99,102,241,0.15); --accent-glow: rgba(99,102,241,0.45); }
  body.theme-crimson { --bg-main: #160505; --bg-card: rgba(41,10,10,0.90); --bg-drawer: #210707; --accent: #ef4444; --accent-soft: rgba(239,68,68,0.15); --accent-glow: rgba(239,68,68,0.45); }
  body.theme-teal { --bg-main: #041416; --bg-card: rgba(9,36,40,0.90); --bg-drawer: #071e21; --accent: #14b8a6; --accent-soft: rgba(20,184,166,0.15); --accent-glow: rgba(20,184,166,0.45); }
  body.theme-gold { --bg-main: #121006; --bg-card: rgba(33,29,12,0.90); --bg-drawer: #1a1709; --accent: #eab308; --accent-soft: rgba(234,179,8,0.15); --accent-glow: rgba(234,179,8,0.45); }

  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; -webkit-tap-highlight-color: transparent; }
  body { background: var(--bg-main); color: var(--text-main); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
  .ico { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0; }

  .header { display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; background: var(--bg-card); border-bottom: 1px solid var(--border-col); z-index: 20; }
  .header-left { display: flex; align-items: center; gap: 10px; }
  .menu-btn, .icon-btn { background: var(--accent-soft); border: 1px solid var(--border-col); color: var(--text-main); width: 38px; height: 38px; border-radius: 11px; display: flex; align-items: center; justify-content: center; cursor: pointer; font-size: 14px; font-weight: 700; }
  .brand-wrap { display: flex; align-items: center; gap: 8px; }
  .brand-title { font-size: 17px; font-weight: 700; letter-spacing: 0.4px; }
  .version-tag { font-size: 10px; background: var(--accent-soft); color: var(--accent); padding: 2px 7px; border-radius: 99px; font-weight: 700; }
  .header-right { display: flex; align-items: center; gap: 8px; }
  .wake-pill { display: flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 99px; font-size: 12px; font-weight: 600; border: 1px solid var(--border-col); background: rgba(128,128,128,0.12); color: var(--text-muted); cursor: pointer; }
  .wake-pill.active { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); box-shadow: 0 0 12px var(--accent-glow); }

  .sidebar-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.6); z-index: 40; display: none; }
  .sidebar { position: fixed; top: 0; left: -290px; width: 280px; height: 100%; background: var(--bg-drawer); border-right: 1px solid var(--border-col); z-index: 50; display: flex; flex-direction: column; transition: left 0.25s ease; padding: 18px; }
  .sidebar.open { left: 0; }
  .new-chat-btn { width: 100%; padding: 12px; border-radius: 12px; background: var(--accent); color: #000; font-weight: 700; border: none; cursor: pointer; margin-bottom: 14px; }
  .chat-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
  .chat-item { padding: 11px 12px; border-radius: 10px; background: rgba(128,128,128,0.08); border: 1px solid transparent; display: flex; align-items: center; justify-content: space-between; cursor: pointer; font-size: 13px; }
  .chat-item.active { border-color: var(--accent); background: var(--accent-soft); }
  .chat-item-title { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .del-chat { background: none; border: none; color: #f43f5e; padding: 4px; cursor: pointer; font-weight: 700; }

  .chat-box { flex: 1; overflow-y: auto; padding: 16px 14px; display: flex; flex-direction: column; gap: 14px; }
  .msg { max-width: 86%; padding: 12px 15px; border-radius: 18px; font-size: 14.5px; line-height: 1.55; word-wrap: break-word; }
  .msg.user { align-self: flex-end; background: var(--accent); color: #000; font-weight: 500; border-bottom-right-radius: 4px; }
  .msg.ai { align-self: flex-start; background: var(--bg-card); border: 1px solid var(--border-col); border-bottom-left-radius: 4px; }
  .msg img.gen-img { max-width: 100%; border-radius: 12px; margin-top: 8px; display: block; }
  .dl-btn { margin-top: 8px; padding: 6px 12px; border-radius: 8px; background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent); font-size: 12px; font-weight: 600; cursor: pointer; }

  .wave-dots { display: inline-flex; gap: 5px; align-items: center; padding: 4px 2px; }
  .wave-dots span { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); animation: bounce 1.2s infinite ease-in-out; }
  .wave-dots span:nth-child(2) { animation-delay: 0.2s; }
  .wave-dots span:nth-child(3) { animation-delay: 0.4s; }
  @keyframes bounce { 0%, 80%, 100% { transform: scale(0.6); opacity: 0.5; } 40% { transform: scale(1.1); opacity: 1; } }

  .preview-bar { display: none; padding: 8px 14px; background: var(--bg-card); border-top: 1px solid var(--border-col); align-items: center; gap: 10px; }
  .preview-bar img { width: 44px; height: 44px; border-radius: 8px; object-fit: cover; }

  .input-bar { width: 100%; padding: 10px 12px 14px; background: var(--bg-card); border-top: 1px solid var(--border-col); display: flex; align-items: flex-end; gap: 12px; }
  .input-pill { flex: 1; min-width: 0; display: flex; align-items: flex-end; background: rgba(128,128,128,0.11); border: 1px solid var(--border-col); border-radius: 22px; padding: 5px 6px 5px 8px; gap: 6px; }
  .attach-btn { background: rgba(128,128,128,0.16); border: none; color: var(--text-main); width: 30px; height: 30px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .text-input { flex: 1; min-width: 0; background: transparent; border: none; color: var(--text-main); padding: 5px 2px; font-size: 13.5px; line-height: 1.4; outline: none; resize: none; max-height: 115px; overflow-y: auto; }
  .send-btn { background: var(--accent); border: none; color: #000; width: 32px; height: 32px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  .cyan-ball { width: 48px; height: 48px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #a5f3fc, #00bcd4); border: none; box-shadow: 0 0 18px var(--accent-glow); color: #000; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; }
  .cyan-ball.listening { animation: pulseOrb 1s infinite alternate; background: radial-gradient(circle at 30% 30%, #fda4af, #f43f5e); color: #fff; }
  @keyframes pulseOrb { from { transform: scale(1); } to { transform: scale(1.14); } }

  .modal { position: fixed; inset: 0; background: var(--bg-main); z-index: 60; display: none; flex-direction: column; }
  .modal.open { display: flex; }
  .modal-head { display: flex; align-items: center; justify-content: space-between; padding: 16px 18px; background: var(--bg-card); border-bottom: 1px solid var(--border-col); }
  .modal-body { flex: 1; overflow-y: auto; padding: 20px 16px 36px; display: flex; flex-direction: column; gap: 22px; }
  .pro-card { background: var(--bg-card); border: 1px solid var(--border-col); border-radius: 18px; padding: 18px 16px; display: flex; flex-direction: column; gap: 15px; }
  .card-title { font-size: 12.5px; font-weight: 700; color: var(--accent); text-transform: uppercase; letter-spacing: 0.7px; }
  .fade-line { height: 1px; width: 100%; background: linear-gradient(90deg, transparent, var(--border-col), transparent); margin: 4px 0; }
  .field-label { font-size: 12.5px; color: var(--text-muted); margin-bottom: 6px; display: block; font-weight: 500; }
  .pass-wrap { display: flex; align-items: center; background: rgba(128,128,128,0.09); border: 1px solid var(--border-col); border-radius: 12px; padding-right: 6px; }
  .pass-wrap input { flex: 1; background: transparent; border: none; color: var(--text-main); padding: 12px; font-size: 13.5px; outline: none; }
  .eye-btn { background: none; border: none; color: var(--accent); padding: 8px; cursor: pointer; display: flex; align-items: center; }
  select, input.std-box, textarea.std-inp { width: 100%; background: rgba(128,128,128,0.09); border: 1px solid var(--border-col); color: var(--text-main); padding: 12px; border-radius: 12px; font-size: 13.5px; outline: none; }
  .row-flex { display: flex; gap: 10px; align-items: center; }
  .drawer-btn { width: 100%; padding: 14px; border-radius: 12px; background: rgba(128,128,128,0.08); border: 1px solid var(--border-col); color: var(--text-main); font-size: 13px; font-weight: 600; display: flex; align-items: center; justify-content: space-between; gap: 10px; cursor: pointer; text-align: left; }
  .status-badge { padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 800; letter-spacing: 0.4px; }
  .status-on { background: rgba(16, 185, 129, 0.2); color: #10b981; border: 1px solid #10b981; }
  .status-off { background: rgba(244, 63, 94, 0.18); color: #f43f5e; border: 1px solid #f43f5e; }
  .off-action-btn { width: 100%; padding: 11px; border-radius: 10px; background: rgba(244, 63, 94, 0.18); border: 1px solid #f43f5e; color: #f43f5e; font-size: 12.5px; font-weight: 700; cursor: pointer; text-align: center; }
  .save-primary { width: 100%; padding: 15px; border-radius: 14px; background: var(--accent); color: #000; font-weight: 800; font-size: 14.5px; border: none; cursor: pointer; margin-top: 4px; }
  .theme-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
  .theme-swatch { padding: 10px 4px; border-radius: 10px; border: 1px solid var(--border-col); font-size: 11px; text-align: center; cursor: pointer; background: rgba(128,128,128,0.08); color: var(--text-main); }
  .app-perm-row { display: flex; align-items: center; justify-content: space-between; padding: 11px 12px; background: rgba(128,128,128,0.06); border-radius: 10px; font-size: 13px; }
</style>
</head>
<body>

<div class="header">
  <div class="header-left">
    <button class="menu-btn" onclick="toggleSidebar(true)" title="Chats">
      <svg class="ico" viewBox="0 0 24 24"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
    </button>
    <div class="brand-wrap">
      <span class="brand-title">Saahin AI</span>
      <span class="version-tag">v1.9.0</span>
    </div>
  </div>
  <div class="header-right">
    <button id="wakeToggleBtn" class="wake-pill" onclick="toggleWakeMode()">
      <svg class="ico" style="width:14px;height:14px" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="3"/></svg>
      <span id="wakeLabel">Hey Saahin: OFF</span>
    </button>
    <button class="icon-btn" onclick="openSettings()" title="Settings">
      <svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
    </button>
  </div>
</div>

<div id="sidebarOverlay" class="sidebar-overlay" onclick="toggleSidebar(false)"></div>
<div id="sidebar" class="sidebar">
  <button class="new-chat-btn" onclick="createNewChat()">+ New Conversation</button>
  <div id="chatList" class="chat-list"></div>
</div>

<div id="chatBox" class="chat-box"></div>

<div id="previewBar" class="preview-bar">
  <img id="previewImg" src="" alt="Preview">
  <span style="flex:1;font-size:12px;color:var(--text-muted)">Photo attached</span>
  <button onclick="clearAttachment()" style="background:none;border:none;color:#f43f5e;font-weight:700;cursor:pointer">Remove</button>
</div>

<input type="file" id="cameraVisionInput" accept="image/*" capture="environment" style="display:none" onchange="handlePhotoSelected(event)">
<input type="file" id="photoUploadInput" accept="image/*" style="display:none" onchange="handlePhotoSelected(event)">

<div class="input-bar">
  <div class="input-pill">
    <button class="attach-btn" onclick="document.getElementById('cameraVisionInput').click()" title="Live Camera">
      <svg class="ico" viewBox="0 0 24 24"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
    </button>
    <button class="attach-btn" onclick="document.getElementById('photoUploadInput').click()" title="Upload Photo">
      <svg class="ico" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
    </button>
    <textarea id="msgInput" class="text-input" rows="1" placeholder="Ask Saahin anything..." oninput="autoResize(this)" onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();sendMessage();}"></textarea>
    <button class="send-btn" onclick="sendMessage()" title="Send">
      <svg class="ico" viewBox="0 0 24 24"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
    </button>
  </div>
  <button id="micBallBtn" class="cyan-ball" onclick="triggerMicTap()" title="Speak">
    <svg class="ico" style="width:22px;height:22px" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
  </button>
</div>

<div id="settingsModal" class="modal">
  <div class="modal-head">
    <span style="font-weight:700;font-size:16px">Saahin AI v1.9.0 Settings</span>
    <button class="icon-btn" onclick="closeSettings()">X</button>
  </div>
  <div class="modal-body">

    <div class="pro-card">
      <div class="card-title">1. API Keys &amp; Personal Profile</div>
      <div>
        <label class="field-label">Gemini API Key (Model: gemini-3.5-flash-lite)</label>
        <div class="pass-wrap">
          <input type="password" id="apiKeyInput" placeholder="Paste your AIzaSy... Gemini key">
          <button type="button" class="eye-btn" onclick="togglePass('apiKeyInput')">
            <svg class="ico" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
          </button>
        </div>
      </div>
      <div class="fade-line"></div>
      <div>
        <label class="field-label">ElevenLabs API Key (Aria Express, Rachel &amp; Voice Cloning)</label>
        <div class="pass-wrap">
          <input type="password" id="elevenKeyInput" placeholder="Paste your sk_... ElevenLabs key">
          <button type="button" class="eye-btn" onclick="togglePass('elevenKeyInput')">
            <svg class="ico" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
          </button>
        </div>
      </div>
      <div class="fade-line"></div>
      <div>
        <label class="field-label">Preferred Language</label>
        <select id="langSelect">
          <option value="hi-IN">Hindi / Hinglish (India)</option>
          <option value="en-IN">English (India)</option>
          <option value="ur-PK">Urdu</option>
        </select>
      </div>
      <div class="fade-line"></div>
      <div>
        <label class="field-label">Your Name &amp; Memory Notes</label>
        <textarea id="userInfoInput" class="std-inp" rows="2" placeholder="Name: Aasim..."></textarea>
      </div>
    </div>

    <div class="fade-line"></div>

    <div class="pro-card">
      <div class="card-title">2. Active Voice Selection</div>
      <div class="row-flex">
        <select id="voicePresetSelect" onchange="onVoicePresetChange(this.value)" style="flex:1"></select>
        <button class="drawer-btn" style="width:auto;background:var(--accent);color:#000" onclick="testVoiceNow()">Test</button>
      </div>
    </div>

    <div class="fade-line"></div>

    <div class="pro-card">
      <div class="card-title">3. Clone Your Voice (Kisi Ki Bhi Aawaz Save Karein)</div>
      <p style="font-size:12px;color:var(--text-muted);line-height:1.45">
        Voice ka naam likhein, Record par tap karke 6-10 second bolein, phir Stop &amp; Clone par tap karein. Cloned voice upar list mein save ho jayegi.
      </p>
      <input type="text" id="cloneVoiceNameInput" class="std-box" placeholder="Voice Name (e.g. Aasim Voice / Friend Voice)">
      <button class="drawer-btn" id="cloneVoiceBtn" onclick="handleCloneVoiceTap()">
        <span id="cloneVoiceLabel">Start Recording Sample to Clone</span>
        <span style="color:var(--accent)">Clone</span>
      </button>
    </div>

    <div class="fade-line"></div>

    <div class="pro-card">
      <div class="card-title">4. Permissions &amp; Anti-Theft (Live ON/OFF Status)</div>

      <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAccessibilitySettings()">
        <span>Screen &amp; YouTube Automation</span>
        <span id="badgeAcc" class="status-badge status-off">OFF</span>
      </button>

      <div class="fade-line"></div>

      <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openAntiTheftAdmin()">
        <span>Anti-Theft Lock (3 Wrong Password Siren + Photo)</span>
        <span id="badgeAntiTheft" class="status-badge status-off">OFF</span>
      </button>
      <button id="turnOffAntiTheftBtn" class="off-action-btn" style="display:none" onclick="turnOffAntiTheftNow()">
        Turn OFF Anti-Theft Protection Now
      </button>

      <div class="fade-line"></div>

      <button class="drawer-btn" onclick="if(window.AndroidBridge) AndroidBridge.openNotificationAccess()">
        <span>Smart Notification Reader</span>
        <span id="badgeNotif" class="status-badge status-off">OFF</span>
      </button>

      <div class="fade-line"></div>

      <button class="drawer-btn" id="safetyRecBtn" onclick="toggleSafetyRecUI()">
        <span id="safetyRecLabel">Self-Defence Audio Recorder</span>
        <span id="badgeSafety" class="status-badge status-off">OFF</span>
      </button>
    </div>

    <div class="fade-line"></div>

    <div class="pro-card">
      <div class="card-title">5. App Themes</div>
      <div class="theme-grid">
        <div class="theme-swatch" onclick="applyTheme('default')">Cyan</div>
        <div class="theme-swatch" onclick="applyTheme('theme-white')">Light</div>
        <div class="theme-swatch" onclick="applyTheme('theme-emerald')">Emerald</div>
        <div class="theme-swatch" onclick="applyTheme('theme-purple')">Purple</div>
        <div class="theme-swatch" onclick="applyTheme('theme-rose')">Rose</div>
        <div class="theme-swatch" onclick="applyTheme('theme-amber')">Amber</div>
        <div class="theme-swatch" onclick="applyTheme('theme-indigo')">Indigo</div>
        <div class="theme-swatch" onclick="applyTheme('theme-crimson')">Crimson</div>
        <div class="theme-swatch" onclick="applyTheme('theme-teal')">Teal</div>
        <div class="theme-swatch" onclick="applyTheme('theme-gold')">Gold</div>
      </div>
    </div>

    <div class="fade-line"></div>

    <div class="pro-card">
      <div class="card-title">6. Allowed Apps Control</div>
      <div id="installedAppsList" style="display:flex;flex-direction:column;gap:10px;max-height:190px;overflow-y:auto"></div>
    </div>

    <button class="save-primary" onclick="saveSettings(true)">Save &amp; Sync All Settings</button>
  </div>
</div>

<script>
let chats = JSON.parse(localStorage.getItem('saahin_chats') || '[]');
let activeChatId = localStorage.getItem('saahin_active_chat') || '';
let allowedApps = JSON.parse(localStorage.getItem('saahin_allowed_apps') || '{}');
let clonedVoices = JSON.parse(localStorage.getItem('saahin_cloned_voices') || '[]');
let attachedB64 = null;
let attachedMime = 'image/jpeg';
let wakeEnabled = localStorage.getItem('saahin_wake_enabled') === 'true';
let isSafetyRecOn = false;

function initApp() {
  const savedTheme = localStorage.getItem('saahin_theme') || 'default';
  if (savedTheme !== 'default') document.body.className = savedTheme;

  if (!chats.length) {
    createNewChat(false);
  } else {
    if (!chats.find(c => c.id === activeChatId)) activeChatId = chats[0].id;
    renderChatList();
    renderMessages();
  }
  populateVoiceDropdown();
  updateWakeUI();
  syncToAndroid();
}

function populateVoiceDropdown() {
  const sel = document.getElementById('voicePresetSelect');
  if (!sel) return;
  const current = localStorage.getItem('saahin_voice_preset') || 'el_aria';
  sel.innerHTML = `
    <option value="el_aria">1. Aria Express (ElevenLabs Expressive)</option>
    <option value="el_rachel">2. 11Labs Classic (Rachel Warm Female)</option>
    <option value="local_hi">3. Local Voice (Offline Hindi Female)</option>
  `;
  clonedVoices.forEach((cv, i) => {
    const opt = document.createElement('option');
    opt.value = 'custom:' + cv.id;
    opt.textContent = `${i + 4}. ${cv.name} (Cloned Voice)`;
    sel.appendChild(opt);
  });
  sel.value = current;
  if (!sel.value) sel.value = 'el_aria';
}

function syncToAndroid() {
  if (!window.AndroidBridge) return;
  const apiKey = localStorage.getItem('saahin_api_key') || '';
  const elevenKey = localStorage.getItem('saahin_eleven_key') || '';
  const userInfo = localStorage.getItem('saahin_user_info') || 'Name: Aasim';
  const voicePreset = localStorage.getItem('saahin_voice_preset') || 'el_aria';
  const appLang = localStorage.getItem('saahin_lang') || 'hi-IN';
  AndroidBridge.syncSettings(apiKey, userInfo, JSON.stringify(allowedApps), elevenKey, '', voicePreset, appLang);
}

function toggleSidebar(open) {
  document.getElementById('sidebar').classList.toggle('open', open);
  document.getElementById('sidebarOverlay').style.display = open ? 'block' : 'none';
}

function createNewChat(closeSide = true) {
  const id = 'chat_' + Date.now();
  chats.unshift({ id, title: 'New Conversation', messages: [{ role: 'ai', text: 'Assalam-o-Alaikum Aasim. Main Saahin hoon, bataiye aaj main aapki kya madad karun?' }] });
  activeChatId = id;
  saveChats();
  renderChatList();
  renderMessages();
  if (closeSide) toggleSidebar(false);
}

function deleteChat(id, e) {
  e.stopPropagation();
  chats = chats.filter(c => c.id !== id);
  if (!chats.length) createNewChat(false);
  else {
    if (activeChatId === id) activeChatId = chats[0].id;
    saveChats();
    renderChatList();
    renderMessages();
  }
}

function saveChats() {
  localStorage.setItem('saahin_chats', JSON.stringify(chats));
  localStorage.setItem('saahin_active_chat', activeChatId);
}

function renderChatList() {
  const list = document.getElementById('chatList');
  list.innerHTML = '';
  chats.forEach(c => {
    const div = document.createElement('div');
    div.className = 'chat-item' + (c.id === activeChatId ? ' active' : '');
    div.onclick = () => { activeChatId = c.id; saveChats(); renderChatList(); renderMessages(); toggleSidebar(false); };
    div.innerHTML = `<span class="chat-item-title">${escapeHtml(c.title)}</span><button class="del-chat" onclick="deleteChat('${c.id}', event)">X</button>`;
    list.appendChild(div);
  });
}

function renderMessages() {
  const box = document.getElementById('chatBox');
  box.innerHTML = '';
  const chat = chats.find(c => c.id === activeChatId);
  if (!chat) return;
  chat.messages.forEach(m => appendBubble(m.role, m.text, m.image, false));
  box.scrollTop = box.scrollHeight;
}

function appendBubble(role, text, imageUrl = null, scroll = true) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  const cleanText = text.replace(/\[ACTION:.*?\]/g, '').trim();
  let html = escapeHtml(cleanText).replace(/\n/g, '<br>');
  if (imageUrl) {
    html += `<img class="gen-img" src="${imageUrl}"><button class="dl-btn" onclick="downloadGenImg('${imageUrl}')">Save to Gallery</button>`;
  }
  div.innerHTML = html;
  box.appendChild(div);
  if (scroll) box.scrollTop = box.scrollHeight;
  return div;
}

function escapeHtml(str) {
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 115) + 'px';
}

function triggerMicTap() {
  if (window.AndroidBridge && AndroidBridge.startSingleVoice) {
    AndroidBridge.startSingleVoice();
  }
}

function onVoiceStateChange(isListening) {
  const btn = document.getElementById('micBallBtn');
  if (btn) btn.classList.toggle('listening', !!isListening);
}

function onVoiceInputReceived(spokenText) {
  const inp = document.getElementById('msgInput');
  inp.value = spokenText;
  sendMessage(true);
}

function toggleWakeMode() {
  wakeEnabled = !wakeEnabled;
  localStorage.setItem('saahin_wake_enabled', String(wakeEnabled));
  updateWakeUI();
  if (window.AndroidBridge && AndroidBridge.setBackgroundWake) {
    AndroidBridge.setBackgroundWake(wakeEnabled);
  }
}

function updateWakeUI() {
  const btn = document.getElementById('wakeToggleBtn');
  const lbl = document.getElementById('wakeLabel');
  btn.classList.toggle('active', wakeEnabled);
  lbl.textContent = wakeEnabled ? 'Hey Saahin: ON' : 'Hey Saahin: OFF';
}

function handlePhotoSelected(e) {
  const file = e.target.files[0];
  if (!file) return;
  attachedMime = file.type || 'image/jpeg';
  const reader = new FileReader();
  reader.onload = () => {
    attachedB64 = reader.result.split(',')[1];
    document.getElementById('previewImg').src = reader.result;
    document.getElementById('previewBar').style.display = 'flex';
  };
  reader.readAsDataURL(file);
}

function clearAttachment() {
  attachedB64 = null;
  document.getElementById('previewBar').style.display = 'none';
  document.getElementById('cameraVisionInput').value = '';
  document.getElementById('photoUploadInput').value = '';
}

function downloadGenImg(dataUrl) {
  if (window.AndroidBridge && AndroidBridge.saveBase64Image) {
    AndroidBridge.saveBase64Image(dataUrl);
  }
}

async function blobToDataUrl(blob) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onloadend = () => resolve(r.result);
    r.onerror = reject;
    r.readAsDataURL(blob);
  });
}

async function generateOrEditImage(apiKey, promptText, imgB64, mimeType) {
  let finalPrompt = promptText;
  if (imgB64) {
    const descRes = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{ parts: [
          { text: `Preserve the exact subject, face and pose of this photo, and apply this edit: "${promptText}". Output a concise English image prompt.` },
          { inlineData: { mimeType: mimeType, data: imgB64 } }
        ]}]
      })
    });
    const d = await descRes.json();
    const t = d?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (t) finalPrompt = t.trim();
  } else {
    const trRes = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{ parts: [{ text: `Translate this image description literally into English without adding extra objects: "${promptText}"` }] }]
      })
    });
    const d = await trRes.json();
    const t = d?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (t) finalPrompt = t.trim();
  }

  const seed = Math.floor(Math.random() * 999999);
  const url = `https://image.pollinations.ai/prompt/${encodeURIComponent(finalPrompt)}?width=1024&height=1024&seed=${seed}&model=flux&nologo=true`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Image server busy');
  return await blobToDataUrl(await res.blob());
}

async function sendMessage(fromVoice = false) {
  const inp = document.getElementById('msgInput');
  const text = inp.value.trim();
  if (!text && !attachedB64) return;

  const apiKey = (localStorage.getItem('saahin_api_key') || '').trim();
  if (!apiKey) {
    alert('Pehle Settings kholkar apni Gemini API Key paste karke Save karein.');
    openSettings();
    return;
  }

  const chat = chats.find(c => c.id === activeChatId);
  if (chat.title === 'New Conversation' && text) chat.title = text.slice(0, 28);

  const curB64 = attachedB64;
  const curMime = attachedMime;
  inp.value = '';
  inp.style.height = 'auto';
  clearAttachment();

  chat.messages.push({ role: 'user', text: text || 'Analyze this image' });
  appendBubble('user', text || 'Analyze this image');
  saveChats();
  renderChatList();

  const box = document.getElementById('chatBox');
  const loader = document.createElement('div');
  loader.className = 'msg ai';
  loader.innerHTML = '<div class="wave-dots"><span></span><span></span><span></span></div>';
  box.appendChild(loader);
  box.scrollTop = box.scrollHeight;

  const isImgReq = /(generate|create|draw|make|design|edit)\s+(an?\s+)?(image|photo|picture|art|wallpaper|logo|poster)|(image|photo|tasveer|chitra|logo|wallpaper)\s+(banao|bana\s*do|edit|badlo|generate)/i.test(text);

  try {
    if (isImgReq) {
      const imgData = await generateOrEditImage(apiKey, text, curB64, curMime);
      loader.remove();
      const doneMsg = 'Aapki image tayar hai.';
      chat.messages.push({ role: 'ai', text: doneMsg, image: imgData });
      appendBubble('ai', doneMsg, imgData);
      saveChats();
      if (fromVoice && window.AndroidBridge) AndroidBridge.speak(doneMsg);
      return;
    }

    const userInfo = localStorage.getItem('saahin_user_info') || 'Name: Aasim';
    const appLang = localStorage.getItem('saahin_lang') || 'hi-IN';
    const sysPrompt = `Tumhara naam Saahin (aur Mehnaz bhi) hai, ek intelligent female AI assistant. Language: ${appLang}. Do not use emojis in responses.
CREATOR IDENTITY: Agar koi poochhe tumhe kisne banaya, to kaho: "Mujhe Aasim ne banaya hai, aur is app ka design AI ki madad se taiyar kiya gaya hai."
PERMISSION: User ne screen par scroll, like, comment, share, subscribe aur text type karne ki poori anumati di hai.
User Info: ${userInfo} | Allowed Apps: ${JSON.stringify(allowedApps)}
Actions (reply ke bilkul end mein lagao):
- YouTube play: [ACTION:PLAY_YOUTUBE|query|LIKE,SUBSCRIBE]
- Other app search: [ACTION:SEARCH_IN_APP|pkg|query|true]
- Screen: [ACTION:SCREEN|LIKE], [ACTION:SCREEN|COMMENT|text], [ACTION:SCREEN|SUBSCRIBE], [ACTION:SCREEN|SHARE], [ACTION:SCREEN|SCROLL_DOWN], [ACTION:SCREEN|SCROLL_UP]
- Open app: [ACTION:OPEN_APP|pkg], Call: [ACTION:CALL|number], Torch: [ACTION:TORCH|ON]`;

    const contents = chat.messages.slice(-10).map((m, idx, arr) => {
      const p = [{ text: m.text }];
      if (idx === arr.length - 1 && curB64) {
        p.push({ inlineData: { mimeType: curMime, data: curB64 } });
      }
      return { role: m.role === 'user' ? 'user' : 'model', parts: p };
    });

    const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        system_instruction: { parts: [{ text: sysPrompt }] },
        contents
      })
    });
    const data = await res.json();
    loader.remove();

    if (data.error) {
      appendBubble('ai', 'API Error: ' + data.error.message);
      return;
    }

    const reply = data?.candidates?.[0]?.content?.parts?.[0]?.text || 'Jawab nahi mil saka.';
    chat.messages.push({ role: 'ai', text: reply });
    appendBubble('ai', reply);
    saveChats();
    handleActionTag(reply);
    if (fromVoice && window.AndroidBridge) AndroidBridge.speak(reply);
  } catch (err) {
    loader.remove();
    appendBubble('ai', 'Network Error: ' + err.message);
  }
}

function handleActionTag(reply) {
  const matches = [...reply.matchAll(/\[ACTION:(.*?)\]/g)];
  if (!matches.length || !window.AndroidBridge) return;
  matches.forEach((m, idx) => {
    setTimeout(() => {
      const parts = m[1].split('|');
      const cmd = parts[0].trim();
      const param = (parts[1] || '').trim();
      if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param);
      else if (cmd === 'SEARCH_IN_APP') AndroidBridge.searchInApp(param, (parts[2] || '').trim(), (parts[3] || 'true').trim() === 'true');
      else if (cmd === 'SCREEN') AndroidBridge.screenCommand(param, (parts[2] || '').trim());
      else if (cmd === 'OPEN_APP') AndroidBridge.openApp(param);
      else if (cmd === 'CALL') AndroidBridge.makeCall(param);
      else if (cmd === 'TORCH') AndroidBridge.toggleTorch(param.toUpperCase() === 'ON');
    }, idx * 1300);
  });
}

function refreshSecurityStatuses() {
  if (!window.AndroidBridge || !AndroidBridge.getSecurityStatusesJson) return;
  try {
    const st = JSON.parse(AndroidBridge.getSecurityStatusesJson());
    setBadge('badgeAcc', st.accessibility);
    setBadge('badgeAntiTheft', st.antiTheft);
    setBadge('badgeNotif', st.notification);
    document.getElementById('turnOffAntiTheftBtn').style.display = st.antiTheft ? 'block' : 'none';
  } catch (e) {}
}

function setBadge(id, isOn) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = isOn ? 'ON' : 'OFF';
  el.className = 'status-badge ' + (isOn ? 'status-on' : 'status-off');
}

function turnOffAntiTheftNow() {
  if (window.AndroidBridge && AndroidBridge.disableAntiTheftAdmin) {
    AndroidBridge.disableAntiTheftAdmin();
    setTimeout(refreshSecurityStatuses, 400);
  }
}

function openSettings() {
  document.getElementById('apiKeyInput').value = localStorage.getItem('saahin_api_key') || '';
  document.getElementById('elevenKeyInput').value = localStorage.getItem('saahin_eleven_key') || '';
  document.getElementById('langSelect').value = localStorage.getItem('saahin_lang') || 'hi-IN';
  document.getElementById('userInfoInput').value = localStorage.getItem('saahin_user_info') || 'Name: Aasim';
  populateVoiceDropdown();
  refreshSecurityStatuses();
  loadInstalledAppsUI();
  document.getElementById('settingsModal').classList.add('open');
}

function closeSettings() {
  document.getElementById('settingsModal').classList.remove('open');
}

function togglePass(id) {
  const el = document.getElementById(id);
  el.type = el.type === 'password' ? 'text' : 'password';
}

function handleCloneVoiceTap() {
  saveSettings(false);
  if (!window.AndroidBridge || !AndroidBridge.recordAndCloneVoice) return;
  const vName = document.getElementById('cloneVoiceNameInput').value.trim() || 'Cloned Voice';
  const res = AndroidBridge.recordAndCloneVoice(vName);
  const lbl = document.getElementById('cloneVoiceLabel');
  if (res === 'RECORDING') {
    lbl.textContent = 'Recording Voice... Tap again to Stop & Clone';
  } else if (res === 'CLONING') {
    lbl.textContent = 'Cloning voice on ElevenLabs... Please wait';
  } else {
    alert(res);
  }
}

function onVoiceClonedSuccess(name, voiceId) {
  clonedVoices.push({ name, id: voiceId });
  localStorage.setItem('saahin_cloned_voices', JSON.stringify(clonedVoices));
  const presetVal = 'custom:' + voiceId;
  localStorage.setItem('saahin_voice_preset', presetVal);
  populateVoiceDropdown();
  syncToAndroid();
  document.getElementById('cloneVoiceLabel').textContent = 'Cloned & Saved: ' + name;
  document.getElementById('cloneVoiceNameInput').value = '';
  alert('Voice "' + name + '" clone hokar Settings mein save ho gayi hai!');
}

function onVoiceClonedError(errMsg) {
  document.getElementById('cloneVoiceLabel').textContent = 'Start Recording Sample to Clone';
  alert('Clone Error: ' + errMsg);
}

function onVoicePresetChange(val) {
  localStorage.setItem('saahin_voice_preset', val);
  if (window.AndroidBridge && AndroidBridge.setVoicePreset) AndroidBridge.setVoicePreset(val);
}

function testVoiceNow() {
  saveSettings(false);
  if (window.AndroidBridge && AndroidBridge.testCurrentVoice) AndroidBridge.testCurrentVoice();
}

function toggleSafetyRecUI() {
  if (!window.AndroidBridge || !AndroidBridge.toggleSafetyRecorder) return;
  const res = AndroidBridge.toggleSafetyRecorder();
  if (res === 'STARTED') {
    isSafetyRecOn = true;
    setBadge('badgeSafety', true);
    document.getElementById('safetyRecLabel').textContent = 'Self-Defence Audio Recorder (Recording...)';
  } else if (res.startsWith('SAVED:')) {
    isSafetyRecOn = false;
    setBadge('badgeSafety', false);
    document.getElementById('safetyRecLabel').textContent = 'Saved in ' + res.replace('SAVED: ', '');
  } else {
    alert(res);
  }
}

function applyTheme(t) {
  document.body.className = t === 'default' ? '' : t;
  localStorage.setItem('saahin_theme', t);
}

function loadInstalledAppsUI() {
  const box = document.getElementById('installedAppsList');
  if (!window.AndroidBridge || !AndroidBridge.getInstalledApps) return;
  try {
    const apps = JSON.parse(AndroidBridge.getInstalledApps());
    box.innerHTML = '';
    apps.forEach(a => {
      const row = document.createElement('div');
      row.className = 'app-perm-row';
      const checked = !!allowedApps[a.pkg];
      row.innerHTML = `<span>${escapeHtml(a.name)}</span><input type="checkbox" ${checked ? 'checked' : ''} onchange="toggleAppPerm('${a.pkg}', '${escapeHtml(a.name)}', this.checked)">`;
      box.appendChild(row);
    });
  } catch (e) {}
}

function toggleAppPerm(pkg, name, isChecked) {
  if (isChecked) allowedApps[pkg] = name;
  else delete allowedApps[pkg];
}

function saveSettings(closeAfter = true) {
  localStorage.setItem('saahin_api_key', document.getElementById('apiKeyInput').value.trim());
  localStorage.setItem('saahin_eleven_key', document.getElementById('elevenKeyInput').value.trim());
  localStorage.setItem('saahin_lang', document.getElementById('langSelect').value);
  localStorage.setItem('saahin_user_info', document.getElementById('userInfoInput').value.trim());
  localStorage.setItem('saahin_voice_preset', document.getElementById('voicePresetSelect').value);
  localStorage.setItem('saahin_allowed_apps', JSON.stringify(allowedApps));
  syncToAndroid();
  if (closeAfter) closeSettings();
}

window.addEventListener('focus', refreshSecurityStatuses);
initApp();
</script>
</body>
</html>
'''
with open("app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(clean_html)
print("Part 2 v1.9.0 Done!")
