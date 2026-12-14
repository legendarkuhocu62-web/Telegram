#!/usr/bin/env python3
from pathlib import Path
import re
import shutil
import sys

root = Path("upstream")
# Keep the standard Praizgram app identity icon as the default. Sonic is an
# optional character icon registered separately by apply-sonic-icons.py.

# Give Praizgram its own Android package while retaining Telegram's internal namespace.
app_gradle = root / "TMessagesProj_App/build.gradle"
gradle_text = app_gradle.read_text()
old = "defaultConfig.applicationId = APP_PACKAGE"
if gradle_text.count(old) != 1:
    raise SystemExit("Expected exactly one applicationId declaration in TMessagesProj_App/build.gradle.")
app_gradle.write_text(gradle_text.replace(old, 'defaultConfig.applicationId = "com.praizgram.app"', 1))

# AppName and AppNameBeta are the labels used by release and debug manifests.
strings = root / "TMessagesProj/src/main/res/values/strings.xml"
text = strings.read_text()
for key, value in (("AppName", "Praizgram"), ("AppNameBeta", "Praizgram")):
    pattern = rf'(<string\s+name="{key}">).*?(</string>)'
    text, count = re.subn(pattern, rf'\g<1>{value}\g<2>', text, count=1)
    if count != 1:
        raise SystemExit(f"Could not update {key} in the default strings resource.")
strings.write_text(text)

# Guard against accidentally producing an APK with the stock launcher identity.
if 'defaultConfig.applicationId = "com.praizgram.app"' not in app_gradle.read_text():
    raise SystemExit("Praizgram applicationId verification failed.")
# Verify the app label and package identity only; the upstream default launcher
# resource is intentionally retained, while character icons are activity aliases.
print(f"Praizgram identity configured; updated {updated_manifests} manifest variants.")
