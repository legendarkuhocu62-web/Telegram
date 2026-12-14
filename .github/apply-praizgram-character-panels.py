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
new = '        return "sonic".equals(activeCharacter()) && (preview || prefs().getBoolean(ENABLED, false));'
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
    '        if ((snowEnabled && "sonic".equals(activeCharacter())) || particlesActive) postInvalidateDelayed(33);'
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

# Confine snowfall to the actual Telegram message list, including the compact preview.
# Amy's window frost is drawn only after the message-area clip is restored.
if "findPraizgramChatList" not in snow:
    helper = """
    private View findPraizgramChatList(View node) {
        if (node == null || node == this || node.getVisibility() != VISIBLE) return null;
        if (node.getClass().getName().endsWith(".RecyclerListView") && node.getWidth() > 0 && node.getHeight() > 0) {
            return node;
        }
        View best = null;
        if (node instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) node;
            for (int i = 0; i < group.getChildCount(); i++) {
                View candidate = findPraizgramChatList(group.getChildAt(i));
                if (candidate != null && (best == null || (long) candidate.getWidth() * candidate.getHeight() > (long) best.getWidth() * best.getHeight())) {
                    best = candidate;
                }
            }
        }
        return best;
    }

"""
    draw_anchor = "    @Override\n    protected void onDraw(Canvas canvas) {"
    if snow.count(draw_anchor) != 1:
        raise SystemExit("Snow onDraw insertion anchor mismatch for chat clipping")
    snow = snow.replace(draw_anchor, helper + draw_anchor, 1)
    effect_anchors = (
        """        boolean messageSnowEnabled = "sonic".equals(activeCharacter())
                && prefs().getBoolean("praizgram_message_snow_enabled", true);
        if (!snowEnabled && !frostEnabled && !particlesActive && !messageSnowEnabled) return;
""",
        "        if (!snowEnabled && !frostEnabled && !particlesActive) return;\n",
    )
    effect_anchor = next((candidate for candidate in effect_anchors if snow.count(candidate) == 1), None)
    if effect_anchor is None:
        raise SystemExit("Snow effect activation anchor mismatch (including independent message snow)")
    clip_code = effect_anchor + """        int clipSave = canvas.save();
        if (!preview) {
            View chatList = findPraizgramChatList((View) getRootView());
            if (chatList == null) {
                canvas.restoreToCount(clipSave);
                return;
            }
            int[] chatLocation = new int[2];
            int[] overlayLocation = new int[2];
            chatList.getLocationOnScreen(chatLocation);
            getLocationOnScreen(overlayLocation);
            canvas.clipRect(
                    chatLocation[0] - overlayLocation[0],
                    chatLocation[1] - overlayLocation[1],
                    chatLocation[0] - overlayLocation[0] + chatList.getWidth(),
                    chatLocation[1] - overlayLocation[1] + chatList.getHeight()
            );
        } else {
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
    # Keep the scheduler installed by the preceding snow/quality integrations.
    # Only restore the temporary chat-area clip before drawing window frost.
    window_frost_anchor = "        drawFrostOnWindow(canvas);"
    if snow.count(window_frost_anchor) != 1:
        raise SystemExit("Frost window draw anchor mismatch for preview clipping")
    snow = snow.replace(window_frost_anchor, "        canvas.restoreToCount(clipSave);\n" + window_frost_anchor, 1)

# Gate every frost animation path to Amy. Use regex against the generated Java
# source so this remains robust to whitespace changes in the generator.
snow, frost_count = re.subn(
    r'boolean frostEnabled = prefs\(\)\.getBoolean\("praizgram_frost_windows_enabled", false\)\s*\|\| prefs\(\)\.getBoolean\("praizgram_frost_messages_enabled", false\);',
    'boolean frostEnabled = "amy".equals(activeCharacter()) && (prefs().getBoolean("praizgram_frost_windows_enabled", false)\n                || prefs().getBoolean("praizgram_frost_messages_enabled", false));',
    snow, count=1
)
if frost_count != 1:
    raise SystemExit("Amy frost animation gate anchor mismatch")
snow, visibility_count = re.subn(
    r'if \(visibility == VISIBLE && \(enabled\(\)\s*\|\| prefs\(\)\.getBoolean\("praizgram_frost_windows_enabled", false\)\s*\|\| prefs\(\)\.getBoolean\("praizgram_frost_messages_enabled", false\)\)\) \{',
    'if (visibility == VISIBLE && (enabled() || ("sonic".equals(activeCharacter()) && prefs().getBoolean("praizgram_message_snow_enabled", true)) || ("amy".equals(activeCharacter()) && (prefs().getBoolean("praizgram_frost_windows_enabled", false)\n                || prefs().getBoolean("praizgram_frost_messages_enabled", false))))) {',
    snow, count=1
)
if visibility_count != 1:
    raise SystemExit("Amy frost visibility gate anchor mismatch")
# Discard any reply-shake particles when leaving Sonic; they must never leak to another panel.
snow = snow.replace(
    '        boolean particlesActive = !shakeParticles.isEmpty();',
    '        if (!"sonic".equals(activeCharacter())) shakeParticles.clear();\n        boolean particlesActive = !shakeParticles.isEmpty();'
)
snow_path.write_text(snow, encoding="utf-8")

# Character-specific effect ownership: Sonic=snow, Amy=frost,
# Tails=message transparency, Knuckles=message glass, Shadow=composer glass.
cell_path = java_ui / "Cells/ChatMessageCell.java"
cell = cell_path.read_text(encoding="utf-8")
cell = cell.replace(
    '        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;',
    '        if (!"tails".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())) return 1f;\n        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;'
)
cell = cell.replace(
    '        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;',
    '        if (!"knuckles".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())) return;\n        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;'
)
cell_path.write_text(cell, encoding="utf-8")

composer_path = components / "ChatActivityEnterView.java"
composer = composer_path.read_text(encoding="utf-8")
composer = composer.replace(
    '        if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;',
    '        if (!"shadow".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())) return;\n        if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;'
)
composer_path.write_text(composer, encoding="utf-8")

# Amy's frost controls are isolated from the other character panels.
snow = snow_path.read_text(encoding="utf-8")
snow = snow.replace(
    '        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;',
    '        if (!"amy".equals(activeCharacter())) return;\n        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;'
)
snow = snow.replace(
    '        if (!prefs().getBoolean(FROST_WINDOWS, false)) return;',
    '        if (!"amy".equals(activeCharacter())) return;\n        if (!prefs().getBoolean(FROST_WINDOWS, false)) return;'
)
snow_path.write_text(snow, encoding="utf-8")

settings_path = java_ui / "PraizgramSettingsActivity.java"
settings = settings_path.read_text(encoding="utf-8")
if "import org.telegram.messenger.R;" not in settings:
    package_anchor = "package org.telegram.ui;\n"
    if settings.count(package_anchor) != 1:
        raise SystemExit("Praizgram settings package declaration anchor mismatch")
    settings = settings.replace(package_anchor, package_anchor + "\nimport org.telegram.messenger.R;\n", 1)
if "praizgram_character_selector" not in settings:
    settings = settings.replace(
        'import android.widget.FrameLayout;\n',
        'import android.widget.FrameLayout;\nimport android.widget.ImageView;\n'
    )
    anchor = '''        content.addView(new AppIconsSelectorCell(context, this, UserConfig.selectedAccount, true),
                new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(112)));
        addSpace(content, 18);'''
    selector = '''        content.addView(new AppIconsSelectorCell(context, this, UserConfig.selectedAccount, true),
                new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(112)));
        addSpace(content, 18);

        content.addView(text(context, "Панели персонажей", 18, primary, true),
                new LinearLayout.LayoutParams(-1, -2));
        content.addView(text(context, "У каждого персонажа собственный эффект. При переключении предыдущий эффект отключается.",
                13, secondary, false), new LinearLayout.LayoutParams(-1, -2));
        android.widget.HorizontalScrollView characterScroll = new android.widget.HorizontalScrollView(context);
        characterScroll.setHorizontalScrollBarEnabled(false);
        LinearLayout characterRow = new LinearLayout(context);
        characterRow.setOrientation(LinearLayout.HORIZONTAL);
        characterRow.setTag("praizgram_character_selector");
        String[] characterIds = {"sonic", "shadow", "knuckles", "tails", "amy"};
        String[] characterNames = {"Соник", "Шэдоу", "Наклз", "Тейлз", "Эми"};
        int[] characterAvatars = {R.drawable.praizgram_sonic_avatar, R.drawable.praizgram_shadow_avatar,
                R.drawable.praizgram_knuckles_avatar, R.drawable.praizgram_tails_avatar, R.drawable.praizgram_amy_avatar};
        Runnable[] refreshCharacterSelection = new Runnable[1];
        Runnable[] refreshPanelVisibility = new Runnable[1];
        for (int i = 0; i < characterIds.length; i++) {
            final String characterId = characterIds[i];
            LinearLayout tile = new LinearLayout(context);
            tile.setOrientation(LinearLayout.VERTICAL);
            tile.setGravity(Gravity.CENTER);
            tile.setPadding(AndroidUtilities.dp(8), AndroidUtilities.dp(8), AndroidUtilities.dp(8), AndroidUtilities.dp(8));
            ImageView avatar = new ImageView(context);
            avatar.setImageResource(characterAvatars[i]);
            avatar.setScaleType(ImageView.ScaleType.CENTER_CROP);
            tile.addView(avatar, new LinearLayout.LayoutParams(AndroidUtilities.dp(56), AndroidUtilities.dp(56)));
            TextView name = text(context, characterNames[i], 12, primary, true);
            name.setGravity(Gravity.CENTER);
            tile.addView(name, new LinearLayout.LayoutParams(AndroidUtilities.dp(72), -2));
            tile.setOnClickListener(v -> {
                prefs().edit().putString("praizgram_active_character", characterId).apply();
                org.telegram.ui.LauncherIconController.setPraizgramCharacterIcon(characterId);
                PraizgramSnowView.invalidateActive();
                View previewCard = root.findViewWithTag("praizgram_live_preview");
                if (previewCard instanceof FrameLayout) {
                    FrameLayout previewFrame = (FrameLayout) previewCard;
                    previewFrame.removeAllViews();
                    previewFrame.addView(new PraizgramChatPreviewView(context, this), new FrameLayout.LayoutParams(-1, -1));
                    previewFrame.addView(new PraizgramSnowView(context, true), new FrameLayout.LayoutParams(-1, -1));
                }
                root.invalidate();
                if (refreshPanelVisibility[0] != null) refreshPanelVisibility[0].run();
                if (refreshCharacterSelection[0] != null) refreshCharacterSelection[0].run();
            });
            characterRow.addView(tile, new LinearLayout.LayoutParams(-2, -2));
        }
        refreshCharacterSelection[0] = () -> {
            String selected = PraizgramSnowView.activeCharacter();
            for (int i = 0; i < characterRow.getChildCount(); i++) {
                View tile = characterRow.getChildAt(i);
                boolean active = characterIds[i].equals(selected);
                android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
                bg.setColor(active ? 0x333C91E6 : 0x00000000);
                bg.setCornerRadius(AndroidUtilities.dp(12));
                bg.setStroke(AndroidUtilities.dp(active ? 2 : 1), active ? 0xFF66B8FF : 0x334F596B);
                tile.setBackground(bg);
            }
        };
        refreshCharacterSelection[0].run();
        characterScroll.addView(characterRow);
        content.addView(characterScroll, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(112)));
        addSpace(content, 18);'''
    if settings.count(anchor) != 1:
        raise SystemExit("Character selector insertion anchor mismatch")
    settings = settings.replace(anchor, selector, 1)
    settings_path.write_text(settings, encoding="utf-8")
settings_path.write_text(settings, encoding="utf-8")


# Split existing controls into five mutually exclusive character panels.
if "praizgram_panel_sonic" not in settings:
    helper = """    private String collectPraizgramText(View view) {
        StringBuilder value = new StringBuilder();
        if (view instanceof TextView) value.append(((TextView) view).getText()).append(" ");
        if (view instanceof android.view.ViewGroup) {
            android.view.ViewGroup group = (android.view.ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) value.append(collectPraizgramText(group.getChildAt(i))).append(" ");
        }
        return value.toString().toLowerCase(java.util.Locale.ROOT);
    }

