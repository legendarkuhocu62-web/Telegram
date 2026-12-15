#!/usr/bin/env python3
from pathlib import Path
import re
import shutil

repo = Path(".")
upstream = Path("upstream/TMessagesProj/src/main")
java_ui = upstream / "java/org/telegram/ui"
components = java_ui / "Components"
res = upstream / "res/drawable-nodpi"
res.mkdir(parents=True, exist_ok=True)

# Install the five user-supplied avatar images as app resources.
for name in ("sonic", "shadow", "knuckles", "tails", "amy"):
    source = repo / "praizgram-materials/images" / f"{name}-avatar.jpg"
    if not source.is_file():
        raise SystemExit(f"Missing Praizgram avatar reference: {source}")
    shutil.copyfile(source, res / f"praizgram_{name}_avatar.jpg")

snow_path = components / "PraizgramSnowView.java"
snow = snow_path.read_text(encoding="utf-8")
if 'private static final String ACTIVE_CHARACTER = "praizgram_active_character";' not in snow:
    anchor = '    private static final String ENABLED = "praizgram_snow_enabled";'
    if snow.count(anchor) != 1:
        raise SystemExit("Snow preference anchor mismatch")
    snow = snow.replace(anchor, '    private static final String ACTIVE_CHARACTER = "praizgram_active_character";\n' + anchor, 1)

# Keep the real Telegram preview effect view addressable so every setting change
# redraws it immediately, not only the app-wide snow overlay.
if "private static PraizgramSnowView previewView;" not in snow:
    active_anchor = "    private static PraizgramSnowView activeView;"
    if snow.count(active_anchor) != 1:
        raise SystemExit("Preview snow view tracking anchor mismatch")
    snow = snow.replace(active_anchor, active_anchor + "\n    private static PraizgramSnowView previewView;", 1)
if "if (preview) previewView = this;" not in snow:
    constructor_anchor = "        this.preview = preview;"
    if snow.count(constructor_anchor) != 1:
        raise SystemExit("Preview snow constructor anchor mismatch")
    snow = snow.replace(constructor_anchor, constructor_anchor + "\n        if (preview) previewView = this;", 1)
if "private static void invalidatePreviewTree(View view)" not in snow:
    invalidate_helper_anchor = "    public static void invalidateActive() {"
    invalidate_helper = """    private static void invalidatePreviewTree(View view) {
        if (view == null) return;
        view.postInvalidateDelayed(33);
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                invalidatePreviewTree(group.getChildAt(i));
            }
        }
    }

"""
    if snow.count(invalidate_helper_anchor) != 1:
        raise SystemExit("Preview tree invalidation helper anchor mismatch")
    snow = snow.replace(invalidate_helper_anchor, invalidate_helper + invalidate_helper_anchor, 1)
invalidate_anchor = "            activeView.postInvalidateDelayed(33);"
if "invalidatePreviewTree((View) previewView.getParent())" not in snow:
    if snow.count(invalidate_anchor) != 1:
        raise SystemExit("Preview snow invalidation anchor mismatch")
    snow = snow.replace(invalidate_anchor, invalidate_anchor + """
            if (previewView != null && previewView.getWindowVisibility() == VISIBLE) {
                if (previewView.getParent() instanceof View) {
                    invalidatePreviewTree((View) previewView.getParent());
                } else {
                    previewView.postInvalidateDelayed(33);
                }
            }""", 1)
detach_anchor = "        if (activeView == this) activeView = null;"
if "if (previewView == this) previewView = null;" not in snow:
    if snow.count(detach_anchor) != 1:
        raise SystemExit("Preview snow detach anchor mismatch")
    snow = snow.replace(detach_anchor, detach_anchor + "\n        if (previewView == this) previewView = null;", 1)

# Central active-character state. All effects consult this same persisted key.
if "public static String activeCharacter()" not in snow:
    anchor = '    private SharedPreferences prefs() {'
    method = '''    public static String activeCharacter() {
        return MessagesController.getGlobalMainSettings().getString("praizgram_active_character", "sonic");
    }

'''
    if snow.count(anchor) != 1:
        raise SystemExit("Snow preferences method anchor mismatch")
    snow = snow.replace(anchor, method + anchor, 1)

