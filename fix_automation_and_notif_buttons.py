import os, glob

# 1. Detect exact NotificationListenerService class name in project
notif_class = "SaahinNotificationListener"
for fp in glob.glob("app/src/main/java/com/wasim/saahinai/*.kt"):
    if "Notification" in os.path.basename(fp):
        notif_class = os.path.splitext(os.path.basename(fp))[0]
        break

print(f"Detected Notification Listener class: {notif_class}")

# 2. Register NotificationListenerService in AndroidManifest.xml if missing
manifest_path = "app/src/main/AndroidManifest.xml"
with open(manifest_path, "r", encoding="utf-8") as f:
    manifest = f.read()

if notif_class not in manifest:
    notif_service_xml = f'''        <service
            android:name=".{notif_class}"
            android:label="Saahin Smart Notification Reader"
            android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE"
            android:exported="true">
            <intent-filter>
                <action android:name="android.service.notification.NotificationListenerService" />
            </intent-filter>
        </service>
'''
    manifest = manifest.replace("</application>", notif_service_xml + "    </application>")
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(manifest)
    print("Registered NotificationListenerService in AndroidManifest.xml!")

# 3. Add openAccessibilitySettings & openNotificationListenerSettings to MainActivity.kt
ma_path = "app/src/main/java/com/wasim/saahinai/MainActivity.kt"
with open(ma_path, "r", encoding="utf-8") as f:
    ma = f.read()

bridge_methods = r'''
        @JavascriptInterface
        fun openAccessibilitySettings() {
            runOnUiThread {
                try {
                    val intent = android.content.Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
                        addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    startActivity(intent)
                    Toast.makeText(this@MainActivity, "Installed apps mein jaakar Saahin AI ko ON karein", Toast.LENGTH_LONG).show()
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Accessibility error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun openNotificationListenerSettings() {
            runOnUiThread {
                try {
                    val intent = android.content.Intent(android.provider.Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).apply {
                        addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    startActivity(intent)
                    Toast.makeText(this@MainActivity, "Saahin Smart Notification Reader ko Allow karein", Toast.LENGTH_LONG).show()
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Notification settings error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }
'''

if "fun openNotificationListenerSettings()" not in ma:
    ma = ma.replace(
        "        @JavascriptInterface\n        fun openAntiTheftAdmin() {",
        bridge_methods + "\n        @JavascriptInterface\n        fun openAntiTheftAdmin() {"
    )
    with open(ma_path, "w", encoding="utf-8") as f:
        f.write(ma)
    print("Added openAccessibilitySettings & openNotificationListenerSettings to MainActivity.kt!")

# 4. Ensure index.html buttons wire directly to AndroidBridge methods
html_path = "app/src/main/assets/index.html"
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# Wire button onclicks reliably
import re
html = re.sub(
    r'onclick="[^"]*"(\s*>\s*<span>[^<]*(Screen|YouTube Automation)[^<]*</span>)',
    r'onclick="triggerAccessibilityBtn()"\1',
    html,
    flags=re.IGNORECASE
)
html = re.sub(
    r'onclick="[^"]*"(\s*>\s*<span>[^<]*(Notification Reader)[^<]*</span>)',
    r'onclick="triggerNotifReaderBtn()"\1',
    html,
    flags=re.IGNORECASE
)

helper_fns = """function triggerAccessibilityBtn() {
  if (window.AndroidBridge && AndroidBridge.openAccessibilitySettings) {
    AndroidBridge.openAccessibilitySettings();
  }
}
function triggerNotifReaderBtn() {
  if (window.AndroidBridge && AndroidBridge.openNotificationListenerSettings) {
    AndroidBridge.openNotificationListenerSettings();
  }
}
"""

if "function triggerNotifReaderBtn()" not in html:
    html = html.replace("function startAasimVoiceEnroll() {", helper_fns + "\nfunction startAasimVoiceEnroll() {")

html = html.replace("v3.1.0", "v3.1.1")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

print("Saahin AI v3.1.1 updated successfully!")
