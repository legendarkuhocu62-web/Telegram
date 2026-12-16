#!/usr/bin/env python3
from pathlib import Path

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
snow_path = ui / "Components/PraizgramSnowView.java"
settings_path = ui / "PraizgramSettingsActivity.java"
snow = snow_path.read_text(encoding="utf-8")
settings = settings_path.read_text(encoding="utf-8")

# Independent persisted controls.
constants = '''
    private static final String MESSAGE_SNOW = "praizgram_message_snow_enabled";
    private static final String FROST_WINDOWS = "praizgram_frost_windows_enabled";
    private static final String FROST_MESSAGES = "praizgram_frost_messages_enabled";
    private static final String FROST_INTENSITY = "praizgram_frost_intensity";
    private static final String WINDOW_TRANSPARENCY = "praizgram_window_transparency_enabled";
    private static final String WINDOW_ALPHA = "praizgram_window_transparency";
'''
if "private static final String MESSAGE_SNOW" not in snow:
    anchor = '    private static final String SNOW_SHAPE = "praizgram_snow_shape";'
    if snow.count(anchor) != 1: raise SystemExit("snow constants anchor mismatch")
    snow = snow.replace(anchor, anchor + constants, 1)

# Remove the artificial straight white line; replace the ridge with a soft,
# irregular drift made from a filled contour and rounded snow mounds.
old = '''                paint.setColor(0xFFFFFFFF);
                paint.setAlpha((int) (185 * amount));
                canvas.drawLine(x, top + depth * 0.3f, right, top + depth * 0.3f, paint);'''
if old in snow:
    snow = snow.replace(old, '''                paint.setColor(0xFFF7FBFF);
                paint.setAlpha((int) (150 * amount));
                paint.setStyle(Paint.Style.FILL);
                android.graphics.Path drift = new android.graphics.Path();
                drift.moveTo(x, top + depth);
                for (int i = 0; i <= 20; i++) {
                    float px = x + (right - x) * i / 20f;
                    float wave = (float) Math.sin(i * 1.31f + id * 0.17f);
                    float mound = depth * (0.22f + 0.52f * (0.5f + 0.5f * wave));
                    drift.lineTo(px, top + mound);
                }
                drift.lineTo(right, top + depth);
                drift.close();
                canvas.drawPath(drift, paint);''', 1)

# Gate message accumulation independently from global snowfall.
anchor = "    private void drawAccumulatedMessageSnow(Canvas canvas, float dt) {"
if anchor in snow and "getBoolean(MESSAGE_SNOW" not in snow:
    snow = snow.replace(anchor, anchor + '''
        if (!enabled() || !prefs().getBoolean(MESSAGE_SNOW, true)) return;''', 1)