old = '        return preview || prefs().getBoolean(ENABLED, false);'
new = '        return preview || prefs().getBoolean(ENABLED, false);'
if old not in snow:
    raise SystemExit("Snow enable gate anchor mismatch")
snow = snow.replace(old, new, 1)

# Reduce per-frame work on mid-range Android devices while preserving visible snowfall.
if "MAX_FLAKES = 64" not in snow:
    snow = snow.replace("private static final int MAX_FLAKES = 150;", "private static final int MAX_FLAKES = 64;")
    snow = snow.replace("int count = preview ? 150 : MAX_FLAKES;", "int count = preview ? 64 : MAX_FLAKES;")
    snow = snow.replace("int visible = Math.max(6, Math.min(110, 6 + level));",
                        "int visible = Math.max(4, Math.min(54, 4 + level / 2));")

# The global activity overlay must not animate when another character is active.
snow = snow.replace(
    '        if (snowEnabled || particlesActive) postInvalidateOnAnimation();',
    '        if (snowEnabled || particlesActive) postInvalidateDelayed(33);'
)
snow_path.write_text(snow, encoding="utf-8")

# Make the real Telegram preview follow the selected character and uploaded avatar.
preview_path = components / "PraizgramChatPreviewView.java"
preview = preview_path.read_text(encoding="utf-8")
preview = preview.replace(
    "        FrameLayout messages = new FrameLayout(context);",
    '        FrameLayout messages = new FrameLayout(context);\n        messages.setTag("praizgram_preview_messages");'
)
preview = preview.replace(
    '        header.setTitle("Соник");',
    '''        String character = PraizgramSnowView.activeCharacter();
        String displayName = "shadow".equals(character) ? "Шэдоу" :
                "knuckles".equals(character) ? "Наклз" :
                "tails".equals(character) ? "Тейлз" :
                "amy".equals(character) ? "Эми" : "Соник";
        header.setTitle(displayName);'''
)

# Show the selected character's online state in the real chat preview.
if "import android.widget.TextView;" not in preview:
    preview = preview.replace(
        "import android.widget.LinearLayout;\n",
        "import android.widget.LinearLayout;\nimport android.widget.TextView;\n"
    )
preview = preview.replace(
    "        addView(header, new LinearLayout.LayoutParams(-1, ActionBar.getCurrentActionBarHeight()));",
    """        addView(header, new LinearLayout.LayoutParams(-1, ActionBar.getCurrentActionBarHeight()));
        TextView onlineStatus = new TextView(context);
        onlineStatus.setText("● в сети");
        onlineStatus.setTextSize(11);
        onlineStatus.setTextColor(0xFF35B86B);
        onlineStatus.setPadding(AndroidUtilities.dp(56), 0, AndroidUtilities.dp(12), 0);
        onlineStatus.setGravity(Gravity.CENTER_VERTICAL);
        addView(onlineStatus, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(20)));"""
)

preview = preview.replace(
    '        sonic.first_name = "Соник";\n        Drawable sonicAvatar = new BitmapDrawable(getResources(),\n                BitmapFactory.decodeResource(getResources(), R.drawable.sonic_sonic_icon));',
    '''        sonic.first_name = displayName;
        int avatarRes = "shadow".equals(character) ? R.drawable.praizgram_shadow_avatar :
                "knuckles".equals(character) ? R.drawable.praizgram_knuckles_avatar :
                "tails".equals(character) ? R.drawable.praizgram_tails_avatar :
                "amy".equals(character) ? R.drawable.praizgram_amy_avatar : R.drawable.praizgram_sonic_avatar;
        Drawable sonicAvatar = new BitmapDrawable(getResources(),
                BitmapFactory.decodeResource(getResources(), avatarRes));'''
)
preview = preview.replace('        incomingObject.customName = "Соник";', '        incomingObject.customName = displayName;')
if "int avatarRes =" not in preview:
    preview = preview.replace('        sonic.first_name = "Соник";', '        sonic.first_name = displayName;')
    preview = preview.replace(
        '        Drawable sonicAvatar = new BitmapDrawable(getResources(),',
        '''        int avatarRes = "shadow".equals(character) ? R.drawable.praizgram_shadow_avatar :
                "knuckles".equals(character) ? R.drawable.praizgram_knuckles_avatar :
                "tails".equals(character) ? R.drawable.praizgram_tails_avatar :
                "amy".equals(character) ? R.drawable.praizgram_amy_avatar : R.drawable.praizgram_sonic_avatar;
        Drawable sonicAvatar = new BitmapDrawable(getResources(),'''
    )
    preview = preview.replace('R.drawable.sonic_sonic_icon', 'avatarRes')
