#!/usr/bin/env python3
from pathlib import Path

root = Path("upstream/TMessagesProj/src/main/java/org/telegram")
res = Path("upstream/TMessagesProj/src/main/res")
drawable = res / "drawable"
drawable.mkdir(parents=True, exist_ok=True)

icons = {
    "sonic": "M12 1 L16 6 L22 4 L18 10 L22 13 L16 15 L14 23 L10 18 L5 22 L7 15 L1 13 L7 9 L6 4 L11 7 Z",
    "shadow": "M12 1 L15 5 L22 3 L18 9 L23 12 L17 15 L14 23 L11 17 L5 21 L7 14 L1 12 L7 8 L6 3 L11 6 Z",
    "knuckles": "M12 2 L16 5 L22 4 L20 10 L23 14 L17 16 L15 22 L11 18 L6 22 L7 15 L1 13 L6 9 L5 4 L10 7 Z",
    "tails": "M12 7 L17 1 L18 8 L23 6 L19 13 L16 17 L14 23 L10 23 L8 17 L5 13 L1 6 L7 8 L8 1 Z",
    "amy": "M12 5 L15 2 L19 3 L18 7 L22 9 L18 12 L17 18 L12 22 L7 18 L6 12 L2 9 L6 7 L5 3 L9 2 Z",
}
for slug, path_data in icons.items():
    (drawable / f"praizgram_notification_{slug}.xml").write_text(
        f'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp" android:height="24dp"
    android:viewportWidth="24" android:viewportHeight="24">
    <path android:fillColor="#FFFFFFFF" android:pathData="{path_data}" />
</vector>
''', encoding="utf-8")

launcher = root / "ui/LauncherIconController.java"
s = launcher.read_text(encoding="utf-8")
if "getNotificationSmallIconRes()" not in s:
    anchor = "    public static synchronized android.graphics.Bitmap getNotificationIconBitmap() {"
    if anchor not in s:
        anchor = "    public static android.graphics.Bitmap getNotificationIconBitmap() {"
    helper = """    public static int getNotificationSmallIconRes() {
        for (LauncherIcon icon : LauncherIcon.values()) {
            if (!isEnabled(icon)) continue;
            switch (icon) {
                case SONIC_SONIC: return org.telegram.messenger.R.drawable.praizgram_notification_sonic;
                case SONIC_SHADOW: return org.telegram.messenger.R.drawable.praizgram_notification_shadow;
                case SONIC_KNUCKLES: return org.telegram.messenger.R.drawable.praizgram_notification_knuckles;
                case SONIC_TAILS: return org.telegram.messenger.R.drawable.praizgram_notification_tails;
                case SONIC_AMY: return org.telegram.messenger.R.drawable.praizgram_notification_amy;
                default: return org.telegram.messenger.R.drawable.notification;
            }
        }
        return org.telegram.messenger.R.drawable.notification;
    }

"""
    if anchor not in s:
        raise SystemExit("LauncherIconController notification helper anchor missing")
    launcher.write_text(s.replace(anchor, helper + anchor, 1), encoding="utf-8")

notifications = root / "messenger/NotificationsController.java"
s = notifications.read_text(encoding="utf-8")
stock_icon_count = s.count(".setSmallIcon(R.drawable.notification)")
if stock_icon_count < 3:
    raise SystemExit(f"Expected all Telegram notification builders to use the stock icon; found only {stock_icon_count}")
if "import org.telegram.ui.LauncherIconController;" not in s:
    anchor = "import org.telegram.ui.LaunchActivity;"
    if anchor not in s:
        raise SystemExit("NotificationsController import anchor missing")
    s = s.replace(anchor, anchor + "\nimport org.telegram.ui.LauncherIconController;", 1)
s = s.replace(
    ".setSmallIcon(R.drawable.notification)",
    ".setSmallIcon(LauncherIconController.getNotificationSmallIconRes()).setLargeIcon(LauncherIconController.getNotificationIconBitmap())"
)
# Fail the build if Telegram's stock notification icon was not replaced in every matching builder.
remaining_stock = s.count(".setSmallIcon(R.drawable.notification)")
if remaining_stock:
    raise SystemExit(f"Stock Telegram notification icon remains in {remaining_stock} builder(s)")
if "LauncherIconController.getNotificationSmallIconRes()" not in s:
    raise SystemExit("No Praizgram character-specific small notification icon was installed")
if "LauncherIconController.getNotificationIconBitmap()" not in s:
    raise SystemExit("No selected-character large notification artwork was installed")
if s.count(".setSmallIcon(LauncherIconController.getNotificationSmallIconRes())") != stock_icon_count:
    raise SystemExit("Not every Telegram notification builder received the selected Praizgram character icon")

# Override the per-chat avatar after Telegram assigns it, so the selected character
# remains visible in the expanded notification as well.
avatar_anchor = """            if (avatarBitmap != null) {
                builder.setLargeIcon(avatarBitmap);
            }"""
if "builder.setLargeIcon(LauncherIconController.getNotificationIconBitmap());" not in s:
    if s.count(avatar_anchor) != 1:
        raise SystemExit("Per-chat notification large-icon override anchor mismatch")
    s = s.replace(avatar_anchor, avatar_anchor + """
            builder.setLargeIcon(LauncherIconController.getNotificationIconBitmap());""", 1)
notifications.write_text(s, encoding="utf-8")

# Telegram's file-migration foreground service also creates system notifications.
migration = root / "messenger/FilesMigrationService.java"
migration_source = migration.read_text(encoding="utf-8")
if "import org.telegram.ui.LauncherIconController;" not in migration_source:
    migration_source = migration_source.replace(
        "import org.telegram.ui.ActionBar.BaseFragment;",
        "import org.telegram.ui.ActionBar.BaseFragment;\nimport org.telegram.ui.LauncherIconController;", 1
    )
stock_migration_icons = migration_source.count(".setSmallIcon(R.drawable.notification)")
if stock_migration_icons != 2:
    raise SystemExit(f"Expected two file-migration notification builders, found {stock_migration_icons}")
migration_source = migration_source.replace(
    ".setSmallIcon(R.drawable.notification)",
    ".setSmallIcon(LauncherIconController.getNotificationSmallIconRes()).setLargeIcon(LauncherIconController.getNotificationIconBitmap())"
)
if ".setSmallIcon(R.drawable.notification)" in migration_source:
    raise SystemExit("Stock Telegram icon remains in file-migration notifications")
migration.write_text(migration_source, encoding="utf-8")
print("PRAIZGRAM_CHARACTER_NOTIFICATION_ICONS_OK")