# Frost on message bubbles: branching crystalline growth along their upper edge.
if "private void drawFrostOnMessages" not in snow:
    anchor = "    @Override\n    protected void onDraw(Canvas canvas) {"
    method = r"""
    private void drawFrostOnMessages(Canvas canvas) {
        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;
        refreshMessageCellCache((ViewGroup) getParent());
        int[] own = new int[2];
        getLocationOnScreen(own);
        int strength = Math.max(0, Math.min(100, prefs().getInt(FROST_INTENSITY, 55)));
        for (int i = 0; i < cachedMessageCells.size(); i++) {
            View cell = cachedMessageCells.get(i);
            if (cell == null || cell.getVisibility() != VISIBLE || cell.getWidth() <= 0) continue;
            int[] p = new int[2];
            cell.getLocationOnScreen(p);
            float left = p[0] - own[0] + readCellCoordinate(cell, "getBackgroundDrawableLeft", AndroidUtilities.dp(8));
            float right = p[0] - own[0] + readCellCoordinate(cell, "getBackgroundDrawableRight", cell.getWidth() - AndroidUtilities.dp(8));
            float top = p[1] - own[1] + readCellCoordinate(cell, "getBackgroundDrawableTop", AndroidUtilities.dp(4));
            float bottom = p[1] - own[1] + readCellCoordinate(cell, "getBackgroundDrawableBottom", cell.getHeight() - AndroidUtilities.dp(4));
            if (right <= left || bottom <= top) continue;
            canvas.save();
            canvas.clipRect(left, top, right, bottom);
            drawFrostBranches(canvas, left, right, top, bottom, strength);
            canvas.restore();
        }
    }

    private void drawFrostBranches(Canvas canvas, float left, float right, float top, float bottom, int strength) {
        if (right <= left || bottom <= top) return;
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        paint.setStrokeWidth(AndroidUtilities.dp(0.65f + strength * 0.004f));
        paint.setColor(0xFFE7F5FF);
        paint.setAlpha((int) Math.max(28, Math.min(175, 30 + strength * 1.35f)));
        int seeds = Math.max(4, Math.min(18, (int) ((right - left) / AndroidUtilities.dp(28))));
        float available = bottom - top;
        float length = Math.min(available * 0.72f, AndroidUtilities.dp(8 + strength * 0.22f));
        for (int i = 0; i < seeds; i++) {
            float x = left + (right - left) * (i + 0.5f) / seeds;
            float drift = ((i % 3) - 1) * AndroidUtilities.dp(1.5f);
            canvas.drawLine(x, top, x + drift, top + length, paint);
            for (int level = 0; level < 4; level++) {
                float y = top + length * (0.18f + level * 0.19f);
                float branch = AndroidUtilities.dp(2.5f + strength * 0.075f) * (1f - level * 0.12f);
                float tipY = Math.min(bottom, y + branch * 0.78f);
                float stemX = x + drift * (y - top) / Math.max(1f, length);
                canvas.drawLine(stemX, y, x - branch, tipY, paint);
                canvas.drawLine(stemX, y, x + branch, tipY, paint);
                float twig = branch * 0.42f;
                canvas.drawLine(x - branch, tipY, x - branch - twig, Math.min(bottom, tipY + twig), paint);
                canvas.drawLine(x + branch, tipY, x + branch + twig, Math.min(bottom, tipY + twig), paint);
            }
        }
        paint.setStyle(Paint.Style.FILL);
    }

    private void drawFrostOnWindow(Canvas canvas) {
        if (!prefs().getBoolean(FROST_WINDOWS, false)) return;
        int strength = Math.max(0, Math.min(100, prefs().getInt(FROST_INTENSITY, 55)));
        int alpha = 18 + strength / 3;
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0xFFDCEEFF);
        paint.setAlpha(alpha);
        float edge = AndroidUtilities.dp(9 + strength / 12f);
        android.graphics.Path frost = new android.graphics.Path();
        frost.moveTo(0, 0);
        for (int i = 0; i <= 24; i++) {
            float x = getWidth() * i / 24f;
            float y = edge * (0.28f + 0.72f * (0.5f + 0.5f * (float)Math.sin(i * 1.73)));
            frost.lineTo(x, y);
        }
        frost.lineTo(getWidth(), 0);
        frost.close();
        canvas.drawPath(frost, paint);
        frost.reset();
        frost.moveTo(0, getHeight());
        for (int i = 24; i >= 0; i--) {
            float x = getWidth() * i / 24f;
            float y = getHeight() - edge * (0.25f + 0.75f * (0.5f + 0.5f * (float)Math.cos(i * 1.41)));
            frost.lineTo(x, y);
        }
        frost.lineTo(0, getHeight());
        frost.close();
        canvas.drawPath(frost, paint);
    }

"""
    if snow.count(anchor) != 1: raise SystemExit("snow onDraw anchor mismatch")
    snow = snow.replace(anchor, method + anchor, 1)

# Add calls to effects before animation scheduling.
tail = "        drawAccumulatedMessageSnow(canvas, dt);\n        drawShakeOffParticles(canvas, dt);"
if tail in snow and "drawFrostOnMessages(canvas);" not in snow:
    snow = snow.replace(tail, tail + "\n        drawFrostOnMessages(canvas);\n        drawFrostOnWindow(canvas);", 1)

# Correct contrast regardless of the app's active theme.
settings = settings.replace(
    '        root.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));',
    '        root.setBackgroundColor(0xFF151620);'
)
settings = settings.replace(
    '        int primary = Theme.getColor(Theme.key_windowBackgroundWhiteBlackText);\n        int secondary = Theme.getColor(Theme.key_windowBackgroundWhiteGrayText);',
    '        int primary = 0xFFF1F3FA;\n        int secondary = 0xFFB8C0D0;'
)
# Force radio labels and controls to remain readable on the dark Praizgram page.
settings = settings.replace('        modeGroup.setOrientation(LinearLayout.HORIZONTAL);',
    '        modeGroup.setOrientation(LinearLayout.HORIZONTAL);')
