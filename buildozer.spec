[app]

# App identity
title           = Financial Tracker
package.name    = financialtracker
package.domain  = org.ibcsia

# Source
source.dir      = .
source.include_exts = py,png,jpg,kv,atlas,db

# Version
version         = 1.0

# Requirements — all Python packages needed on Android
requirements = python3,kivy==2.2.1,kivymd==1.1.1,sqlite3,android

# Orientation
orientation     = portrait

# Android settings
android.permissions     = INTERNET, WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE
android.api             = 33
android.minapi          = 21
android.ndk             = 25b
android.archs           = arm64-v8a, armeabi-v7a

# App icon (replace with your own 512×512 PNG if desired)
# icon.filename = %(source.dir)s/icon.png

# Fullscreen (0 = show status bar, 1 = fullscreen)
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 1
