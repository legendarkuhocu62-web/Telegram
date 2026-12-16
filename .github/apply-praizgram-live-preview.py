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
    "        setOrientation(VERTICAL);",
    """        setOrientation(VERTICAL);""", 1)
preview = preview.replace(
    'headerName.setText("Соник");',
    'headerName.setText(characterName(selectedCharacter));', 1)
preview = preview.replace(
    'BitmapFactory.decodeResource(getResources(), R.drawable.sonic_sonic_icon)',
    'BitmapFactory.decodeResource(getResources(), avatarResource(selectedCharacter))')
preview = preview.replace(
    "public final class PraizgramChatPreviewView extends LinearLayout {\n    private ImageView headerAvatar;\n    private TextView headerName;\n\n    public PraizgramChatPreviewView",
    """public final class PraizgramChatPreviewView extends LinearLayout {
    private ActionBar previewHeader;
    private ImageView headerAvatar;
    private TextView headerName;
    private TextView headerStatus;
    private ChatMessageCell incomingCell;
    private ChatMessageCell outgoingCell;
    private MessageObject incomingObject;
    private MessageObject outgoingObject;
    private String selectedCharacter = "sonic";

    private int avatarResource(String character) {
        switch (character) {
            case "shadow": return R.drawable.praizgram_avatar_shadow;
            case "knuckles": return R.drawable.praizgram_avatar_knuckles;
            case "tails": return R.drawable.praizgram_avatar_tails;
            case "amy": return R.drawable.praizgram_avatar_amy;
            default: return R.drawable.praizgram_avatar_sonic;
        }
    }

    private static final java.util.ArrayList<PraizgramChatPreviewView> activePreviews = new java.util.ArrayList<>();
    private String characterName(String character) {
        switch (character) {
            case "shadow": return "Эми";
            case "knuckles": return "Тейлз";
            case "tails": return "Наклз";
            case "amy": return "Шедоу";
            default: return "Соник";
        }
    }

    private String incomingText(String character) {
        switch (character) {
            case "amy": return "Привет! Сегодня всё получится 💗";
            case "tails": return "Я подготовил кое-что интересное! ✨";
            case "knuckles": return "Ну что, проверим нашу силу? 💪";
            case "shadow": return "Не заставляй себя ждать. 🌑";
            default: return "Погнали навстречу приключениям! 🦔";
        }
    }

    private String outgoingText(String character) {
        switch (character) {
            case "amy": return "Конечно! Вперёд! 🌸";
            case "tails": return "Отлично, я уже готов! 🔧";
            case "knuckles": return "Я в деле! 🔥";
            case "shadow": return "Я справлюсь. 🖤";
            default: return "Всегда готов! 💨";
        }
    }

    public static void invalidateAllPreviews() {
        for (int i = 0; i < activePreviews.size(); i++) {
            PraizgramChatPreviewView preview = activePreviews.get(i);
            if (preview != null) preview.invalidatePreview();
        }
    }

    private void invalidatePreview() {
        if (incomingObject != null) incomingObject.resetLayout();
        if (outgoingObject != null) outgoingObject.resetLayout();
        if (incomingCell != null) { incomingCell.requestLayout(); incomingCell.invalidate(); }
        if (outgoingCell != null) { outgoingCell.requestLayout(); outgoingCell.invalidate(); }
        if (previewComposer != null) previewComposer.invalidate();
        invalidate();
    }

    @Override
    protected void onDetachedFromWindow() {
        activePreviews.remove(this);
        super.onDetachedFromWindow();
    }

    public void setCharacter(String character) {
        if (character == null) return;
        selectedCharacter = character;
        String name = characterName(character);
        if (headerName != null) headerName.setText(name);
        if (headerStatus != null) headerStatus.setText("в сети");
        if (incomingObject != null) { incomingObject.messageOwner.message = incomingText(character); incomingObject.resetLayout(); }
        if (outgoingObject != null) { outgoingObject.messageOwner.message = outgoingText(character); outgoingObject.resetLayout(); }
        if (headerAvatar != null) {
            headerAvatar.setImageDrawable(new BitmapDrawable(getResources(),
                    BitmapFactory.decodeResource(getResources(), avatarResource(character))));
        }
        if (incomingObject != null) {
            incomingObject.customName = name;
            incomingObject.customAvatarDrawable = new BitmapDrawable(getResources(),
                    BitmapFactory.decodeResource(getResources(), avatarResource(character)));
            incomingObject.forceAvatar = true;
            incomingObject.resetLayout();
        }
        if (incomingCell != null && incomingObject != null) { incomingCell.setMessageObject(incomingObject, null, false, false, false); incomingCell.requestLayout(); }
        if (outgoingCell != null && outgoingObject != null) { outgoingCell.setMessageObject(outgoingObject, null, false, false, false); outgoingCell.requestLayout(); }
        invalidate();
    }

    public PraizgramChatPreviewView""", 1)
preview = preview.replace(
    '        ActionBar header = new ActionBar(context);\n        header.setTitle("Соник");',
    """        previewHeader = new ActionBar(context);
        ActionBar header = previewHeader;
        header.setTitle("");""", 1)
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
if "public PraizgramChatPreviewView(Context context, BaseFragment fragment, String character)" not in preview:
    old_ctor = "    public PraizgramChatPreviewView(Context context, BaseFragment fragment) {\\n        super(context);"
    new_ctor = """    public PraizgramChatPreviewView(Context context, BaseFragment fragment) {
        this(context, fragment, "sonic");
    }

    public PraizgramChatPreviewView(Context context, BaseFragment fragment, String character) {
        super(context);
        selectedCharacter = character == null ? "sonic" : character;
        activePreviews.add(this);"""
    if old_ctor not in preview:
        raise SystemExit("Character-aware preview constructor anchor missing")
    preview = preview.replace(old_ctor, new_ctor, 1)