settings = settings.replace('        shapeGroup.setOrientation(LinearLayout.HORIZONTAL);',
    '        shapeGroup.setOrientation(LinearLayout.HORIZONTAL);')
settings = settings.replace('        volumetric.setText("Объёмные");', '        volumetric.setText("Объёмные");\n        volumetric.setTextColor(primary);')
settings = settings.replace('        flat.setText("Плоские хлопья");', '        flat.setText("Плоские хлопья");\n        flat.setTextColor(primary);')
settings = settings.replace('            shapeButtons[i].setText(shapeNames[i]);', '            shapeButtons[i].setText(shapeNames[i]);\n            shapeButtons[i].setTextColor(primary);')
settings = settings.replace('        toggle.setChecked(prefs().getBoolean(ENABLED, false));',
    '        toggle.setChecked(prefs().getBoolean(ENABLED, false));\n        toggle.setTextColor(primary);')

# Independent settings controls appended before the explanatory footer.
footer = '''        addSpace(content, 14);
        content.addView(text(context, "Настройки сохраняются автоматически. Эффект не использует системное наложение и не появляется в других приложениях.", 13, secondary, false),'''
controls = r'''        addSpace(content, 18);
        content.addView(text(context, "Снег на сообщениях", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch messageSnow = new Switch(context);
        messageSnow.setText("Накапливать снег на пузырях");
        messageSnow.setTextColor(primary);
        messageSnow.setChecked(prefs().getBoolean("praizgram_message_snow_enabled", true));
        messageSnow.setOnCheckedChangeListener((b, checked) -> { prefs().edit().putBoolean("praizgram_message_snow_enabled", checked).apply(); PraizgramSnowView.invalidateActive(); });
        content.addView(messageSnow, new LinearLayout.LayoutParams(-1, -2));

        addSpace(content, 12);
        content.addView(text(context, "Иней", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch frostWindows = new Switch(context);
        frostWindows.setText("Иней на окнах");
        frostWindows.setTextColor(primary);
        frostWindows.setChecked(prefs().getBoolean("praizgram_frost_windows_enabled", false));
        frostWindows.setOnCheckedChangeListener((b, checked) -> { prefs().edit().putBoolean("praizgram_frost_windows_enabled", checked).apply(); PraizgramSnowView.invalidateActive(); });
        content.addView(frostWindows, new LinearLayout.LayoutParams(-1, -2));
        Switch frostMessages = new Switch(context);
        frostMessages.setText("Иней на сообщениях");
        frostMessages.setTextColor(primary);
        frostMessages.setChecked(prefs().getBoolean("praizgram_frost_messages_enabled", false));
        frostMessages.setOnCheckedChangeListener((b, checked) -> { prefs().edit().putBoolean("praizgram_frost_messages_enabled", checked).apply(); PraizgramSnowView.invalidateActive(); });
        content.addView(frostMessages, new LinearLayout.LayoutParams(-1, -2));
        TextView frostValue = text(context, "", 13, secondary, false);
        content.addView(frostValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar frostIntensity = new SeekBar(context);
        frostIntensity.setMax(100);
        frostIntensity.setProgress(Math.max(0, Math.min(100, prefs().getInt("praizgram_frost_intensity", 55))));
        content.addView(frostIntensity, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(42)));
        Runnable updateFrost = () -> frostValue.setText("Интенсивность инея · " + frostIntensity.getProgress() + "%");
        updateFrost.run();
        frostIntensity.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                prefs().edit().putInt("praizgram_frost_intensity", p).apply(); updateFrost.run(); PraizgramSnowView.invalidateActive();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });


        addSpace(content, 18);
        content.addView(text(context, "Прозрачность сообщений", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch messageTransparency = new Switch(context);
        messageTransparency.setText("Включить прозрачность");
        messageTransparency.setTextColor(primary);
        messageTransparency.setChecked(prefs().getBoolean("praizgram_message_transparency_enabled", false));
        messageTransparency.setOnCheckedChangeListener((b, checked) -> {
            prefs().edit().putBoolean("praizgram_message_transparency_enabled", checked).apply();
            PraizgramSnowView.invalidateActive();
            PraizgramSnowView.invalidateActive();
        });
        content.addView(messageTransparency, new LinearLayout.LayoutParams(-1, -2));
        TextView transparencyValue = text(context, "", 13, secondary, false);
        content.addView(transparencyValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar transparency = new SeekBar(context);
        transparency.setMax(80);
        transparency.setProgress(Math.max(0, Math.min(80, prefs().getInt("praizgram_message_transparency", 20))));
        content.addView(transparency, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(42)));
        Runnable updateTransparency = () -> transparencyValue.setText("Прозрачность · " + transparency.getProgress() + "%");
        updateTransparency.run();
        transparency.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                prefs().edit().putInt("praizgram_message_transparency", p).apply();
                updateTransparency.run();
                PraizgramSnowView.invalidateActive();
                PraizgramSnowView.invalidateActive();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });

        addSpace(content, 18);
        content.addView(text(context, "Liquid Glass", 18, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch glassMessages = new Switch(context);
        glassMessages.setText("Жидкое стекло на сообщениях");
        glassMessages.setTextColor(primary);
        glassMessages.setChecked(prefs().getBoolean("praizgram_glass_messages_enabled", false));
        glassMessages.setOnCheckedChangeListener((b, checked) -> {
            prefs().edit().putBoolean("praizgram_glass_messages_enabled", checked).apply();
            PraizgramSnowView.invalidateActive();
            PraizgramSnowView.invalidateActive();
        });
        content.addView(glassMessages, new LinearLayout.LayoutParams(-1, -2));
        TextView messageGlassValue = text(context, "", 13, secondary, false);
        content.addView(messageGlassValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar messageGlassStrength = new SeekBar(context);
        messageGlassStrength.setMax(100);
        messageGlassStrength.setProgress(Math.max(0, Math.min(100, prefs().getInt("praizgram_glass_messages_strength", 65))));
        content.addView(messageGlassStrength, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(40)));
        Runnable updateMessageGlass = () -> messageGlassValue.setText("Выраженность стекла сообщений · " + messageGlassStrength.getProgress() + "%");
        updateMessageGlass.run();
        messageGlassStrength.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                prefs().edit().putInt("praizgram_glass_messages_strength", p).apply();
                updateMessageGlass.run();
                PraizgramSnowView.invalidateActive();
                PraizgramSnowView.invalidateActive();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });

        Switch glassComposer = new Switch(context);
        glassComposer.setText("Жидкое стекло нижней панели");
        glassComposer.setTextColor(primary);
        glassComposer.setChecked(prefs().getBoolean("praizgram_glass_composer_enabled", false));
        glassComposer.setOnCheckedChangeListener((b, checked) -> {
            prefs().edit().putBoolean("praizgram_glass_composer_enabled", checked).apply();
            PraizgramSnowView.invalidateActive();
            PraizgramSnowView.invalidateActive();
        });
        content.addView(glassComposer, new LinearLayout.LayoutParams(-1, -2));
        TextView composerGlassValue = text(context, "", 13, secondary, false);
        content.addView(composerGlassValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar composerGlassStrength = new SeekBar(context);
        composerGlassStrength.setMax(100);
        composerGlassStrength.setProgress(Math.max(0, Math.min(100, prefs().getInt("praizgram_glass_composer_strength", 70))));
        content.addView(composerGlassStrength, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(40)));
        Runnable updateComposerGlass = () -> composerGlassValue.setText("Выраженность стекла нижней панели · " + composerGlassStrength.getProgress() + "%");
        updateComposerGlass.run();
        composerGlassStrength.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                prefs().edit().putInt("praizgram_glass_composer_strength", p).apply();
                updateComposerGlass.run();
                PraizgramSnowView.invalidateActive();
                PraizgramSnowView.invalidateActive();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });

'''
if "Снег на сообщениях" not in settings:
    if settings.count(footer) != 1: raise SystemExit("settings footer anchor mismatch")
    settings = settings.replace(footer, controls + footer, 1)

