import os

os.makedirs(".github/workflows", exist_ok=True)
wf_content = """name: build

on:
  push:
    branches: [ main, master ]
  workflow_dispatch:

permissions:
  contents: write

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'

      - name: Build Debug APK
        run: |
          GRADLEW_PATH=$(find . -maxdepth 3 -name "gradlew" | head -n 1)
          PROJECT_DIR=$(dirname "$GRADLEW_PATH")
          echo "Found project in: $PROJECT_DIR"
          cd "$PROJECT_DIR"
          chmod +x gradlew
          ./gradlew assembleDebug
          cp app/build/outputs/apk/debug/app-debug.apk "$GITHUB_WORKSPACE/Saahin-AI-v1.6.0.apk"

      - name: Publish Direct APK to GitHub Releases
        uses: softprops/action-gh-release@v2
        with:
          tag_name: v1.6.0-apk
          name: Saahin AI v1.6.0 (Direct APK)
          files: Saahin-AI-v1.6.0.apk
"""
with open(".github/workflows/build_apk.yml", "w", encoding="utf-8") as f:
    f.write(wf_content)

bg_path = "app/src/main/java/com/wasim/saahinai/SaahinBackgroundService.kt"
if os.path.exists(bg_path):
    with open(bg_path, "r", encoding="utf-8") as f:
        bg = f.read()

    if "setupFloatingCyanBall()\n    }" in bg:
        bg = bg.replace("setupFloatingCyanBall()\n    }", "setupFloatingCyanBall()\n        handler.postDelayed({ startListeningOnce() }, 500)\n    }")

    old_res = """                    override fun onResults(results: Bundle?) {
                        isListeningNow = false
                        val best = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                        if (best.isNotEmpty()) {
                            if (!handleZeroLatencyOfflineCommand(best)) {
                                askGeminiInBackground(best)
                            }
                        }
                    }"""

    new_res = """                    override fun onResults(results: Bundle?) {
                        isListeningNow = false
                        val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                        val joined = matches.joinToString(" ").lowercase(Locale.getDefault())
                        val best = matches.firstOrNull() ?: ""
                        val wakeWords = listOf("hey saahin", "ok saahin", "hello saahin", "saahin", "sahin", "mehnaz", "साहिन", "मेहनाज")
                        val hasWake = wakeWords.any { joined.contains(it) }
                        if (best.isNotEmpty() && hasWake) {
                            val wakeRegex = Regex("(?i)(hey\\\\s*|ok\\\\s*|hello\\\\s*|wake\\\\s*up\\\\s*)?(saahin|sahin|mehnaz|साहिन|मेहनाज)")
                            val cleaned = best.replace(wakeRegex, "").trim()
                            if (cleaned.isEmpty()) {
                                speak("Ji Aasim, boliye!")
                            } else if (!handleZeroLatencyOfflineCommand(cleaned)) {
                                askGeminiInBackground(cleaned)
                            }
                        }
                        handler.postDelayed({ startListeningOnce() }, 450)
                    }"""

    bg = bg.replace(old_res, new_res)
    bg = bg.replace("override fun onError(error: Int) {\n                        isListeningNow = false\n                    }",
                    "override fun onError(error: Int) {\n                        isListeningNow = false\n                        handler.postDelayed({ startListeningOnce() }, 900)\n                    }")
    with open(bg_path, "w", encoding="utf-8") as f:
        f.write(bg)

print("Ready to push v1.6.0 direct APK!")
