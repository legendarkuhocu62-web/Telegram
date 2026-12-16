#!/usr/bin/env python3
"""Bind the Praizgram settings preview to the same live effect preferences as Telegram chats."""
from pathlib import Path

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
snow_path = ui / "Components/PraizgramSnowView.java"
snow = snow_path.read_text(encoding="utf-8")

# The settings preview is a real Telegram chat, so keep its overlay addressable
# and invalidate its ChatMessageCells whenever any shared effect control changes.
field = "    private static PraizgramSnowView activeView;"
if field not in snow:
    raise SystemExit("Praizgram active overlay field missing")
if "private static PraizgramSnowView activePreviewView;" not in snow:
    snow = snow.replace(field, field + "\n    private static PraizgramSnowView activePreviewView;", 1)

ctor_anchor = "        if (!preview) activeView = this;"
if ctor_anchor not in snow:
    raise SystemExit("Praizgram overlay constructor anchor missing")
if "if (preview) activePreviewView = this;" not in snow:
    snow = snow.replace(ctor_anchor, ctor_anchor + "\n        if (preview) activePreviewView = this;", 1)

# A preview must obey the actual snow switch; it must not force snow on just
# because it is displayed in the settings page.
old_enabled = "        return preview || prefs().getBoolean(ENABLED, false);"
if old_enabled not in snow:
    raise SystemExit("Praizgram preview snow gate anchor missing")
snow = snow.replace(old_enabled, "        return prefs().getBoolean(ENABLED, false);", 1)

# Preview samples use a fixed demo intensity and shape, never the user's live settings.
old_intensity = """    private int intensity() {
        return Math.max(0, Math.min(100, prefs().getInt(INTENSITY, 55)));
    }"""
new_intensity = """    private int intensity() {
        return Math.max(0, Math.min(100, prefs().getInt(INTENSITY, 55)));
    }"""
if old_intensity not in snow:
    raise SystemExit("Snow intensity method anchor missing")
snow = snow.replace(old_intensity, new_intensity, 1)
snow = snow.replace(
    "            int frameMode = prefs().getInt(SNOW_MODE, 0);\n            int frameShape = prefs().getInt(SNOW_SHAPE, 0);",
    "            int frameMode = prefs().getInt(SNOW_MODE, 0);\n            int frameShape = prefs().getInt(SNOW_SHAPE, 0);",
    1
)

# Replace the invalidation method as a whole, preserving one source of truth
# for both the live app overlay and the settings preview.
start = snow.find("    public static void invalidateActive() {")
end = snow.find("    private SharedPreferences prefs()", start)
if start < 0 or end < 0:
    raise SystemExit("Praizgram invalidation method boundaries missing")
method = """    public static void invalidateActive() {
        invalidateView(activeView);
        invalidateView(activePreviewView);
    }

    private static void invalidateView(PraizgramSnowView view) {
        if (view == null || view.getWindowVisibility() != VISIBLE) return;
        view.postInvalidateDelayed(33);
        View root = view.getRootView();
        if (root != null) root.postInvalidateOnAnimation();
        for (int i = 0; i < view.cachedMessageCells.size(); i++) {
            View cell = view.cachedMessageCells.get(i);
            if (cell != null) cell.postInvalidateOnAnimation();
        }
    }

"""
snow = snow[:start] + method + snow[end:]

# Release the preview reference when its settings screen is destroyed.
detach_anchor = """        if (activeView == this) activeView = null;"""
if detach_anchor in snow and "if (activePreviewView == this) activePreviewView = null;" not in snow:
    snow = snow.replace(detach_anchor, detach_anchor + "\n        if (activePreviewView == this) activePreviewView = null;", 1)

snow_path.write_text(snow, encoding="utf-8")
print("PRAIZGRAM_LIVE_PREVIEW_EFFECT_BINDING_APPLIED")


# Five independent fixed samples: each preview chat carries a private effect identity.
preview_path = ui / "Components/PraizgramChatPreviewView.java"
preview = preview_path.read_text(encoding="utf-8")
if "private MessageObject outgoingObject;" not in preview:
    preview = preview.replace(
        "    private MessageObject incomingObject;\n",
        "    private MessageObject incomingObject;\n    private MessageObject outgoingObject;\n",
        1
    )
if "private ChatActivityEnterView previewComposer;" not in preview:
    preview = preview.replace(
        "    private MessageObject outgoingObject;\n",
        "    private MessageObject outgoingObject;\n    private ChatActivityEnterView previewComposer;\n",
        1
    )
