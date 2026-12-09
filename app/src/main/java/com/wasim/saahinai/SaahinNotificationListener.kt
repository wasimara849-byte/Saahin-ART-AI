package com.wasim.saahinai

import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

class SaahinNotificationListener : NotificationListenerService() {

    companion object {
        var lastNotificationSummary: String = "Abhi koi naya notification nahi hai."
        var lastSenderApp: String = ""
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        val pkg = sbn?.packageName ?: return
        if (pkg == packageName || pkg == "android" || pkg == "com.android.systemui") return
        val extras = sbn.notification?.extras ?: return
        val title = extras.getString("android.title") ?: ""
        val text = extras.getCharSequence("android.text")?.toString() ?: ""
        if (title.isNotEmpty() && text.isNotEmpty()) {
            lastSenderApp = pkg
            lastNotificationSummary = "App ($pkg) se $title ka message aaya hai: $text"
        }
    }
}
