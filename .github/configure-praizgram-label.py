#!/usr/bin/env python3
from pathlib import Path
import re, shutil

root = Path("upstream")
icon_src = Path(".github/assets/praizgram-launcher.webp")
if not icon_src.is_file():
    raise SystemExit("Praizgram/Sonic launcher artwork is missing.")

for folder in ("drawable-nodpi", "mipmap-nodpi"):
    target = root / "TMessagesProj/src/main/res" / folder
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(icon_src, target / "praizgram_launcher.webp")

config_dir = root / "TMessagesProj/config"
updated = 0
for manifest in config_dir.rglob("AndroidManifest*.xml"):
    content = manifest.read_text(encoding="utf-8")
    changed = content.replace("@mipmap/ic_launcher_round", "@drawable/praizgram_launcher")
    changed = changed.replace("@mipmap/ic_launcher", "@drawable/praizgram_launcher")
    if changed != content:
        manifest.write_text(changed, encoding="utf-8")
        updated += 1

strings = root / "TMessagesProj/src/main/res/values/strings.xml"
content = strings.read_text(encoding="utf-8")
for key in ("AppName", "AppNameBeta"):
    content, count = re.subn(
        rf'(<string\\s+name="{key}">).*?(</string>)',
        rf'\\g<1>Praizgram\\g<2>', content, count=1
    )
    if count != 1:
        raise SystemExit(f"Could not update {key}")
strings.write_text(content, encoding="utf-8")
print(f"Praizgram display identity configured; launcher manifests updated: {updated}.")