preview = preview.replace(
    "        selectedCharacter = character;\n",
    """        selectedCharacter = character;
        int previewId;
        switch (character) {
            case "amy": previewId = 900002; break;
            case "tails": previewId = 900003; break;
            case "knuckles": previewId = 900004; break;
            case "shadow": previewId = 900005; break;
            default: previewId = 900001; break;
        }
        if (incomingObject != null) incomingObject.messageOwner.dialog_id = previewId;
        if (outgoingObject != null) outgoingObject.messageOwner.dialog_id = previewId;
        if (previewComposer != null) previewComposer.setPraizgramPreviewEffectMode(previewId - 900001);
""",
    1
)
preview = preview.replace(
    "        MessageObject outgoingObject = new MessageObject(account, outgoing, true, false);",
    "        outgoingObject = new MessageObject(account, outgoing, true, false);",
    1
)
preview = preview.replace(
    "            ChatActivityEnterView composer = new ChatActivityEnterView(activity, composerContainer, null, true);",
    "            previewComposer = new ChatActivityEnterView(activity, composerContainer, null, true);\n            ChatActivityEnterView composer = previewComposer;",
    1
)
if "private MessageObject outgoingObject;" not in preview or "previewComposer.setPraizgramPreviewEffectMode" not in preview or "outgoingObject = new MessageObject" not in preview:
    raise SystemExit("Could not bind fixed character identity to both preview messages and composer")
preview_path.write_text(preview, encoding="utf-8")

# Give ChatMessageCell an effect mode derived only from the synthetic dialog IDs
# assigned to these five local preview MessageObjects. Real conversations remain untouched.
cell_path = ui / "Cells/ChatMessageCell.java"
cell = cell_path.read_text(encoding="utf-8")
cell_helper = """    private int getPraizgramPreviewEffectMode() {
        if (currentMessageObject == null) return -1;
        long dialogId = currentMessageObject.getDialogId();
        return dialogId >= 900001 && dialogId <= 900005 ? (int) (dialogId - 900001) : -1;
    }

"""
if "private int getPraizgramPreviewEffectMode()" not in cell:
    anchor = "    private float getPraizgramMessageAlpha() {"
    if cell.count(anchor) != 1:
        raise SystemExit("ChatMessageCell preview effect anchor missing")
    cell = cell.replace(anchor, cell_helper + anchor, 1)
old_alpha = """    private float getPraizgramMessageAlpha() {
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;
        int percent = Math.max(0, Math.min(80, preferences.getInt("praizgram_message_transparency", 20)));
        return 1f - percent / 100f;
    }"""
new_alpha = """    private float getPraizgramMessageAlpha() {
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        int previewMode = getPraizgramPreviewEffectMode();
        if (previewMode >= 0 && (previewMode != 2 || !preferences.getBoolean("praizgram_message_transparency_enabled", false))) return 1f;
        if (previewMode < 0 && !preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;
        int percent = Math.max(0, Math.min(80, preferences.getInt("praizgram_message_transparency", 20)));
        return 1f - percent / 100f;
    }"""
if old_alpha not in cell:
    raise SystemExit("Message transparency method did not match expected source")
cell = cell.replace(old_alpha, new_alpha, 1)
old_glass = """        if (currentBackgroundDrawable == null) return;
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;"""
new_glass = """        if (currentBackgroundDrawable == null) return;
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        int previewMode = getPraizgramPreviewEffectMode();
        if (previewMode >= 0 ? (previewMode != 3 || !preferences.getBoolean("praizgram_glass_messages_enabled", false)) : !preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;"""
if old_glass not in cell:
    raise SystemExit("Message Liquid Glass gate did not match expected source")
cell = cell.replace(old_glass, new_glass, 1)
cell_path.write_text(cell, encoding="utf-8")

# The Shadow sample alone gets composer glass; other preview composers and live chats do not.
composer_path = ui / "Components/ChatActivityEnterView.java"
composer = composer_path.read_text(encoding="utf-8")
glass_anchor = "    private final android.graphics.Paint praizgramComposerGlassPaint"
composer_fields = """    private int praizgramPreviewEffectMode = -1;

    public void setPraizgramPreviewEffectMode(int mode) {
        praizgramPreviewEffectMode = mode;
        invalidate();
    }

"""
if "setPraizgramPreviewEffectMode(int mode)" not in composer:
    if composer.count(glass_anchor) != 1:
        raise SystemExit("Composer preview glass insertion anchor missing")
    composer = composer.replace(glass_anchor, composer_fields + glass_anchor, 1)
old_composer_gate = """        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;
        int strength = Math.max(0, Math.min(100, preferences.getInt("praizgram_glass_composer_strength", 70)));"""