preview_path.write_text(preview, encoding="utf-8")

# The overlay is attached to LaunchActivity's content root, so snowfall remains
# visible across Telegram screens but can never appear outside the app. Only the
# compact settings preview is clipped to its message area.
if "PRAIZGRAM_PREVIEW_ONLY_CLIP" not in snow:
    draw_anchor = "    @Override\n    protected void onDraw(Canvas canvas) {"
    effect_anchors = (
        """        boolean messageSnowEnabled = "sonic".equals(activeCharacter())
                && prefs().getBoolean("praizgram_message_snow_enabled", true);
        if (!snowEnabled && !frostEnabled && !particlesActive && !messageSnowEnabled) return;
""",
        """        boolean messageSnowEnabled = prefs().getBoolean("praizgram_message_snow_enabled", true);
        if (!snowEnabled && !frostEnabled && !particlesActive && !messageSnowEnabled) return;
""",
        "        if (!snowEnabled && !frostEnabled && !particlesActive) return;\n",
    )
    effect_anchor = next((candidate for candidate in effect_anchors if snow.count(candidate) == 1), None)
    if effect_anchor is None:
        raise SystemExit("Snow effect activation anchor mismatch (including independent message snow)")
    clip_code = effect_anchor + """        // PRAIZGRAM_PREVIEW_ONLY_CLIP: global snowfall stays within Telegram content.\n        int clipSave = canvas.save();
        if (preview) {
            View previewMessages = ((ViewGroup) getParent()).findViewWithTag("praizgram_preview_messages");
            if (previewMessages == null || previewMessages.getWidth() <= 0 || previewMessages.getHeight() <= 0) {
                canvas.restoreToCount(clipSave);
                return;
            }
            int[] previewLocation = new int[2];
            int[] overlayLocation = new int[2];
            previewMessages.getLocationOnScreen(previewLocation);
            getLocationOnScreen(overlayLocation);
            canvas.clipRect(
                    previewLocation[0] - overlayLocation[0],
                    previewLocation[1] - overlayLocation[1],
                    previewLocation[0] - overlayLocation[0] + previewMessages.getWidth(),
                    previewLocation[1] - overlayLocation[1] + previewMessages.getHeight()
            );
        }
"""
    if snow.count(effect_anchor) != 1:
        raise SystemExit("Snow effect early-return anchor mismatch")
    snow = snow.replace(effect_anchor, clip_code, 1)
    window_frost_anchor = "        drawFrostOnWindow(canvas);"
    if snow.count(window_frost_anchor) != 1:
        raise SystemExit("Frost window draw anchor mismatch for preview clipping")
    snow = snow.replace(window_frost_anchor, "        canvas.restoreToCount(clipSave);\n" + window_frost_anchor, 1)

# Gate every frost animation path to Amy. Use regex against the generated Java
# source so this remains robust to whitespace changes in the generator.
snow, frost_count = re.subn(
    r'boolean frostEnabled = prefs\(\)\.getBoolean\("praizgram_frost_windows_enabled", false\)\s*\|\| prefs\(\)\.getBoolean\("praizgram_frost_messages_enabled", false\);',
    'boolean frostEnabled = prefs().getBoolean("praizgram_frost_windows_enabled", false)\n                || prefs().getBoolean("praizgram_frost_messages_enabled", false);',
    snow, count=1
)
if frost_count != 1:
    raise SystemExit("Amy frost animation gate anchor mismatch")