snow_path.write_text(snow, encoding="utf-8")
settings_path.write_text(settings, encoding="utf-8")
print("PRAIZGRAM_FROST_AND_SETTINGS_FIXES_APPLIED")


# Arrange the four effect samples in the settings flow instead of stacking them
# together above the controls. The snow controls remain the first group.
settings = settings_path.read_text(encoding="utf-8")
preview_start = settings.find('        String[] previewCharacters = {"sonic", "amy", "tails", "knuckles", "shadow"};')
if preview_start < 0:
    raise SystemExit("Praizgram preview loop start missing")
preview_end = settings.find("        addSpace(content, 16);", preview_start)
if preview_end < 0:
    raise SystemExit("Praizgram preview loop end missing")
settings = settings[:preview_start] + settings[preview_end:]

helper = """    private void addPraizgramPreview(Context context, LinearLayout content, String character, String title, int effect) {
        LinearLayout sample = new LinearLayout(context);
        sample.setOrientation(LinearLayout.VERTICAL);
        TextView sampleTitle = text(context, title, 16, 0xFFF1F3FA, true);
        sampleTitle.setPadding(AndroidUtilities.dp(2), AndroidUtilities.dp(12), AndroidUtilities.dp(2), AndroidUtilities.dp(8));
        sample.addView(sampleTitle, new LinearLayout.LayoutParams(-1, -2));
        FrameLayout sampleFrame = new FrameLayout(context);
        sampleFrame.setClipToOutline(true);
        PraizgramChatPreviewView sampleChat = new PraizgramChatPreviewView(context, this);
        sampleChat.setCharacter(character);
        sampleFrame.addView(sampleChat, new FrameLayout.LayoutParams(-1, -1));
        if (effect == 0 || effect == 1) {
            sampleFrame.addView(new PraizgramSnowView(context, true, effect), new FrameLayout.LayoutParams(-1, -1));
        }
        sample.addView(sampleFrame, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(250)));
        content.addView(sample, new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 10);
    }

"""
method_anchor = "    @Override\n    public View createView(Context context) {"
if "private void addPraizgramPreview(" not in settings:
    if settings.count(method_anchor) != 1:
        raise SystemExit("Praizgram preview helper insertion anchor missing")
    settings = settings.replace(method_anchor, helper + method_anchor, 1)

