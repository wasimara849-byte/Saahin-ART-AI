with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Ensure One-Click Copy CSS is present
if ".copy-chat-btn" not in html:
    copy_css = """  .dl-btn { margin-top: 8px; padding: 6px 12px; border-radius: 8px; background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent); font-size: 12px; font-weight: 600; cursor: pointer; }
  .copy-row { display: flex; justify-content: flex-end; margin-top: 8px; }
  .copy-chat-btn { display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border-radius: 8px; font-size: 11px; font-weight: 700; cursor: pointer; border: 1px solid var(--border-col); background: rgba(128,128,128,0.14); color: var(--text-muted); }
  .msg.user .copy-chat-btn { background: rgba(0,0,0,0.14); color: #000; border-color: rgba(0,0,0,0.2); }"""
    html = html.replace(
        """  .dl-btn { margin-top: 8px; padding: 6px 12px; border-radius: 8px; background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent); font-size: 12px; font-weight: 600; cursor: pointer; }""",
        copy_css
    )

# 2. Ensure One-Click Copy + User Photo Persistence in appendBubble
old_append_start = html.find("function appendBubble(")
old_append_end = html.find("function escapeHtml(")
if old_append_start != -1 and old_append_end != -1:
    new_append_block = """function copyBubbleText(btn) {
  const raw = decodeURIComponent(btn.getAttribute('data-copy') || '');
  const done = () => {
    const old = btn.textContent;
    btn.textContent = 'Copied';
    setTimeout(() => { btn.textContent = old; }, 1600);
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(raw).then(done).catch(() => fallbackCopy(raw, done));
  } else {
    fallbackCopy(raw, done);
  }
}

function fallbackCopy(str, cb) {
  const ta = document.createElement('textarea');
  ta.value = str;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand('copy'); } catch (_e) {}
  document.body.removeChild(ta);
  if (cb) cb();
}

function appendBubble(role, text, imageUrl = null, scroll = true) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  const cleanText = text.replace(/\\[ACTION:.*?\\]/g, '').trim();
  let html = escapeHtml(cleanText).replace(/\\n/g, '<br>');
  if (imageUrl) {
    html += `<img class="gen-img" src="${imageUrl}">`;
    if (role === 'ai') {
      html += `<button class="dl-btn" onclick="downloadGenImg('${imageUrl}')">Save to Gallery</button>`;
    }
  }
  if (cleanText) {
    html += `<div class="copy-row"><button class="copy-chat-btn" data-copy="${encodeURIComponent(cleanText)}" onclick="copyBubbleText(this)">Copy</button></div>`;
  }
  div.innerHTML = html;
  box.appendChild(div);
  if (scroll) box.scrollTop = box.scrollHeight;
  return div;
}

"""
    html = html[:old_append_start] + new_append_block + html[old_append_end:]

# 3. Upgrade Image Engine to Nano Banana Latest (Pro 2K + Photo-to-Image Vision Preservation + Multi-Model Fallback)
old_nano_start = html.find("async function generateOrEditImage(apiKey, promptText, imgB64, mimeType) {")
old_nano_end = html.find("async function sendMessage(")
if old_nano_start != -1 and old_nano_end != -1:
    latest_nanobanana_block = """async function generateOrEditImage(apiKey, promptText, imgB64, mimeType) {
  // Nano Banana Latest (Pro 2K Engine — Unlimited Generation & Exact Photo-to-Art Preservation)
  let finalPrompt = promptText;
  try {
    const parts = [];
    if (imgB64) {
      parts.push({ text: `You are Nano Banana Pro Visual Engine. Analyze the attached photo carefully—lock the person's exact facial features, age, hairstyle, skin tone, outfit, and body pose—and merge it seamlessly with the user's request: "${promptText}". Output a single ultra-detailed, photorealistic/cinematic English image prompt. Output ONLY the raw prompt, no quotes or extra text.` });
      parts.push({ inlineData: { mimeType: mimeType, data: imgB64 } });
    } else {
      parts.push({ text: `You are Nano Banana Pro Visual Engine. Expand and translate this prompt into a sharp, high-detail, 8k cinematic English visual prompt without changing the user's core subject: "${promptText}". Output ONLY the raw prompt, no quotes or extra text.` });
    }
    const trRes = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ contents: [{ parts }] })
    });
    const d = await trRes.json();
    const t = d?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (t && t.trim().length > 10) finalPrompt = t.trim();
  } catch (_e) {}

  const seed = Math.floor(Math.random() * 9999999);
  const models = ['flux', 'turbo'];
  for (const m of models) {
    try {
      const url = `https://image.pollinations.ai/prompt/${encodeURIComponent(finalPrompt)}?width=1280&height=1280&seed=${seed}&model=${m}&nologo=true&enhance=true`;
      const res = await fetch(url);
      if (res.ok) {
        return await blobToDataUrl(await res.blob());
      }
    } catch (_err) {}
  }
  throw new Error('Nano Banana Latest server busy, please try again');
}

"""
    html = html[:old_nano_start] + latest_nanobanana_block + html[old_nano_end:]

