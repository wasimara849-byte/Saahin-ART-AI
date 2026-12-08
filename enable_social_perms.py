files = [
    "app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt",
    "app/src/main/assets/index.html"
]

permission_rule = """CRITICAL PERMISSION RULE:
- User ne tumhe Android Accessibility Service ke zariye screen par scroll, like, comment, share, repost, subscribe aur follow karne ki POORI ANUMATI (Full Permission) di hui hai.
- Jab bhi user video/reel ko like, comment, share, subscribe, follow, repost ya screen scroll karne ko bole, KABHI MANA MAT KARO aur kabhi mat bolo ki tumhare paas anumati nahi hai.
- Hamesha turant action tag lagao:
  * Scroll niche/aage: [ACTION:SCREEN|SCROLL_DOWN]
  * Scroll upar/peeche: [ACTION:SCREEN|SCROLL_UP]
  * Like: [ACTION:SCREEN|LIKE]
  * Subscribe / Follow: [ACTION:SCREEN|SUBSCRIBE]
  * Share: [ACTION:SCREEN|SHARE]
  * Repost: [ACTION:SCREEN|REPOST]
  * Comment: [ACTION:SCREEN|COMMENT|user_ka_comment]
  * Hint se video play: [ACTION:SCREEN|PLAY_HINT|video_hint]"""

for path in files:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("2. Har baat par haan mat bolo, pehle samjho.", "2. Har baat par haan mat bolo, pehle samjho.\n" + permission_rule)
    text = text.replace("2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai, logically analyze karo aur tabhi sahi salah do.", "2. Har baat par 'haan' mat bolo. Pehle samjho ki user kya keh raha hai, logically analyze karo aur tabhi sahi salah do.\n" + permission_rule)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

print("✅ Social automation permission enabled in AI prompt!")
