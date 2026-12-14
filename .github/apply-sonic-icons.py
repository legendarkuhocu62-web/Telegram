#!/usr/bin/env python3
from pathlib import Path
import shutil

root = Path("upstream/TMessagesProj")
java = root / "src/main/java/org/telegram"
res = root / "src/main/res"
assets = Path("assets/sonic-icons")
people = [("Sonic","sonic","webp"),("Shadow","amy","png"),("Knuckles","tails","png"),("Tails","knuckles","png"),("Amy","shadow","png")]
for label, slug, ext in people:
    source = Path(".github/assets/praizgram-launcher.webp") if label == "Sonic" else (assets / f"{slug}.png")
    if not source.is_file():
        raise SystemExit(f"Missing original Sonic artwork: {source}")

for folder in ("drawable-nodpi","mipmap-nodpi"):
    (res / folder).mkdir(parents=True, exist_ok=True)
for label, slug, ext in people:
    source = Path(".github/assets/praizgram-launcher.webp") if label == "Sonic" else (assets / f"{slug}.png")
    shutil.copy2(source, res / "drawable-nodpi" / f"sonic_{slug}_icon.{ext}")
    shutil.copy2(source, res / "mipmap-nodpi" / f"sonic_{slug}_launcher.{ext}")

(res / "drawable").mkdir(parents=True, exist_ok=True)
(res / "drawable/sonic_icon_transparent.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">'
    '<solid android:color="#00000000" /></shape>\n', encoding="utf-8")

def replace_once(path, old, new, label):
    s = path.read_text(encoding="utf-8")
    if new in s:
        return s
    if old not in s:
        raise SystemExit(f"Missing source anchor: {label}")
    s = s.replace(old, new, 1)
    path.write_text(s, encoding="utf-8")
    return s

p = java / "ui/LauncherIconController.java"
s = p.read_text(encoding="utf-8")
old = '        NOX("NoxIcon", R.mipmap.icon_2_background_sa, R.mipmap.icon_foreground_sa, R.string.AppIconNox, true);'
new = old[:-1] + ',\n' + ',\n'.join(
    f'        SONIC_{label.upper()}("Sonic{label}Icon", R.drawable.sonic_{slug}_icon, R.drawable.sonic_icon_transparent, R.string.AppIconSonic{label}, false, true)'
    for label, slug, ext in people) + ';'
if 'SONIC_AMY(' not in s:
    if old not in s: raise SystemExit("LauncherIcon enum anchor missing")
    s = s.replace(old, new, 1)
old = '        public final boolean premium;\n'
if 'public final boolean sonic;' not in s:
    if old not in s: raise SystemExit("LauncherIcon premium field missing")
    s = s.replace(old, old + '        public final boolean sonic;\n', 1)
old = '''        LauncherIcon(String key, int background, int foreground, int title) {
            this(key, background, foreground, title, false);
        }

        LauncherIcon(String key, int background, int foreground, int title, boolean premium) {
            this.key = key;
            this.background = background;
            this.foreground = foreground;
            this.title = title;
            this.premium = premium;
        }'''
new = '''        LauncherIcon(String key, int background, int foreground, int title) {
            this(key, background, foreground, title, false, false);
        }

        LauncherIcon(String key, int background, int foreground, int title, boolean premium) {
            this(key, background, foreground, title, premium, false);
        }

        LauncherIcon(String key, int background, int foreground, int title, boolean premium, boolean sonic) {
            this.key = key;
            this.background = background;
            this.foreground = foreground;
            this.title = title;
            this.premium = premium;
            this.sonic = sonic;
        }'''
p.write_text(s, encoding="utf-8")
replace_once(p, old, new, "LauncherIcon constructors")

p = java / "ui/Cells/AppIconsSelectorCell.java"
s = p.read_text(encoding="utf-8")
old = '''    private int currentAccount;

    public AppIconsSelectorCell(Context context, BaseFragment fragment, int currentAccount) {
        super(context);
        this.currentAccount = currentAccount;'''
