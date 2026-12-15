#!/usr/bin/env python3
"""Install five independent native Telegram chat samples beneath their own effect controls."""
from pathlib import Path

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
components = ui / "Components"
settings_path = ui / "PraizgramSettingsActivity.java"
preview_path = components / "PraizgramChatPreviewView.java"

preview = preview_path.read_text(encoding="utf-8")
old_ctor = """    public PraizgramChatPreviewView(Context context, BaseFragment fragment) {
        super(context);"""
new_ctor = """    public PraizgramChatPreviewView(Context context, BaseFragment fragment) {
        this(context, fragment, PraizgramSnowView.activeCharacter());
    }

    public PraizgramChatPreviewView(Context context, BaseFragment fragment, String previewCharacter) {
        super(context);"""
if old_ctor in preview:
    preview = preview.replace(old_ctor, new_ctor, 1)
elif new_ctor not in preview:
    raise SystemExit("Native preview constructor anchor mismatch")

old_character = "        String character = PraizgramSnowView.activeCharacter();"
if old_character in preview:
    preview = preview.replace(old_character, "        String character = previewCharacter;", 1)
elif "String character = previewCharacter;" not in preview:
    raise SystemExit("Fixed preview character anchor mismatch")
# Make the message area a real scrollable native Telegram cell list. The
# non-interactive blocker remains behind the list, so it cannot eat scroll gestures.
if "import android.widget.ScrollView;" not in preview:
    preview = preview.replace("import android.widget.LinearLayout;\n",
                              "import android.widget.LinearLayout;\nimport android.widget.ScrollView;\n", 1)
messages_anchor = '        FrameLayout messages = new FrameLayout(context);\n        messages.setTag("praizgram_preview_messages");'
messages_replacement = messages_anchor + '''
        ScrollView messageScroll = new ScrollView(context);
        messageScroll.setFillViewport(true);
        messageScroll.setVerticalScrollBarEnabled(false);
        LinearLayout messageList = new LinearLayout(context);
        messageList.setOrientation(LinearLayout.VERTICAL);
        messageList.setPadding(AndroidUtilities.dp(6), AndroidUtilities.dp(10),
                AndroidUtilities.dp(6), AndroidUtilities.dp(10));
        messageScroll.addView(messageList, new ScrollView.LayoutParams(-1, -2));'''
if "ScrollView messageScroll" not in preview:
    if preview.count(messages_anchor) != 1:
        raise SystemExit("Native preview message-list anchor mismatch")
    preview = preview.replace(messages_anchor, messages_replacement, 1)
first_old = '''        FrameLayout.LayoutParams firstParams = new FrameLayout.LayoutParams(-1, -2, Gravity.TOP);
        firstParams.leftMargin = AndroidUtilities.dp(4);
        firstParams.rightMargin = AndroidUtilities.dp(4);
        firstParams.topMargin = AndroidUtilities.dp(8);
        messages.addView(first, firstParams);'''
first_new = '''        LinearLayout.LayoutParams firstParams = new LinearLayout.LayoutParams(-1, -2);
        firstParams.setMargins(AndroidUtilities.dp(4), AndroidUtilities.dp(4),
                AndroidUtilities.dp(4), AndroidUtilities.dp(4));
        messageList.addView(first, firstParams);'''
if first_old in preview:
    preview = preview.replace(first_old, first_new, 1)
elif first_new not in preview:
    raise SystemExit("Native incoming message layout anchor mismatch")
second_old = '''        FrameLayout.LayoutParams secondParams = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
        secondParams.leftMargin = AndroidUtilities.dp(4);
        secondParams.rightMargin = AndroidUtilities.dp(4);
        secondParams.bottomMargin = AndroidUtilities.dp(8);
        messages.addView(second, secondParams);'''
second_new = '''        LinearLayout.LayoutParams secondParams = new LinearLayout.LayoutParams(-1, -2);
        secondParams.setMargins(AndroidUtilities.dp(4), AndroidUtilities.dp(4),
                AndroidUtilities.dp(4), AndroidUtilities.dp(4));
        messageList.addView(second, secondParams);'''
if second_old in preview:
    preview = preview.replace(second_old, second_new, 1)
elif second_new not in preview:
    raise SystemExit("Native outgoing message layout anchor mismatch")
blocker_old = '''        View messageBlocker = new View(context);
        messageBlocker.setClickable(true);
        messages.addView(messageBlocker, new FrameLayout.LayoutParams(-1, -1));'''
blocker_new = blocker_old + '''
        // ScrollView is added after the blocker and therefore receives touch/scroll.
        messages.addView(messageScroll, new FrameLayout.LayoutParams(-1, -1));'''
if "messages.addView(messageScroll, new FrameLayout.LayoutParams(-1, -1));" not in preview:
    if preview.count(blocker_old) != 1:
        raise SystemExit("Native preview scroll layering anchor mismatch")
    preview = preview.replace(blocker_old, blocker_new, 1)
preview_path.write_text(preview, encoding="utf-8")

