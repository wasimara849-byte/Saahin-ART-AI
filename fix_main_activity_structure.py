path = "app/src/main/java/com/wasim/saahinai/MainActivity.kt"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

# Check brace balance and inspect around openAntiTheftAdmin / verifyLiveSpeakerVoice
lines = code.splitlines()
for idx, line in enumerate(lines, 1):
    if any(k in line for k in ["class WebAppInterface", "openAntiTheftAdmin", "verifyLiveSpeakerVoice", "openVideoEditorPicker", "onActivityResult"]):
        start = max(0, idx - 3)
        end = min(len(lines), idx + 8)
        print(f"--- Line {idx} ---")
        for j in range(start, end):
            print(f"{j+1}: {lines[j]}")