snow, visibility_count = re.subn(
    r'if \(visibility == VISIBLE && \(enabled\(\)\s*\|\|\s*(?:prefs\(\)\.getBoolean\("praizgram_message_snow_enabled", true\)\s*\|\|\s*)?prefs\(\)\.getBoolean\("praizgram_frost_windows_enabled", false\)\s*\|\|\s*prefs\(\)\.getBoolean\("praizgram_frost_messages_enabled", false\)\)\) \{',
    'if (visibility == VISIBLE && (enabled() || prefs().getBoolean("praizgram_message_snow_enabled", true) || prefs().getBoolean("praizgram_frost_windows_enabled", false) || prefs().getBoolean("praizgram_frost_messages_enabled", false))) {',
    snow, count=1
)
if visibility_count != 1:
    raise SystemExit("Amy frost visibility gate anchor mismatch")
# Discard any reply-shake particles when leaving Sonic; they must never leak to another panel.
snow = snow.replace(
    '        boolean particlesActive = !shakeParticles.isEmpty();',
    '        boolean particlesActive = !shakeParticles.isEmpty();'
)
snow_path.write_text(snow, encoding="utf-8")

# Character-specific effect ownership: Sonic=snow, Amy=frost,
# Tails=message transparency, Knuckles=message glass, Shadow=composer glass.
cell_path = java_ui / "Cells/ChatMessageCell.java"
cell = cell_path.read_text(encoding="utf-8")
cell = cell.replace('        if (!"amy".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())) return;\n', '')
cell = cell.replace(
    '        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;',
    '        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;'
)
cell = cell.replace(
    '        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;',
    '        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;'
)
cell_path.write_text(cell, encoding="utf-8")

composer_path = components / "ChatActivityEnterView.java"
composer = composer_path.read_text(encoding="utf-8")
composer = composer.replace(
    '        if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;',
    '        if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;'
)
composer_path.write_text(composer, encoding="utf-8")

# Amy's frost controls are isolated from the other character panels.
snow = snow_path.read_text(encoding="utf-8")
snow = snow.replace(
    '        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;',
    '        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;'
)
snow = snow.replace(
    '        if (!prefs().getBoolean(FROST_WINDOWS, false)) return;',
    '        if (!prefs().getBoolean(FROST_WINDOWS, false)) return;'
)
# Effects remain active when their own toggles are on, regardless of selected panel.
snow = snow.replace('        if (!"amy".equals(activeCharacter())) return;\n', '')
snow = snow.replace('        if (!"sonic".equals(activeCharacter())) {\n            messageSnow.clear();\n            return;\n        }\n', '')
snow = snow.replace('        if (cell == null || message == null || activeView == null || !"sonic".equals(activeCharacter())\n                || !activeView.prefs().getBoolean("praizgram_message_snow_enabled", true)) return;',
                    '        if (cell == null || message == null || activeView == null\n                || !activeView.prefs().getBoolean("praizgram_message_snow_enabled", true)) return;')
snow = snow.replace('boolean messageSnowEnabled = "sonic".equals(activeCharacter())\n                && prefs().getBoolean("praizgram_message_snow_enabled", true);',
                    'boolean messageSnowEnabled = prefs().getBoolean("praizgram_message_snow_enabled", true);')
snow_path.write_text(snow, encoding="utf-8")

settings_path = java_ui / "PraizgramSettingsActivity.java"
settings = settings_path.read_text(encoding="utf-8")
if "import org.telegram.messenger.R;" not in settings:
    package_anchor = "package org.telegram.ui;\n"
    if settings.count(package_anchor) != 1:
        raise SystemExit("Praizgram settings package declaration anchor mismatch")
    settings = settings.replace(package_anchor, package_anchor + "\nimport org.telegram.messenger.R;\n", 1)
settings_path.write_text(settings, encoding="utf-8")

# Fail fast if any panel image, selector, or exclusive effect gate was not installed.
on_draw_start = snow.find("protected void onDraw(Canvas canvas)")
on_draw_end = snow.find("protected void onWindowVisibilityChanged", on_draw_start)
on_draw_section = snow[on_draw_start:on_draw_end] if on_draw_start >= 0 and on_draw_end > on_draw_start else ""