# Runtime effect switches must remain independent of the launcher-character choice.
snow_path = components / "PraizgramSnowView.java"
snow = snow_path.read_text(encoding="utf-8")
old_frost_gate = 'if (!"amy".equals(activeCharacter()) || !prefs().getBoolean(FROST_WINDOWS, false)) return;'
new_frost_gate = 'if (!prefs().getBoolean(FROST_WINDOWS, false)) return;'
if old_frost_gate in snow:
    snow = snow.replace(old_frost_gate, new_frost_gate, 1)
elif old_frost_gate not in snow and new_frost_gate not in snow:
    raise SystemExit("Independent frost-window gate anchor mismatch")
snow_path.write_text(snow, encoding="utf-8")

# Make each sample demonstrate its own effect even when the real setting is off.
# Overrides are limited to the native preview's character-specific message cell.
cell_path = ui / "Cells/ChatMessageCell.java"
cell = cell_path.read_text(encoding="utf-8")
overrides = [
    ('if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;',
     'boolean previewTails = currentMessageObject != null && "Тейлз".equals(currentMessageObject.customName);\n        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false) && !previewTails) return 1f;'),
    ('if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;',
     'boolean previewKnuckles = currentMessageObject != null && "Наклз".equals(currentMessageObject.customName);\n        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false) && !previewKnuckles) return;'),
    ('if (!preferences.getBoolean("praizgram_frost_messages_enabled", false) || currentBackgroundDrawable == null) return;',
     'boolean previewAmy = currentMessageObject != null && "Эми".equals(currentMessageObject.customName);\n        if ((!preferences.getBoolean("praizgram_frost_messages_enabled", false) && !previewAmy) || currentBackgroundDrawable == null) return;')
]
for old, new in overrides:
    if new not in cell:
        if cell.count(old) != 1:
            raise SystemExit("Native message preview effect anchor mismatch: " + old)
        cell = cell.replace(old, new, 1)
cell_path.write_text(cell, encoding="utf-8")

composer_path = components / "ChatActivityEnterView.java"
composer = composer_path.read_text(encoding="utf-8")
old_composer = 'if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;'
new_composer = 'if (!preferences.getBoolean("praizgram_glass_composer_enabled", false) && !"praizgram_shadow_preview".equals(getTag())) return;'
if new_composer not in composer:
    if composer.count(old_composer) != 1:
        raise SystemExit("Native composer preview effect anchor mismatch")
    composer = composer.replace(old_composer, new_composer, 1)
composer_path.write_text(composer, encoding="utf-8")

# Tag only the preview composer; no real chat or system UI is affected.
tag_anchor = "            composer.setFocusable(false);"
if 'composer.setTag("praizgram_shadow_preview");' not in preview:
    if preview.count(tag_anchor) != 1:
        raise SystemExit("Preview composer tag anchor mismatch")
    preview = preview.replace(tag_anchor, tag_anchor + '\n            composer.setTag("praizgram_shadow_preview");', 1)
preview_path.write_text(preview, encoding="utf-8")

settings = settings_path.read_text(encoding="utf-8")
def sample_block(character, label):
    tag = "praizgram_sample_" + character
    return f'''        addSpace(content, 8);
        content.addView(text(context, "{label}", 15, primary, true),
                new LinearLayout.LayoutParams(-1, -2));
        FrameLayout {character}Sample = new FrameLayout(context);
        {character}Sample.setTag("{tag}");
        {character}Sample.setClipToOutline(true);
        {character}Sample.addView(new PraizgramChatPreviewView(context, this, "{character}"),
                new FrameLayout.LayoutParams(-1, -1));
        content.addView({character}Sample,
                new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(286)));
        addSpace(content, 12);

'''
placements = [
    ('        addSpace(content, 18);\n        content.addView(text(context, "Прозрачность сообщений"', "amy", "Образец · Эми — иней"),
    ('        addSpace(content, 18);\n        content.addView(text(context, "Liquid Glass"', "tails", "Образец · Тейлз — прозрачность сообщений"),
    ('        Switch glassComposer = new Switch(context);', "knuckles", "Образец · Наклз — Liquid Glass сообщений"),
    ('        content.addView(text(context, "Настройки сохраняются автоматически.', "shadow", "Образец · Шэдоу — Liquid Glass нижней панели"),
]
for anchor, character, label in placements:
    block = sample_block(character, label)
    if f'praizgram_sample_{character}' in settings:
        continue
    if settings.count(anchor) != 1:
        raise SystemExit(f"Preview insertion anchor mismatch for {character}: {anchor!r}")
    settings = settings.replace(anchor, block + anchor, 1)

# Name the existing Sonic sample explicitly and retain its dedicated snow overlay.
settings = settings.replace('text(context, "Предпросмотр", 18, primary, true)',
                            'text(context, "Образец · Соник — снег", 18, primary, true)', 1)
required = ["praizgram_sample_amy", "praizgram_sample_tails", "praizgram_sample_knuckles", "praizgram_sample_shadow"]
missing = [tag for tag in required if tag not in settings]
if missing:
    raise SystemExit("Missing independent preview samples: " + ", ".join(missing))
settings_path.write_text(settings, encoding="utf-8")
print("PRAIZGRAM_FIVE_NATIVE_SAMPLES_INSTALLED")
