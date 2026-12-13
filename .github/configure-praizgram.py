#!/usr/bin/env python3
from pathlib import Path
import re
import shutil
import sys

root = Path("upstream")
icon_src = Path(".github/assets/praizgram-launcher.webp")
if not icon_src.is_file():
    raise SystemExit("Praizgram launcher icon is missing from the repository.")

# Give Praizgram its own Android package while retaining Telegram's internal namespace.
app_gradle = root / "TMessagesProj_App/build.gradle"
gradle_text = app_gradle.read_text()
old = "defaultConfig.applicationId = APP_PACKAGE"
if gradle_text.count(old) != 1:
    raise SystemExit("Expected exactly one applicationId declaration in TMessagesProj_App/build.gradle.")
app_gradle.write_text(gradle_text.replace(old, 'defaultConfig.applicationId = "com.praizgram.app"', 1))

# Use the supplied artwork as the launcher icon in every debug/release manifest variant.
resource_dir = root / "TMessagesProj/src/main/res/drawable-nodpi"
resource_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(icon_src, resource_dir / "praizgram_launcher.webp")

# The standalone APK has its own manifest and expects this dedicated launcher resource.
mipmap_dir = root / "TMessagesProj/src/main/res/mipmap-nodpi"
mipmap_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(icon_src, mipmap_dir / "praizgram_launcher.webp")

standalone_resource_dir = root / "TMessagesProj_AppStandalone/src/main/res/drawable-nodpi"
standalone_resource_dir.mkdir(parents=True, exist_ok=True)
shutil.copy2(icon_src, standalone_resource_dir / "praizgram_launcher_sa.webp")

config_dir = root / "TMessagesProj/config"
updated_manifests = 0
for manifest in config_dir.rglob("AndroidManifest*.xml"):
    content = manifest.read_text()
    changed = content.replace("@mipmap/ic_launcher_round", "@drawable/praizgram_launcher")
    changed = changed.replace("@mipmap/ic_launcher", "@drawable/praizgram_launcher")
    if changed != content:
        manifest.write_text(changed)
        updated_manifests += 1
if updated_manifests < 2:
    raise SystemExit(f"Expected to update debug and release manifests; updated {updated_manifests}.")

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
for manifest in config_dir.glob("AndroidManifest*.xml"):
    content = manifest.read_text()
    if "@mipmap/ic_launcher" in content:
        raise SystemExit(f"Stock launcher icon reference remains in {manifest}.")
print(f"Praizgram identity configured; updated {updated_manifests} manifest variants.")
