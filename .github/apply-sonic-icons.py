#!/usr/bin/env python3
from pathlib import Path
import shutil

root = Path("upstream/TMessagesProj")
java = root / "src/main/java/org/telegram"
res = root / "src/main/res"
assets = Path("assets/sonic-icons")
people = [("Sonic","sonic"),("Amy","amy"),("Tails","tails"),("Knuckles","knuckles"),("Shadow","shadow")]
for label, slug in people:
    if not (assets / f"{slug}.png").is_file():
        raise SystemExit(f"Missing original Sonic artwork: {assets / f'{slug}.png'}")

for folder in ("drawable-nodpi","mipmap-nodpi"):
    (res / folder).mkdir(parents=True, exist_ok=True)
for label, slug in people:
    shutil.copy2(assets / f"{slug}.png", res / "drawable-nodpi" / f"sonic_{slug}_icon.png")
    shutil.copy2(assets / f"{slug}.png", res / "mipmap-nodpi" / f"sonic_{slug}_launcher.png")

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
    for label, slug in people) + ';'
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
    for label, slug in people:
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
    labels = "\n".join(f'    <string name="AppIconSonic{label}">{label}</string>' for label, slug in people)
    p.write_text(s.replace(anchor, anchor + "\n" + labels, 1), encoding="utf-8")

p = java / "ui/ThemeActivity.java"
s = p.read_text(encoding="utf-8")
if "sonicAppIconSelectorRow" not in s:
    s = s.replace("    private int appIconHeaderRow;\n",
        "    private int appIconHeaderRow;\n    private int sonicAppIconHeaderRow;\n    private int sonicAppIconSelectorRow;\n    private int sonicAppIconShadowRow;\n", 1)
    s = s.replace("        private final static int TYPE_APP_ICON = 20;\n",
        "        private final static int TYPE_APP_ICON = 20;\n        private final static int TYPE_SONIC_APP_ICON = 22;\n", 1)
    s = s.replace("type == TYPE_TEXT_PREFERENCE || type == 18 || type == TYPE_APP_ICON || type == TYPE_CHOOSE_COLOR;",
        "type == TYPE_TEXT_PREFERENCE || type == 18 || type == TYPE_APP_ICON || type == TYPE_SONIC_APP_ICON || type == TYPE_CHOOSE_COLOR;", 1)
    old = '''            appIconHeaderRow = rowCount++;
            appIconSelectorRow = rowCount++;
            appIconShadowRow = rowCount++;'''
    new = old + '''
            sonicAppIconHeaderRow = rowCount++;
            sonicAppIconSelectorRow = rowCount++;
            sonicAppIconShadowRow = rowCount++;'''
    if old not in s: raise SystemExit("ThemeActivity app icon rows anchor missing")
    s = s.replace(old, new, 1)
    s = s.replace("position == saveToGallerySectionRow || position == appIconShadowRow || position == lastShadowRow",
        "position == saveToGallerySectionRow || position == appIconShadowRow || position == sonicAppIconShadowRow || position == lastShadowRow", 1)
    old = '''                case TYPE_APP_ICON:
                    view = new AppIconsSelectorCell(mContext, ThemeActivity.this, currentAccount);
                    break;'''
    new = old + '''
                case TYPE_SONIC_APP_ICON:
                    view = new AppIconsSelectorCell(mContext, ThemeActivity.this, currentAccount, true);
                    break;'''
    if old not in s: raise SystemExit("ThemeActivity app icon view anchor missing")
    s = s.replace(old, new, 1)
    old = '''                    } else if (position == appIconHeaderRow) {
                        headerCell.setText(getString(R.string.AppIcon));
                    } else if (position == otherHeaderRow) {'''
    new = '''                    } else if (position == appIconHeaderRow) {
                        headerCell.setText(getString(R.string.AppIcon));
                    } else if (position == sonicAppIconHeaderRow) {
                        headerCell.setText("Sonic the Hedgehog");
                    } else if (position == otherHeaderRow) {'''
    if old not in s: raise SystemExit("ThemeActivity app icon header anchor missing")
    s = s.replace(old, new, 1)
    s = s.replace("position == selectThemeHeaderRow || position == appIconHeaderRow || position == mediaSoundHeaderRow ||",
        "position == selectThemeHeaderRow || position == appIconHeaderRow || position == sonicAppIconHeaderRow || position == mediaSoundHeaderRow ||", 1)
    old = '''            } else if (position == appIconSelectorRow) {
                return TYPE_APP_ICON;
            } else if (position == changeUserColor) {'''
    new = '''            } else if (position == appIconSelectorRow) {
                return TYPE_APP_ICON;
            } else if (position == sonicAppIconSelectorRow) {
                return TYPE_SONIC_APP_ICON;
            } else if (position == changeUserColor) {'''
    if old not in s: raise SystemExit("ThemeActivity selector type anchor missing")
    s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")

print("SONIC_ICON_CATEGORY_PATCH_OK")