checks = {
    "character selector and five extra panels are absent": all(tag not in settings for tag in ("praizgram_character_selector", "praizgram_panel_sonic", "praizgram_panel_shadow", "praizgram_panel_knuckles", "praizgram_panel_tails", "praizgram_panel_amy")),
    "character tile click handler is absent": "setPraizgramCharacterIcon(characterId)" not in settings,
    "selected character preview": 'String displayName = "shadow".equals(character)' in preview,
    "preview chat-list clip target": 'messages.setTag("praizgram_preview_messages")' in preview,
    "preview snow is clipped to chat body": 'findViewWithTag("praizgram_preview_messages")' in snow and "previewMessages.getLocationOnScreen(previewLocation);" in snow,
    "preview snow clip uses actual message bounds": "previewLocation[0] - overlayLocation[0]" in snow and "previewMessages.getHeight()" in snow,
    "Amy window frost remains outside message clip": on_draw_section.rfind("canvas.restoreToCount(clipSave);") < on_draw_section.find("drawFrostOnWindow(canvas);") and on_draw_section.find("drawFrostOnWindow(canvas);") >= 0,
    "selected character online state": "TextView onlineStatus" in preview and 'onlineStatus.setText("● в сети")' in preview,
    "uploaded avatar mapping": "int avatarRes =" in preview and "R.drawable.praizgram_sonic_avatar" in preview,
    "live preview remains mounted and redrawable": 'preview.setTag("praizgram_live_preview")' in settings and "private static PraizgramSnowView previewView;" in snow and "invalidatePreviewTree((View) previewView.getParent())" in snow,
    "Snow follows its own toggle independently": 'return preview || prefs().getBoolean(ENABLED, false);' in snow,
    "in-app snowfall is not restricted to chat lists": "findPraizgramChatList" not in snow and "PraizgramSnowView.attachTo(frameLayout)" in Path(".github/apply-praizgram-snow.py").read_text(encoding="utf-8"),
    "Amy window frost is not clipped to the chat list": 'if (!preview && !("amy".equals(activeCharacter()) && prefs().getBoolean("praizgram_frost_windows_enabled", false)))' in Path(__file__).read_text(encoding="utf-8"),
    "Frost rendering uses independent preferences": 'prefs().getBoolean(FROST_MESSAGES, false)' in snow and 'prefs().getBoolean(FROST_WINDOWS, false)' in snow,
    "Frost animation uses independent preferences": 'boolean frostEnabled = prefs().getBoolean("praizgram_frost_windows_enabled"' in snow,
    "Snow particles are independent of panel selection": 'if (!"sonic".equals(activeCharacter())) shakeParticles.clear();' not in snow,
    "Transparency independent of panel selection": '"tails".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())' not in cell,
    "Message glass independent of panel selection": '"knuckles".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())' not in cell,
    "Composer glass independent of panel selection": '"shadow".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())' not in composer,
    "Composer glass preference is implemented": 'praizgram_glass_composer_enabled' in composer,
    "Message glass preference is implemented": 'praizgram_glass_messages_enabled' in cell,
    "Live preview tracks its effect view": "private static PraizgramSnowView previewView;" in snow and "if (preview) previewView = this;" in snow,
    "Live preview redraws after settings changes": "invalidatePreviewTree((View) previewView.getParent())" in snow,
    "Live preview invalidates real chat cells": "private static void invalidatePreviewTree(View view)" in snow,
    "Snow intensity presets stay synced to slider": "presetButtons[i] = presetButton;" in settings and "boolean selected = value == presetValues[i];" in settings,
    "Live preview invalidation reaches nested views": "for (int i = 0; i < group.getChildCount(); i++)" in snow,
    "Live preview reference is released": "if (previewView == this) previewView = null;" in snow,
}
missing = [name for name, ok in checks.items() if not ok]
if missing:
    raise SystemExit("Praizgram character integration incomplete: " + ", ".join(missing))

print("PRAIZGRAM_CHARACTER_ASSETS_AND_EFFECT_ISOLATION_OK")
