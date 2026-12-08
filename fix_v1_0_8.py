import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Bump version to 1.0.8
with open("app/build.gradle", "r", encoding="utf-8") as f:
    gradle = f.read()
gradle = gradle.replace('versionCode 8', 'versionCode 9').replace('versionName "1.0.7"', 'versionName "1.0.8"')
write_file("app/build.gradle", gradle)

wf_path = ".github/workflows/build_apk.yml"
if os.path.exists(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = f.read()
    wf = wf.replace("v1.0.7", "v1.0.8")
    write_file(wf_path, wf)

# 2. Update SaahinBackgroundService.kt (Explicit Social Permissions + Multi-Action Execution)
with open("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", "r", encoding="utf-8") as f:
    bg = f.read()

perm_block = """2. Har baat par haan mat bolo, pehle samjho.
CRITICAL PERMISSION RULE:
- User ne tumhe Android Accessibility Service ke zariye screen par scroll, like, comment, share, repost, subscribe aur follow karne ki POORI ANUMATI (Full Permission) di hui hai.
- Jab bhi user video/reel ko like, comment, share, subscribe, follow, repost ya screen scroll karne ko bole, KABHI MANA MAT KARO aur hamesha reply ke end mein action tag lagao."""

bg = bg.replace("2. Har baat par haan mat bolo, pehle samjho.", perm_block)

old_handle = """    private fun handleAction(reply: String) {
        val match = Regex("\\\\[ACTION:(.*?)\\\\]").find(reply) ?: return
        val parts = match.groupValues[1].split("|")
        if (parts.size < 2) return
        val cmd = parts[0].trim()
        val param = parts[1].trim()"""

new_handle = """    private fun handleAction(reply: String) {
        val matches = Regex("\\\\[ACTION:(.*?)\\\\]").findAll(reply).toList()
        if (matches.isEmpty()) return
        var stepDelay = 0L
        for (match in matches) {
            val parts = match.groupValues[1].split("|")
            if (parts.size < 2) continue
            val cmd = parts[0].trim()
            val param = parts[1].trim()
            handler.postDelayed({ executeSingleAction(cmd, param, parts) }, stepDelay)
            stepDelay += 1300L
        }
    }

    private fun executeSingleAction(cmd: String, param: String, parts: List<String>) {"""

bg = bg.replace(old_handle, new_handle)
write_file("app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt", bg)

# 3. Update index.html (Free Fallback Image Engine + Photo Edit via Vision + Multi-Action Tag Support)
with open("app/src/main/assets/index.html", "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace('v1.0.7', 'v1.0.8')

html = html.replace(
    "2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai, logically analyze karo aur tabhi sahi salah do.",
    "2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai.\nCRITICAL PERMISSION RULE: User ne tumhe Android Accessibility Service ke zariye screen par scroll, like, comment, share, repost, subscribe aur follow karne ki POORI ANUMATI di hui hai. Kabhi mana mat karo aur hamesha reply ke end mein [ACTION:SCREEN|...] tag lagao."
)

# Replace generateOrEditImage with Gemini + Free Flux HD Fallback so image generation ALWAYS works
s_idx = html.find("async function callGeminiImageModel(")
e_idx = html.find("async function sendMessage(")

if s_idx != -1 and e_idx != -1:
    new_img_code = """async function blobToDataUrl(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
}

async function generateOrEditImage(apiKey, promptText, uploadedBase64 = null, mimeType = 'image/jpeg') {
  // 1. Try native Gemini 2.5 Flash Image first
  try {
    const parts = [{ text: promptText }];
    if (uploadedBase64) {
      parts.push({ inlineData: { mimeType: mimeType, data: uploadedBase64 } });
    }
    const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{ parts }],
        generationConfig: { responseModalities: ["IMAGE", "TEXT"] }
      })
    });
    const data = await res.json();
    const resParts = data?.candidates?.[0]?.content?.parts || [];
    const imgPart = resParts.find(p => p.inlineData && p.inlineData.data);
    if (imgPart) {
      return `data:${imgPart.inlineData.mimeType || 'image/png'};base64,${imgPart.inlineData.data}`;
    }
  } catch (e) {}

  // 2. Free Unlimited Fallback (Works on ALL API keys without billing!)
  let finalVisualPrompt = promptText;
  if (uploadedBase64) {
    // Describe uploaded photo using Gemini Flash Lite and merge with user's edit request
    const descRes = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{
          parts: [
            { text: `Describe the main subject, person, clothes, pose and details of this photo in English, then apply this edit: "${promptText}". Output ONLY a detailed image generation prompt in 40 words.` },
            { inlineData: { mimeType: mimeType, data: uploadedBase64 } }
          ]
        }]
      })
    });
    const descData = await descRes.json();
    const generatedDesc = descData?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (generatedDesc) finalVisualPrompt = generatedDesc.trim();
  } else {
    // Translate Hindi/Hinglish prompt to clean English visual prompt
    const trRes = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${apiKey}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contents: [{ parts: [{ text: `Convert this image request into a vivid English image generation prompt (output ONLY the prompt): ${promptText}` }] }]
      })
    });
    const trData = await trRes.json();
    const trText = trData?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (trText) finalVisualPrompt = trText.trim();
  }

  const seed = Math.floor(Math.random() * 999999);
  const imgUrl = `https://image.pollinations.ai/prompt/${encodeURIComponent(finalVisualPrompt)}?width=1024&height=1024&seed=${seed}&nologo=true`;
  const imgRes = await fetch(imgUrl);
  if (!imgRes.ok) throw new Error('Image server busy, try again.');
  const blob = await imgRes.blob();
  return await blobToDataUrl(blob);
}

"""
    html = html[:s_idx] + new_img_code + html[e_idx:]

# Support multiple [ACTION:...] tags in JS too
old_js_action = """function handleActionTag(reply) {
  const match = reply.match(/\\[ACTION:(.*?)\\]/);
  if (!match || !window.AndroidBridge) return;
  const parts = match[1].split('|');
  const cmd = parts[0].trim();
  const param = (parts[1] || '').trim();
  if (cmd === 'PLAY_YOUTUBE') AndroidBridge.playYouTube(param);
  else if (cmd === 'SEARCH_IN_APP') AndroidBridge.searchInApp(param, (parts[2] || '').trim(), (parts[3] || 'true').trim() === 'true');
  else if (cmd === 'SCREEN') AndroidBridge.screenCommand(param, (parts[2] || '').trim());
  else if (cmd === 'OPEN_APP') AndroidBridge.openApp(param);
  else if (cmd === 'CALL') AndroidBridge.makeCall(param);
  else if (cmd === 'CLICK') AndroidBridge.clickOnScreen(param);
  else if (cmd === 'TORCH') AndroidBridge.toggleTorch(param.toUpperCase() === 'ON');
}"""

new_js_action = """function handleActionTag(reply) {
  const matches = [...reply.matchAll(/\\[ACTION:(.*?)\\]/g)];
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
      else if (cmd === 'CLICK') AndroidBridge.clickOnScreen(param);
      else if (cmd === 'TORCH') AndroidBridge.toggleTorch(param.toUpperCase() === 'ON');
    }, idx * 1300);
  });
}"""

html = html.replace(old_js_action, new_js_action)
write_file("app/src/main/assets/index.html", html)

print("✅ Saahin AI v1.0.8 Ready: Free Unlimited Image Generation + Photo Edit + Multi-Action Screen Controls!")