new = '''    private int currentAccount;
    private final boolean sonicOnly;

    public AppIconsSelectorCell(Context context, BaseFragment fragment, int currentAccount) {
        this(context, fragment, currentAccount, false);
    }

    public AppIconsSelectorCell(Context context, BaseFragment fragment, int currentAccount, boolean sonicOnly) {
        super(context);
        this.currentAccount = currentAccount;
        this.sonicOnly = sonicOnly;'''
replace_once(p, old, new, "AppIconsSelectorCell constructor")
replace_once(p,
    '        availableIcons.addAll(Arrays.asList(LauncherIconController.LauncherIcon.values()));',
    '''        for (LauncherIconController.LauncherIcon icon : LauncherIconController.LauncherIcon.values()) {
            if (icon.sonic == sonicOnly) availableIcons.add(icon);
        }''',
    "AppIconsSelectorCell list")

p = root / "src/main/AndroidManifest.xml"
s = p.read_text(encoding="utf-8")
if "org.telegram.messenger.SonicAmyIcon" not in s:
    anchor = '        <activity\n            android:name="org.telegram.ui.LaunchActivity"'
    if anchor not in s: raise SystemExit("Main manifest LaunchActivity anchor missing")
    aliases = []
    for label, slug, ext in people:
        aliases.append(f'''        <activity-alias
            android:enabled="false"
            android:name="org.telegram.messenger.Sonic{label}Icon"
            android:targetActivity="org.telegram.ui.LaunchActivity"
            android:icon="@mipmap/sonic_{slug}_launcher"
            android:roundIcon="@mipmap/sonic_{slug}_launcher"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.MULTIWINDOW_LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity-alias>''')
    s = s.replace(anchor, "\n".join(aliases) + "\n\n" + anchor, 1)
    p.write_text(s, encoding="utf-8")

p = res / "values/strings.xml"
s = p.read_text(encoding="utf-8")
if "AppIconSonicAmy" not in s:
    anchor = '    <string name="AppIconNox">Nox</string>'
    if anchor not in s: raise SystemExit("App icon strings anchor missing")
    labels = "\n".join(f'    <string name="AppIconSonic{label}">{label}</string>' for label, slug, ext in people)
    p.write_text(s.replace(anchor, anchor + "\n" + labels, 1), encoding="utf-8")


# Keep notification artwork synchronized with the currently enabled character alias.
p = java / "ui/LauncherIconController.java"
s = p.read_text(encoding="utf-8")
if "getNotificationIconBitmap()" not in s:
    import_anchor = "import android.content.pm.PackageManager;"
    if import_anchor not in s:
        raise SystemExit("LauncherIconController import anchor missing")
    s = s.replace(import_anchor, import_anchor + """
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.NotificationsController;
import org.telegram.messenger.UserConfig;
""", 1)
    enum_anchor = "    public enum LauncherIcon {"
    helper = """
    private static android.graphics.Bitmap praizgramNotificationBitmap;
    private static int praizgramNotificationBitmapBackground;

    public static synchronized android.graphics.Bitmap getNotificationIconBitmap() {
        Context ctx = ApplicationLoader.applicationContext;
        if (ctx == null) return null;
        LauncherIcon selected = LauncherIcon.DEFAULT;
        for (LauncherIcon icon : LauncherIcon.values()) {
            if (isEnabled(icon)) {
                selected = icon;
                break;
            }
        }
        if (praizgramNotificationBitmap != null
                && praizgramNotificationBitmapBackground == selected.background) {
            return praizgramNotificationBitmap;
        }
        int size = AndroidUtilities.dp(64);
        android.graphics.Bitmap bitmap = android.graphics.Bitmap.createBitmap(size, size, android.graphics.Bitmap.Config.ARGB_8888);
        android.graphics.Canvas canvas = new android.graphics.Canvas(bitmap);
        android.graphics.drawable.Drawable background = ctx.getDrawable(selected.background);
        if (background != null) {
            background.setBounds(0, 0, size, size);
            background.draw(canvas);
        }
        android.graphics.drawable.Drawable foreground = ctx.getDrawable(selected.foreground);
        if (foreground != null) {
            foreground.setBounds(0, 0, size, size);
            foreground.draw(canvas);
        }
        praizgramNotificationBitmapBackground = selected.background;
        praizgramNotificationBitmap = bitmap;
        return praizgramNotificationBitmap;
    }

"""
    if enum_anchor not in s:
        raise SystemExit("LauncherIcon enum anchor missing for notification artwork helper")
    s = s.replace(enum_anchor, helper + enum_anchor, 1)
    set_icon_anchor = """        for (LauncherIcon i : LauncherIcon.values()) {
            pm.setComponentEnabledSetting(i.getComponentName(ctx), i == icon ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED :
                    PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
        }
    }"""
    set_icon_replacement = """        for (LauncherIcon i : LauncherIcon.values()) {
            pm.setComponentEnabledSetting(i.getComponentName(ctx), i == icon ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED :
                    PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
        }
        // Rebuild active notifications so their visible character artwork follows the selected launcher icon.
        for (int account = 0; account < UserConfig.MAX_ACCOUNT_COUNT; account++) {
            if (UserConfig.getInstance(account).isClientActivated()) {
                NotificationsController.getInstance(account).showNotifications();
            }
        }
    }"""
    if set_icon_anchor not in s:
        raise SystemExit("LauncherIconController.setIcon anchor missing")
    s = s.replace(set_icon_anchor, set_icon_replacement, 1)
    p.write_text(s, encoding="utf-8")