new_composer_gate = """        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (praizgramPreviewEffectMode >= 0 ? (praizgramPreviewEffectMode != 4 || !preferences.getBoolean("praizgram_glass_composer_enabled", false))
                : !preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;
        int strength = Math.max(0, Math.min(100, preferences.getInt("praizgram_glass_composer_strength", 70)));"""
if old_composer_gate not in composer:
    raise SystemExit("Composer Liquid Glass gate did not match expected source")
composer = composer.replace(old_composer_gate, new_composer_gate, 1)
composer_path.write_text(composer, encoding="utf-8")

# Add a frost-only overlay to Amy, while Sonic retains the snowfall overlay.
settings_path = ui / "PraizgramSettingsActivity.java"
settings = settings_path.read_text(encoding="utf-8")
old_overlay = """            if (previewIndex == 0) {
                sampleFrame.addView(new PraizgramSnowView(context, true), new FrameLayout.LayoutParams(-1, -1));
            }"""
new_overlay = """            if (previewIndex == 0 || previewIndex == 1) {
                sampleFrame.addView(new PraizgramSnowView(context, true, previewIndex), new FrameLayout.LayoutParams(-1, -1));
            }"""
if old_overlay in settings:
    settings = settings.replace(old_overlay, new_overlay, 1)
elif "new PraizgramSnowView(context, true, effect)" not in settings:
    raise SystemExit("Sonic/Amy preview overlay anchor missing")
settings_path.write_text(settings, encoding="utf-8")

# Support more than one preview overlay without allowing one card to replace another.
snow = snow_path.read_text(encoding="utf-8")
snow = snow.replace(
    "    private static PraizgramSnowView activePreviewView;",
    "    private static final java.util.ArrayList<PraizgramSnowView> activePreviewViews = new java.util.ArrayList<>();",
    1
)
snow = snow.replace("        if (preview) activePreviewView = this;", "        if (preview) activePreviewViews.add(this);", 1)
snow = snow.replace(
    "        invalidateView(activePreviewView);",
    "        for (int i = 0; i < activePreviewViews.size(); i++) invalidateView(activePreviewViews.get(i));\n        PraizgramChatPreviewView.invalidateAllPreviews();",
    1
)
snow = snow.replace(
    "        if (activePreviewView == this) activePreviewView = null;",
    "        activePreviewViews.remove(this);",
    1
)
snow = snow.replace(
    "    private final boolean preview;\n",
    "    private final boolean preview;\n    private final int previewEffect;\n",
    1
)
old_ctor = """    public PraizgramSnowView(Context context, boolean preview) {
        super(context);
        this.preview = preview;"""
new_ctor = """    public PraizgramSnowView(Context context, boolean preview) {
        this(context, preview, 0);
    }

    public PraizgramSnowView(Context context, boolean preview, int previewEffect) {
        super(context);
        this.preview = preview;
        this.previewEffect = previewEffect;"""
if old_ctor not in snow:
    raise SystemExit("Snow overlay constructor anchor missing")
snow = snow.replace(old_ctor, new_ctor, 1)
snow = snow.replace("        boolean snowEnabled = enabled();", "        boolean snowEnabled = preview ? previewEffect == 0 && enabled() : enabled();", 1)
snow = snow.replace(
    """        boolean frostEnabled = prefs().getBoolean("praizgram_frost_windows_enabled", false)
                || prefs().getBoolean("praizgram_frost_messages_enabled", false);""",
    """        boolean frostEnabled = preview
                ? previewEffect == 1 && prefs().getBoolean("praizgram_frost_messages_enabled", false)
                : prefs().getBoolean("praizgram_frost_windows_enabled", false)
                || prefs().getBoolean("praizgram_frost_messages_enabled", false);""",
    1
)
# In the Amy sample frost is message-only; never draw the global window frost there.
window_gate = """        if (!prefs().getBoolean(FROST_WINDOWS, false)) return;"""
window_gate_preview = """        if (preview || !prefs().getBoolean(FROST_WINDOWS, false)) return;"""
if window_gate not in snow:
    raise SystemExit("Frost window gate anchor missing")
snow = snow.replace(window_gate, window_gate_preview, 1)

old_frost_gate = """        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;"""
new_frost_gate = """        if ((preview ? previewEffect != 1 : !prefs().getBoolean(FROST_MESSAGES, false))
                || !(getParent() instanceof ViewGroup)) return;"""
if old_frost_gate not in snow:
    raise SystemExit("Frost preview-only gate anchor missing")
snow = snow.replace(old_frost_gate, new_frost_gate, 1)
snow_path.write_text(snow, encoding="utf-8")
print("PRAIZGRAM_FIVE_PREVIEW_EFFECTS_ISOLATED")