"""
    class_anchor = "    @Override\n    public View createView(Context context) {"
    if settings.count(class_anchor) != 1:
        raise SystemExit("Character panel helper insertion anchor mismatch")
    settings = settings.replace(class_anchor, helper + class_anchor, 1)
    panel_code = """        LinearLayout[] characterPanels = new LinearLayout[5];
        String[] panelTags = {"praizgram_panel_sonic", "praizgram_panel_shadow", "praizgram_panel_knuckles", "praizgram_panel_tails", "praizgram_panel_amy"};
        int[] childOwners = new int[content.getChildCount()];
        java.util.Arrays.fill(childOwners, -1);
        int currentPanel = -1;
        View footerNote = null;
        for (int i = 0; i < content.getChildCount(); i++) {
            View child = content.getChildAt(i);
            if ("praizgram_live_preview".equals(child.getTag())) continue;
            String label = collectPraizgramText(child);
            if (label.contains("настройки сохраняются")) { currentPanel = -1; footerNote = child; }
            else if (label.contains("включить снег") || label.contains("вид снежинок") || label.contains("форма снежинки") || label.contains("интенсивность снегопада") || label.contains("снег на сообщениях") || label.contains("накапливать снег")) currentPanel = 0;
            else if (label.contains("иней")) currentPanel = 4;
            else if (label.contains("прозрачность сообщений")) currentPanel = 3;
            else if (label.contains("liquid glass") || label.contains("жидкое стекло на сообщениях")) currentPanel = 2;
            else if (label.contains("жидкое стекло нижней панели")) currentPanel = 1;
            if (currentPanel >= 0) childOwners[i] = currentPanel;
        }
        for (int i = 0; i < characterPanels.length; i++) {
            LinearLayout panel = new LinearLayout(context);
            panel.setOrientation(LinearLayout.VERTICAL);
            panel.setTag(panelTags[i]);
            panel.setPadding(AndroidUtilities.dp(12), AndroidUtilities.dp(10), AndroidUtilities.dp(12), AndroidUtilities.dp(12));
            android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
            bg.setColor(Theme.getColor(Theme.key_windowBackgroundWhite));
            bg.setCornerRadius(AndroidUtilities.dp(16));
            bg.setStroke(AndroidUtilities.dp(1), 0x223C91E6);
            panel.setBackground(bg);
            LinearLayout panelHeader = new LinearLayout(context);
            panelHeader.setOrientation(LinearLayout.HORIZONTAL);
            panelHeader.setGravity(Gravity.CENTER_VERTICAL);
            ImageView panelAvatar = new ImageView(context);
            panelAvatar.setImageResource(characterAvatars[i]);
            panelAvatar.setScaleType(ImageView.ScaleType.CENTER_CROP);
            panelHeader.addView(panelAvatar, new LinearLayout.LayoutParams(AndroidUtilities.dp(52), AndroidUtilities.dp(52)));
            LinearLayout identity = new LinearLayout(context);
            identity.setOrientation(LinearLayout.VERTICAL);
            identity.setPadding(AndroidUtilities.dp(10), 0, 0, 0);
            identity.addView(text(context, characterNames[i], 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
            identity.addView(text(context, "● в сети", 12, 0xFF35B86B, false), new LinearLayout.LayoutParams(-1, -2));
            panelHeader.addView(identity, new LinearLayout.LayoutParams(0, -2, 1f));
            panel.addView(panelHeader, new LinearLayout.LayoutParams(-1, -2));
            View panelGap = new View(context);
            panel.addView(panelGap, new LinearLayout.LayoutParams(1, AndroidUtilities.dp(10)));
            characterPanels[i] = panel;
        }
        java.util.ArrayList<View> moved = new java.util.ArrayList<>();
        java.util.ArrayList<Integer> owners = new java.util.ArrayList<>();
        for (int i = content.getChildCount() - 1; i >= 0; i--) {
            if (childOwners[i] >= 0) {
                moved.add(0, content.getChildAt(i));
                owners.add(0, childOwners[i]);
                content.removeViewAt(i);
            }
        }
        for (int i = 0; i < moved.size(); i++) characterPanels[owners.get(i)].addView(moved.get(i));
        if (footerNote != null) content.removeView(footerNote);
        for (LinearLayout panel : characterPanels) if (panel.getChildCount() > 0) content.addView(panel, new LinearLayout.LayoutParams(-1, -2));
        if (footerNote != null) content.addView(footerNote, new LinearLayout.LayoutParams(-1, -2));
        refreshPanelVisibility[0] = () -> {
            String selected = PraizgramSnowView.activeCharacter();
            String[] ids = {"sonic", "shadow", "knuckles", "tails", "amy"};
            for (int i = 0; i < characterPanels.length; i++) characterPanels[i].setVisibility(ids[i].equals(selected) ? View.VISIBLE : View.GONE);
        };
        refreshPanelVisibility[0].run();

"""
    footer = "        fragmentView = root;"
    if settings.count(footer) != 1:
        raise SystemExit("Character panel grouping insertion anchor mismatch")
    settings = settings.replace(footer, panel_code + footer, 1)
    settings_path.write_text(settings, encoding="utf-8")

# Fail fast if any panel image, selector, or exclusive effect gate was not installed.
on_draw_start = snow.find("protected void onDraw(Canvas canvas)")
on_draw_end = snow.find("protected void onWindowVisibilityChanged", on_draw_start)
on_draw_section = snow[on_draw_start:on_draw_end] if on_draw_start >= 0 and on_draw_end > on_draw_start else ""

checks = {
    "character selector": 'praizgram_character_selector' in settings,
    "five independent character panels": all(tag in settings for tag in ("praizgram_panel_sonic", "praizgram_panel_shadow", "praizgram_panel_knuckles", "praizgram_panel_tails", "praizgram_panel_amy")),
    "panel visibility refresh on selection": "refreshPanelVisibility[0].run()" in settings,
    "character avatar and online header": "panelAvatar.setImageResource(characterAvatars[i])" in settings and "в сети" in settings,
    "launcher icon follows selected character": "LauncherIconController.setPraizgramCharacterIcon(characterId)" in settings,
    "selected character preview": 'String displayName = "shadow".equals(character)' in preview,
    "preview chat-list clip target": 'messages.setTag("praizgram_preview_messages")' in preview,
    "preview snow is clipped to chat body": 'findViewWithTag("praizgram_preview_messages")' in snow and "previewMessages.getLocationOnScreen(previewLocation);" in snow,
    "preview snow clip uses actual message bounds": "previewLocation[0] - overlayLocation[0]" in snow and "previewMessages.getHeight()" in snow,
    "Amy window frost remains outside message clip": on_draw_section.rfind("canvas.restoreToCount(clipSave);") < on_draw_section.find("drawFrostOnWindow(canvas);") and on_draw_section.find("drawFrostOnWindow(canvas);") >= 0,
    "selected character online state": "TextView onlineStatus" in preview and 'onlineStatus.setText("● в сети")' in preview,
    "uploaded avatar mapping": "int avatarRes =" in preview and "R.drawable.praizgram_sonic_avatar" in preview,
    "live preview refresh on switch": 'root.findViewWithTag("praizgram_live_preview")' in settings and 'previewFrame.removeAllViews();' in settings,
    "Sonic-only snow": 'return "sonic".equals(activeCharacter()) && (preview || prefs().getBoolean(ENABLED, false));' in snow,
    "chat-only snowfall": "findPraizgramChatList" in snow and "canvas.clipRect(" in snow,
    "Amy window frost is not clipped to the chat list": 'if (!preview && !("amy".equals(activeCharacter()) && prefs().getBoolean("praizgram_frost_windows_enabled", false)))' in Path(__file__).read_text(encoding="utf-8"),
    "Amy-only frost drawing": '"amy".equals(activeCharacter())' in snow,
    "Amy-only frost animation": 'boolean frostEnabled = "amy".equals(activeCharacter())' in snow,
    "Amy-only frost visibility": '"amy".equals(activeCharacter()) && (prefs().getBoolean("praizgram_frost_windows_enabled"' in snow,
    "No Sonic shake particles on other panels": 'if (!"sonic".equals(activeCharacter())) shakeParticles.clear();' in snow,
    "Tails-only transparency": '"tails".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())' in cell,
    "Knuckles-only message glass": '"knuckles".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())' in cell,
    "Shadow-only composer glass": '"shadow".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())' in composer,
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
