#!/usr/bin/env python3
"""Keep character artwork scoped to Praizgram's grouped notification summary only.

The launcher integration installs the selected character artwork on the app's
notification-group summary. Individual chat notifications retain their own
chat avatars and Telegram's normal small icon. System/service notifications,
including file migration, are intentionally untouched.
"""
from pathlib import Path

root = Path("upstream/TMessagesProj/src/main/java/org/telegram")
notifications = root / "messenger/NotificationsController.java"
source = notifications.read_text(encoding="utf-8")

summary_anchor = "mBuilder.setLargeIcon(selectedPraizgramIcon);"
if summary_anchor not in source:
    raise SystemExit("Praizgram character artwork is missing from the grouped notification summary")

if "LauncherIconController.getNotificationSmallIconRes()" in source:
    raise SystemExit("Character small-icon replacement must not affect individual/system notifications")
if "builder.setLargeIcon(LauncherIconController.getNotificationIconBitmap());" in source:
    raise SystemExit("Individual chat avatars must remain unchanged")
migration = root / "messenger/FilesMigrationService.java"
if migration.exists():
    migration_source = migration.read_text(encoding="utf-8")
    if "LauncherIconController" in migration_source:
        raise SystemExit("File-migration service notifications must remain unchanged")

print("PRAIZGRAM_GROUP_SUMMARY_ART_ONLY_OK")