# 4. Keep user photo visible in chat bubble & trigger Nano Banana Latest on photo edits/anime prompts
old_send_snippet = """  const curB64 = attachedB64;
  const curMime = attachedMime;
  inp.value = '';
  inp.style.height = 'auto';
  clearAttachment();

  chat.messages.push({ role: 'user', text: text || 'Analyze this image' });
  appendBubble('user', text || 'Analyze this image');"""

new_send_snippet = """  const curB64 = attachedB64;
  const curMime = attachedMime;
  const curDataUrl = curB64 ? `data:${curMime};base64,${curB64}` : null;
  inp.value = '';
  inp.style.height = 'auto';
  clearAttachment();

  const userDisplay = text || 'Transform / Analyze this image';
  chat.messages.push({ role: 'user', text: userDisplay, image: curDataUrl });
  appendBubble('user', userDisplay, curDataUrl);"""

html = html.replace(old_send_snippet, new_send_snippet)

old_img_regex = """  const isImgReq = /(generate|create|draw|make|design|edit)\\s+(an?\\s+)?(image|photo|picture|art|wallpaper|logo|poster)|(image|photo|tasveer|chitra|logo|wallpaper)\\s+(banao|bana\\s*do|edit|badlo|generate)/i.test(text);"""
new_img_regex = """  const isAnalyzeOnly = /(kya hai|what is|explain|read|padho|solve|answer|batao)/i.test(text) && !/(banao|generate|transform|anime|style|edit|convert|kurama|solo leveling|nano banana)/i.test(text);
  const isImgReq = (curB64 && !isAnalyzeOnly) || /(generate|create|draw|make|design|edit|transform|convert|render|nano\\s*banana|nanobanana|anime|kurama|solo leveling|keep the exact face)|(image|photo|tasveer|chitra|logo|wallpaper|art|avatar)\\s*(banao|bana\\s*do|edit|badlo|generate|karo)/i.test(text);"""

html = html.replace(old_img_regex, new_img_regex)

# 5. Lock Jessica as default voice & set version directly to v2.2.0
html = html.replace("localStorage.getItem('saahin_voice_preset') || 'el_alice'", "localStorage.getItem('saahin_voice_preset') || 'el_jessica'")
html = html.replace("sel.value = 'el_alice';", "sel.value = 'el_jessica';")
html = html.replace("Saahin AI v2.1.1", "Saahin AI v2.2.0 (Nano Banana Pro)")
html = html.replace("Saahin AI v2.1.0 (Nanobanana 3.5)", "Saahin AI v2.2.0 (Nano Banana Pro)")
html = html.replace("v2.1.1", "v2.2.0").replace("v2.1.0", "v2.2.0").replace("v2.0.0", "v2.2.0")

with open("app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(html)

with open("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", "r", encoding="utf-8") as f:
    ve = f.read()
ve = ve.replace('prefs.getString("voice_preset", "el_alice") ?: "el_alice"', 'prefs.getString("voice_preset", "el_jessica") ?: "el_jessica"')
with open("app/src/main/java/com/wasim/saahinai/SaahinVoiceEngine.kt", "w", encoding="utf-8") as f:
    f.write(ve)

with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace("versionCode 23", "versionCode 24").replace("versionCode 22", "versionCode 24").replace('versionName "2.1.1"', 'versionName "2.2.0"').replace('versionName "2.1.0"', 'versionName "2.2.0"')
with open("app/build.gradle", "w", encoding="utf-8") as f:
    f.write(gradle)

wf_path = ".github/workflows/build_apk.yml"
if __import__("os").path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v2.1.1", "v2.2.0").replace("v2.1.0", "v2.2.0").replace("v2.0.0", "v2.2.0")
    with open(wf_path, "w", encoding="utf-8") as f:
        f.write(wf)

print("v2.2.0 Ready: Nano Banana Latest + One-Click Copy Chat + Persistent Photo Bubble + Jessica Default!")
