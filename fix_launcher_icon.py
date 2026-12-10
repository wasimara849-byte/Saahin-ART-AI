import os

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Create clean vector foreground & background icons in drawable
bg_xml = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#0B0F19"
        android:pathData="M0,0h108v108h-108z" />
</vector>
'''
write_file("app/src/main/res/drawable/ic_launcher_background.xml", bg_xml)

fg_xml = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#38BDF8"
        android:pathData="M54,28 A26,26 0 1,1 53.99,28 Z M54,38 A16,16 0 1,0 54.01,38 Z" />
</vector>
'''
write_file("app/src/main/res/drawable/ic_launcher_foreground.xml", fg_xml)

# 2. Create adaptive mipmap-anydpi-v26 icons for both ic_launcher and ic_launcher_round
adaptive_icon = r'''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
'''
write_file("app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml", adaptive_icon)
write_file("app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml", adaptive_icon)

print("App launcher icons created successfully!")
