#!/usr/bin/env python3
"""Correct Praizgram's custom-only icon panel, sample order, identities and preview isolation."""
from pathlib import Path

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
settings_path = ui / "PraizgramSettingsActivity.java"
preview_path = ui / "Components/PraizgramChatPreviewView.java"
snow_path = ui / "Components/PraizgramSnowView.java"

settings = settings_path.read_text(encoding="utf-8")

# Praizgram owns only the Sonic character picker. Stock Telegram icon choices
# remain available in Telegram's separate, original icon settings screen.
standard_block = '''        content.addView(text(context, "Основные", 15, secondary, true),
                new LinearLayout.LayoutParams(-1, -2));
        AppIconsSelectorCell standardIcons = new AppIconsSelectorCell(context, this, UserConfig.selectedAccount, false);
        content.addView(standardIcons, new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 8);
'''
if standard_block in settings:
    settings = settings.replace(standard_block, "", 1)
elif 'new AppIconsSelectorCell(context, this, UserConfig.selectedAccount, false)' in settings:
    raise SystemExit("Unexpected standard Telegram icon selector block; refusing unsafe partial removal")

# Keep the Sonic chat sample above the snow enable switch, as requested.
sonic_sample = '        addPraizgramPreview(context, content, "sonic", "Соник · Снег", 0);'
if settings.count(sonic_sample) != 1:
    raise SystemExit("Expected exactly one Sonic preview sample")
settings = settings.replace(sonic_sample + "\n", "", 1)
enable_anchor = "        LinearLayout enableRow = new LinearLayout(context);"
if settings.count(enable_anchor) != 1:
    raise SystemExit("Snow enable row anchor missing or ambiguous")
settings = settings.replace(enable_anchor, sonic_sample + "\n\n" + enable_anchor, 1)

# Make the sample headings match the character whose artwork and dialogue are shown.
replacements = {
    '"Шедоу · Иней на сообщениях"': '"Эми · Иней на сообщениях"',
    '"Наклз · Прозрачность сообщений"': '"Тейлз · Прозрачность сообщений"',
    '"Тейлз · Liquid Glass на сообщениях"': '"Наклз · Liquid Glass на сообщениях"',
    '"Эми · Liquid Glass нижней панели"': '"Шедоу · Liquid Glass нижней панели"',
}
for old, new in replacements.items():
    if old in settings:
        settings = settings.replace(old, new, 1)
    elif new not in settings:
        raise SystemExit("Preview heading is neither old nor corrected form: " + old)

# Hide only the global snowfall layer while the custom Praizgram panel is open.
# Ordinary Telegram screens (including Telegram settings) keep their global snow;
# the dedicated Sonic preview keeps its own preview=true snowfall layer.
create_anchor = "    public View createView(Context context) {"
if settings.count(create_anchor) != 1:
    raise SystemExit("Settings createView anchor missing or ambiguous")
settings = settings.replace(create_anchor, create_anchor + "\n        PraizgramSnowView.setPraizgramPanelVisible(true);", 1)
destroy_anchor = "    @Override\n    public void onFragmentDestroy() {"
if destroy_anchor not in settings:
    # Insert before the existing createView annotation, not between its
    # @Override and declaration (which would annotate onFragmentDestroy twice).
    annotated_create_anchor = "    @Override\n" + create_anchor
    if settings.count(annotated_create_anchor) != 1:
        raise SystemExit("Annotated createView lifecycle insertion anchor missing or ambiguous")
    settings = settings.replace(
        annotated_create_anchor,
        "    @Override\n"
        "    public void onFragmentDestroy() {\n"
        "        PraizgramSnowView.setPraizgramPanelVisible(false);\n"
        "        super.onFragmentDestroy();\n"
        "    }\n\n" + annotated_create_anchor,
        1
    )
else:
    raise SystemExit("Unexpected pre-existing onFragmentDestroy; inspect before modifying")
settings_path.write_text(settings, encoding="utf-8")

# Correct the earlier crossed labels: each avatar, name and dialogue now refer
# to the same character identity.
preview = preview_path.read_text(encoding="utf-8")
wrong = {
    'case "shadow": return "Эми";': 'case "shadow": return "Шедоу";',
    'case "knuckles": return "Тейлз";': 'case "knuckles": return "Наклз";',
    'case "tails": return "Наклз";': 'case "tails": return "Тейлз";',
    'case "amy": return "Шедоу";': 'case "amy": return "Эми";',
}
for old, new in wrong.items():
    if old not in preview:
        raise SystemExit("Character name mapping anchor missing: " + old)
    preview = preview.replace(old, new, 1)
preview_path.write_text(preview, encoding="utf-8")

# The full-screen app overlay was also drawing across the settings page.
# Suppress only that global layer; preview=true overlays remain clipped to each sample.
snow = snow_path.read_text(encoding="utf-8")
field_anchor = "    private static PraizgramSnowView activeView;"
if field_anchor not in snow:
    raise SystemExit("Global snow overlay field anchor missing")
if "private static volatile boolean praizgramPanelVisible;" not in snow:
    snow = snow.replace(field_anchor, field_anchor + "\n    private static volatile boolean praizgramPanelVisible;", 1)
method_anchor = "    public static void attachTo(FrameLayout root) {"
method = """    public static void setPraizgramPanelVisible(boolean visible) {
        praizgramPanelVisible = visible;
        if (activeView != null) activeView.invalidate();
    }

"""
if "public static void setPraizgramPanelVisible(boolean visible)" not in snow:
    if snow.count(method_anchor) != 1:
        raise SystemExit("Snow attachTo anchor missing or ambiguous")
    snow = snow.replace(method_anchor, method + method_anchor, 1)
draw_anchor = "    protected void onDraw(Canvas canvas) {\n        super.onDraw(canvas);"
if draw_anchor not in snow:
    raise SystemExit("Snow onDraw anchor missing")
snow = snow.replace(
    draw_anchor,
    "    protected void onDraw(Canvas canvas) {\n"
    "        if (!preview && praizgramPanelVisible) return;\n"
    "        super.onDraw(canvas);",
    1
)
snow_path.write_text(snow, encoding="utf-8")

print("PRAIZGRAM_CUSTOM_PANEL_CORRECTIONS_OK")
