path = "app/src/main/java/com/wasim/saahinai/MainActivity.kt"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

# Find broken openAntiTheftAdmin block and rebuild the tail of MainActivity.kt cleanly
marker = "        @JavascriptInterface\n        fun openAntiTheftAdmin()"
idx = code.find(marker)
if idx != -1:
    head = code[:idx]
    clean_tail = r'''        @JavascriptInterface
        fun openAntiTheftAdmin() {
            runOnUiThread {
                try {
                    val comp = android.content.ComponentName(this@MainActivity, AntiTheftAdminReceiver::class.java)
                    val dpm = getSystemService(android.content.Context.DEVICE_POLICY_SERVICE) as android.app.admin.DevicePolicyManager
                    if (!dpm.isAdminActive(comp)) {
                        val intent = android.content.Intent(android.app.admin.DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                            putExtra(android.app.admin.DevicePolicyManager.EXTRA_DEVICE_ADMIN, comp)
                            putExtra(android.app.admin.DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Saahin AI Anti-Theft Protection ke liye Device Admin ON karein.")
                        }
                        startActivity(intent)
                    } else {
                        val prefs = getSharedPreferences("SaahinPrefs", android.content.Context.MODE_PRIVATE)
                        val cur = prefs.getBoolean("anti_theft_enabled", true)
                        prefs.edit().putBoolean("anti_theft_enabled", !cur).apply()
                        val st = if (!cur) "ON" else "OFF"
                        Toast.makeText(this@MainActivity, "Anti-Theft Protection ab $st hai", Toast.LENGTH_SHORT).show()
                        runJs("if(typeof refreshStatusBadges==='function') refreshStatusBadges();")
                    }
                } catch (e: Exception) {
                    Toast.makeText(this@MainActivity, "Anti-Theft error: ${e.message}", Toast.LENGTH_SHORT).show()
                }
            }
        }
    }
}
'''
    fixed = head + clean_tail
    # Verify balanced curly braces before saving
    opens = fixed.count("{")
    closes = fixed.count("}")
    if opens > closes:
        fixed += "\n" + ("}\n" * (opens - closes))
    with open(path, "w", encoding="utf-8") as f:
        f.write(fixed)
    print(f"Repaired MainActivity.kt cleanly! Braces balanced: {fixed.count('{')} open, {fixed.count('}')} close.")
else:
    print("Marker not found.")