preview = preview.replace('        headerName.setText("Соник");', '        headerName.setText(characterName(selectedCharacter));', 1)
preview = preview.replace(
    "        header.addView(headerName, headerNameParams);",
    """        header.addView(headerName, headerNameParams);
        headerStatus = new TextView(context);
        headerStatus.setText("в сети");
        headerStatus.setTextSize(12);
        headerStatus.setTextColor(Theme.getColor(Theme.key_actionBarDefaultSubtitle));
        FrameLayout.LayoutParams statusParams = new FrameLayout.LayoutParams(-2, -2, Gravity.LEFT | Gravity.CENTER_VERTICAL);
        statusParams.leftMargin = AndroidUtilities.dp(100);
        statusParams.topMargin = AndroidUtilities.dp(21);
        header.addView(headerStatus, statusParams);
        android.view.View onlineDot = new android.view.View(context);
        android.graphics.drawable.GradientDrawable onlineDotShape = new android.graphics.drawable.GradientDrawable();
        onlineDotShape.setShape(android.graphics.drawable.GradientDrawable.OVAL);
        onlineDotShape.setColor(0xFF4CAF50);
        onlineDot.setBackground(onlineDotShape);
        FrameLayout.LayoutParams onlineDotParams = new FrameLayout.LayoutParams(AndroidUtilities.dp(6), AndroidUtilities.dp(6), Gravity.LEFT | Gravity.CENTER_VERTICAL);
        onlineDotParams.leftMargin = AndroidUtilities.dp(92);
        onlineDotParams.topMargin = AndroidUtilities.dp(21);
        header.addView(onlineDot, onlineDotParams);""",
    1)
preview = preview.replace('        incoming.message = "Привет! Готов к приключению?";', '        incoming.message = incomingText(selectedCharacter);', 1);
preview = preview.replace('        outgoing.message = "Погнали! ❄";', '        outgoing.message = outgoingText(selectedCharacter);', 1);
preview = preview.replace('        MessageObject incomingObject = new MessageObject(account, incoming, true, false);', '        incomingObject = new MessageObject(account, incoming, true, false);', 1);
preview = preview.replace('        MessageObject outgoingObject = new MessageObject(account, outgoing, true, false);', '        outgoingObject = new MessageObject(account, outgoing, true, false);', 1);
preview = preview.replace(
    "        ChatMessageCell second = new ChatMessageCell(context, account, false, null, fragment.getResourceProvider());",
    "        outgoingCell = new ChatMessageCell(context, account, false, null, fragment.getResourceProvider());\n        ChatMessageCell second = outgoingCell;", 1);
preview_path.write_text(preview, encoding="utf-8")

settings = settings_path.read_text(encoding="utf-8")
# PraizgramSettingsActivity lives in org.telegram.ui; generated R belongs to
# org.telegram.messenger and must be imported explicitly.
if "import org.telegram.messenger.R;" not in settings:
    package_line = "package org.telegram.ui;" + chr(10)
    if package_line not in settings:
        raise SystemExit("PraizgramSettingsActivity package declaration missing")
    settings = settings.replace(package_line, package_line + chr(10) + "import org.telegram.messenger.R;" + chr(10), 1)
# Replace the former single sample with five fixed, vertically stacked Telegram chats.
old_preview = """        FrameLayout preview = new FrameLayout(context);
        preview.setClipToOutline(true);
        preview.addView(new PraizgramChatPreviewView(context, this), new FrameLayout.LayoutParams(-1, -1));
        preview.addView(new PraizgramSnowView(context, true), new FrameLayout.LayoutParams(-1, -1));
        content.addView(preview, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(250)));"""
new_preview = """        String[] previewCharacters = {"sonic", "amy", "tails", "knuckles", "shadow"};
        String[] previewNames = {"Соник", "Шедоу", "Наклз", "Тейлз", "Эми"};
        String[] previewEffects = {"Снег", "Кристаллический иней", "Прозрачность сообщений",
                "Liquid Glass · сообщения", "Liquid Glass · нижняя панель"};
        for (int previewIndex = 0; previewIndex < previewCharacters.length; previewIndex++) {
            LinearLayout sample = new LinearLayout(context);
            sample.setOrientation(LinearLayout.VERTICAL);
            TextView sampleTitle = new TextView(context);
            sampleTitle.setText(previewNames[previewIndex] + " · " + previewEffects[previewIndex]);
            sampleTitle.setTextColor(primary);
            sampleTitle.setTextSize(16);
            sampleTitle.setTypeface(android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL));
            sampleTitle.setPadding(AndroidUtilities.dp(2), AndroidUtilities.dp(12), AndroidUtilities.dp(2), AndroidUtilities.dp(8));
            sample.addView(sampleTitle, new LinearLayout.LayoutParams(-1, -2));
            FrameLayout sampleFrame = new FrameLayout(context);
            sampleFrame.setClipToOutline(true);
            PraizgramChatPreviewView sampleChat = new PraizgramChatPreviewView(context, this);
            sampleChat.setCharacter(previewCharacters[previewIndex]);
            sampleFrame.addView(sampleChat, new FrameLayout.LayoutParams(-1, -1));
            if (previewIndex == 0) {
                sampleFrame.addView(new PraizgramSnowView(context, true), new FrameLayout.LayoutParams(-1, -1));
            }
            sample.addView(sampleFrame, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(250)));
            content.addView(sample, new LinearLayout.LayoutParams(-1, -2));
            addSpace(content, 10);
        }"""
if old_preview not in settings:
    raise SystemExit("Single Praizgram preview block mismatch")
settings = settings.replace(old_preview, new_preview, 1)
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
