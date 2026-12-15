#!/usr/bin/env python3
"""Make Praizgram's character chat sample live and bind it to real effect settings."""
from pathlib import Path

root = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
preview_path = root / "Components/PraizgramChatPreviewView.java"
settings_path = root / "PraizgramSettingsActivity.java"

preview = preview_path.read_text(encoding="utf-8")
# The preview is built from Telegram's real ChatMessageCell and composer. Keep references
# so changing the character updates the same live cells instead of swapping a bitmap.
preview = preview.replace(
    "public final class PraizgramChatPreviewView extends LinearLayout {\n    public PraizgramChatPreviewView",
    """public final class PraizgramChatPreviewView extends LinearLayout {
    private ActionBar previewHeader;
    private ChatMessageCell incomingCell;
    private MessageObject incomingObject;
    private String selectedCharacter = "sonic";

    private int avatarResource(String character) {
        switch (character) {
            case "shadow": return R.drawable.sonic_shadow_icon;
            case "knuckles": return R.drawable.sonic_knuckles_icon;
            case "tails": return R.drawable.sonic_tails_icon;
            case "amy": return R.drawable.sonic_amy_icon;
            default: return R.drawable.sonic_sonic_icon;
        }
    }

    private String characterName(String character) {
        switch (character) {
            case "shadow": return "Шэдоу";
            case "knuckles": return "Наклз";
            case "tails": return "Тейлз";
            case "amy": return "Эми";
            default: return "Соник";
        }
    }

    public void setCharacter(String character) {
        if (character == null) return;
        selectedCharacter = character;
        String name = characterName(character);
        if (previewHeader != null) previewHeader.setTitle(name);
        if (incomingObject != null) {
            incomingObject.customName = name;
            incomingObject.customAvatarDrawable = new BitmapDrawable(getResources(),
                    BitmapFactory.decodeResource(getResources(), avatarResource(character)));
            incomingObject.forceAvatar = true;
            incomingObject.resetLayout();
        }
        if (incomingCell != null && incomingObject != null) {
            incomingCell.setMessageObject(incomingObject, null, false, false, false);
            incomingCell.invalidate();
        }
        invalidate();
    }

    public PraizgramChatPreviewView""", 1)
preview = preview.replace(
    '        ActionBar header = new ActionBar(context);\n        header.setTitle("Соник");',
    """        previewHeader = new ActionBar(context);
        ActionBar header = previewHeader;
        selectedCharacter = org.telegram.messenger.MessagesController.getGlobalMainSettings()
                .getString("praizgram_preview_character", "sonic");
        header.setTitle(characterName(selectedCharacter));""", 1)
preview = preview.replace(
    """        Drawable sonicAvatar = new BitmapDrawable(getResources(),
                BitmapFactory.decodeResource(getResources(), R.drawable.sonic_sonic_icon));""",
    """        Drawable sonicAvatar = new BitmapDrawable(getResources(),
                BitmapFactory.decodeResource(getResources(), avatarResource(selectedCharacter)));""", 1)
preview = preview.replace('        incomingObject.customName = "Соник";', '        incomingObject.customName = characterName(selectedCharacter);', 1)
preview = preview.replace(
    """        ChatMessageCell first = new ChatMessageCell(context, account, false, null, null);
        first.isChat = true;
        first.setFullyDraw(true);
        first.setMessageObject(incomingObject, null, false, false, false);""",
    """        incomingCell = new ChatMessageCell(context, account, false, null, null);
        ChatMessageCell first = incomingCell;
        first.isChat = true;
        first.setFullyDraw(true);
        first.setMessageObject(incomingObject, null, false, false, false);""", 1)
if "public void setCharacter(String character)" not in preview:
    raise SystemExit("Live character preview insertion failed")
preview_path.write_text(preview, encoding="utf-8")

settings = settings_path.read_text(encoding="utf-8")
# PraizgramSettingsActivity lives in org.telegram.ui; generated R belongs to
# org.telegram.messenger and must be imported explicitly.
if "import org.telegram.messenger.R;" not in settings:
    package_line = "package org.telegram.ui;" + chr(10)
    if package_line not in settings:
        raise SystemExit("PraizgramSettingsActivity package declaration missing")
    settings = settings.replace(package_line, package_line + chr(10) + "import org.telegram.messenger.R;" + chr(10), 1)
settings = settings.replace(
    """        FrameLayout preview = new FrameLayout(context);
        preview.setClipToOutline(true);
        preview.addView(new PraizgramChatPreviewView(context, this), new FrameLayout.LayoutParams(-1, -1));""",
    """        LinearLayout characterRow = new LinearLayout(context);
        characterRow.setOrientation(LinearLayout.HORIZONTAL);
        characterRow.setGravity(Gravity.CENTER);
        String[] characterIds = {"sonic", "shadow", "knuckles", "tails", "amy"};
        String[] characterLabels = {"Соник", "Шэдоу", "Наклз", "Тейлз", "Эми"};
        int[] characterAvatars = {R.drawable.sonic_sonic_icon, R.drawable.sonic_shadow_icon,
                R.drawable.sonic_knuckles_icon, R.drawable.sonic_tails_icon, R.drawable.sonic_amy_icon};
        PraizgramChatPreviewView livePreview = new PraizgramChatPreviewView(context, this);
        for (int i = 0; i < characterIds.length; i++) {
            final String characterId = characterIds[i];
            TextView characterButton = text(context, characterLabels[i], 12, primary, true);
            characterButton.setGravity(Gravity.CENTER);
            characterButton.setCompoundDrawablesWithIntrinsicBounds(0, characterAvatars[i], 0, 0);
            characterButton.setCompoundDrawablePadding(AndroidUtilities.dp(3));
            characterButton.setPadding(AndroidUtilities.dp(5), AndroidUtilities.dp(8),
                    AndroidUtilities.dp(5), AndroidUtilities.dp(8));
            characterButton.setOnClickListener(v -> {
                prefs().edit().putString("praizgram_preview_character", characterId).apply();
                livePreview.setCharacter(characterId);
            });
            LinearLayout.LayoutParams characterParams = new LinearLayout.LayoutParams(0, -2, 1f);
            characterParams.setMargins(AndroidUtilities.dp(1), 0, AndroidUtilities.dp(1), 0);
            characterRow.addView(characterButton, characterParams);
        }
        content.addView(characterRow, new LinearLayout.LayoutParams(-1, -2));

        FrameLayout preview = new FrameLayout(context);
        preview.setClipToOutline(true);
        preview.addView(livePreview, new FrameLayout.LayoutParams(-1, -1));""", 1)
if "PraizgramChatPreviewView livePreview" not in settings:
    raise SystemExit("Live character selector insertion failed")
settings_path.write_text(settings, encoding="utf-8")

# Correct the source mapping: the previous script accidentally crossed four character assets.
icons = Path(".github/apply-sonic-icons.py")
if icons.exists():
    icon_source = icons.read_text(encoding="utf-8")
    icon_source = icon_source.replace(
        '("Shadow","amy","png"),("Knuckles","tails","png"),("Tails","knuckles","png"),("Amy","shadow","png")',
        '("Shadow","shadow","png"),("Knuckles","knuckles","png"),("Tails","tails","png"),("Amy","amy","png")'
    )
    icons.write_text(icon_source, encoding="utf-8")
print("PRAIZGRAM_LIVE_CHARACTER_PREVIEW_PATCH_OK")