# Selecting a character also selects exactly one matching launcher alias.
p = java / "ui/LauncherIconController.java"
s = p.read_text(encoding="utf-8")
if "setPraizgramCharacterIcon(String character)" not in s:
    enum_anchor = "    public enum LauncherIcon {"
    method = """
    public static void setPraizgramCharacterIcon(String character) {
        Context ctx = ApplicationLoader.applicationContext;
        if (ctx == null) return;
        String wanted = "SONIC_" + (character == null ? "SONIC" : character.toUpperCase(java.util.Locale.ROOT));
        LauncherIcon selected = LauncherIcon.DEFAULT;
        for (LauncherIcon icon : LauncherIcon.values()) {
            if (icon.sonic && icon.name().equals(wanted)) {
                selected = icon;
                break;
            }
        }
        PackageManager pm = ctx.getPackageManager();
        for (LauncherIcon icon : LauncherIcon.values()) {
            pm.setComponentEnabledSetting(icon.getComponentName(ctx),
                    icon == selected ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED
                            : PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
                    PackageManager.DONT_KILL_APP);
        }
        for (int account = 0; account < UserConfig.MAX_ACCOUNT_COUNT; account++) {
            if (UserConfig.getInstance(account).isClientActivated()) {
                NotificationsController.getInstance(account).showNotifications();
            }
        }
    }

"""
    if s.count(enum_anchor) != 1:
        raise SystemExit("Launcher icon character sync insertion anchor mismatch")
    s = s.replace(enum_anchor, method + enum_anchor, 1)
    p.write_text(s, encoding="utf-8")

notification = java / "messenger/NotificationsController.java"
ns = notification.read_text(encoding="utf-8")
if "LauncherIconController.getNotificationIconBitmap()" not in ns:
    import_anchor = "import org.telegram.ui.LaunchActivity;"
    if import_anchor not in ns:
        raise SystemExit("NotificationsController import anchor missing")
    ns = ns.replace(import_anchor, import_anchor + "\nimport org.telegram.ui.LauncherIconController;", 1)
    summary_anchor = "            mBuilder.setContentTitle(name)"
    start = ns.find(summary_anchor)
    if start < 0:
        raise SystemExit("Notification group summary builder anchor missing")
    insert_at = ns.find("            int configImportance = 0;", start)
    if insert_at < 0:
        raise SystemExit("Notification group summary importance anchor missing")
    code = """            // Praizgram: show the selected character artwork on the app's notification summary.
            Bitmap selectedPraizgramIcon = LauncherIconController.getNotificationIconBitmap();
            if (selectedPraizgramIcon != null) {
                mBuilder.setLargeIcon(selectedPraizgramIcon);
            }

"""
    ns = ns[:insert_at] + code + ns[insert_at:]
    notification.write_text(ns, encoding="utf-8")

print("SONIC_ICON_ASSETS_AND_LAUNCHER_ALIASES_OK")