def insert_once(anchor, extra, label):
    global settings
    if anchor not in settings:
        raise SystemExit("Praizgram layout anchor missing: " + label)
    settings = settings.replace(anchor, anchor + extra, 1)

insert_once(
    '        content.addView(text(context, "Снег накапливается на пузырях сообщений в образце Соника и обычных чатах Telegram. Его можно стряхнуть свайпом.", 13, secondary, false),',
    '\n        addPraizgramPreview(context, content, "sonic", "Соник · Снег", 0);',
    "Sonic after snow settings"
)
insert_once(
    '        content.addView(text(context, "Снег накапливается на пузырях сообщений в образце Соника и обычных чатах Telegram. Его можно стряхнуть свайпом.", 13, secondary, false),\n                new LinearLayout.LayoutParams(-1, -2));\n        addPraizgramPreview(context, content, "sonic", "Соник · Снег", 0);',
    '\n        addPraizgramPreview(context, content, "amy", "Шедоу · Иней на сообщениях", 1);',
    "Amy after Sonic snow preview"
)
def insert_before(anchor, extra, label):
    global settings
    if anchor not in settings:
        raise SystemExit("Praizgram layout anchor missing: " + label)
    settings = settings.replace(anchor, extra + anchor, 1)

insert_before(
    '        addSpace(content, 18);\n        content.addView(text(context, "Прозрачность сообщений", 17, primary, true),',
    '        addPraizgramPreview(context, content, "tails", "Наклз · Прозрачность сообщений", 2);\n',
    "Tails after frost settings"
)
insert_before(
    '        addSpace(content, 18);\n        content.addView(text(context, "Liquid Glass", 18, primary, true),',
    '        addPraizgramPreview(context, content, "knuckles", "Тейлз · Liquid Glass на сообщениях", 3);\n',
    "Knuckles after transparency settings"
)
insert_once(
    '        Switch glassComposer = new Switch(context);',
    '        addPraizgramPreview(context, content, "shadow", "Эми · Liquid Glass нижней панели", 4);\n',
    "Shadow before composer glass setting"
)
settings_path.write_text(settings, encoding="utf-8")
print("PRAIZGRAM_PREVIEW_LAYOUT_ORDER_APPLIED")
