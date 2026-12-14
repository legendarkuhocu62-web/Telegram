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
if "praizgram_message_snow_enabled" not in snow:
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
                for (int i = 0; i < 16; i++) {
                    float px = x + (right - x) * (i + 0.5f) / 16f;
                    float wave = (float) Math.sin(i * 1.31f + id * 0.17f);
                    float mound = depth * (0.28f + 0.34f * (0.5f + 0.5f * wave));
                    canvas.drawCircle(px, top + mound, AndroidUtilities.dp(1.0f + (i % 3) * 0.35f), paint);
                }''', 1)

# Gate message accumulation independently from global snowfall.
anchor = "    private void drawAccumulatedMessageSnow(Canvas canvas, float dt) {"
if anchor in snow and "getBoolean(MESSAGE_SNOW" not in snow:
    snow = snow.replace(anchor, anchor + '''
        if (!prefs().getBoolean(MESSAGE_SNOW, true)) return;''', 1)

# Frost on message bubbles: branching crystalline growth along their upper edge.
if "private void drawFrostOnMessages" not in snow:
    anchor = "    @Override\n    protected void onDraw(Canvas canvas) {"
    method = r"""
    private void drawFrostOnMessages(Canvas canvas) {
        if (!prefs().getBoolean(FROST_MESSAGES, false) || !(getParent() instanceof ViewGroup)) return;
        ViewGroup root = (ViewGroup) getParent();
        int[] rootLoc = new int[2], ownLoc = new int[2];
        root.getLocationOnScreen(rootLoc);
        getLocationOnScreen(ownLoc);
        canvas.save();
        canvas.translate(rootLoc[0] - ownLoc[0], rootLoc[1] - ownLoc[1]);
        drawFrostChildren(canvas, root);
        canvas.restore();
    }

    private void drawFrostChildren(Canvas canvas, View view) {
        if (view == this || view.getVisibility() != VISIBLE) return;
        if (view.getClass().getName().endsWith(".ChatMessageCell") && view.getWidth() > 0) {
            int[] p = new int[2];
            view.getLocationOnScreen(p);
            float left = p[0] - getLocationOnScreenX() + readCellCoordinate(view, "getBackgroundDrawableLeft", AndroidUtilities.dp(8));
            float right = p[0] - getLocationOnScreenX() + readCellCoordinate(view, "getBackgroundDrawableRight", view.getWidth() - AndroidUtilities.dp(8));
            float top = p[1] - getLocationOnScreenY() + readCellCoordinate(view, "getBackgroundDrawableTop", AndroidUtilities.dp(4));
            drawFrostBranches(canvas, left, right, top, prefs().getInt(FROST_INTENSITY, 55));
        }
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) drawFrostChildren(canvas, group.getChildAt(i));
        }
    }

    private int getLocationOnScreenX() { int[] p = new int[2]; getLocationOnScreen(p); return p[0]; }
    private int getLocationOnScreenY() { int[] p = new int[2]; getLocationOnScreen(p); return p[1]; }

    private void drawFrostBranches(Canvas canvas, float left, float right, float top, int strength) {
        if (right <= left) return;
        float d = AndroidUtilities.density;
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeWidth(AndroidUtilities.dp(0.8f));
        int alpha = Math.max(25, Math.min(150, 25 + strength));
        paint.setColor(0xFFD9F0FF);
        paint.setAlpha(alpha);
        int count = Math.max(5, (int) ((right - left) / AndroidUtilities.dp(22)));
        for (int i = 0; i < count; i++) {
            float x = left + (right - left) * (i + 0.5f) / count;
            float len = AndroidUtilities.dp(3 + (i % 4) * 1.6f) * (0.45f + strength / 100f);
            float direction = (i % 2 == 0) ? 1f : -1f;
            canvas.drawLine(x, top + AndroidUtilities.dp(1), x + direction * len * .35f, top + len, paint);
            canvas.drawLine(x + direction * len * .35f, top + len, x + direction * len, top + len * 1.45f, paint);
            canvas.drawLine(x + direction * len * .35f, top + len, x - direction * len * .45f, top + len * 1.35f, paint);
            canvas.drawCircle(x, top, AndroidUtilities.dp(0.9f), paint);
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
    '        modeGroup.setOrientation(LinearLayout.HORIZONTAL);\n        modeGroup.setButtonTintList(android.content.res.ColorStateList.valueOf(0xFFB9C9E8));')
settings = settings.replace('        shapeGroup.setOrientation(LinearLayout.HORIZONTAL);',
    '        shapeGroup.setOrientation(LinearLayout.HORIZONTAL);\n        shapeGroup.setButtonTintList(android.content.res.ColorStateList.valueOf(0xFFB9C9E8));')
settings = settings.replace('        volumetric.setText("Объёмные");', '        volumetric.setText("Объёмные");\n        volumetric.setTextColor(primary);\n        volumetric.setButtonTintList(android.content.res.ColorStateList.valueOf(0xFFB9C9E8));')
settings = settings.replace('        flat.setText("Плоские хлопья");', '        flat.setText("Плоские хлопья");\n        flat.setTextColor(primary);\n        flat.setButtonTintList(android.content.res.ColorStateList.valueOf(0xFFB9C9E8));')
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
        messageSnow.setOnCheckedChangeListener((b, checked) -> prefs().edit().putBoolean("praizgram_message_snow_enabled", checked).apply());
        content.addView(messageSnow, new LinearLayout.LayoutParams(-1, -2));

        addSpace(content, 12);
        content.addView(text(context, "Иней", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch frostWindows = new Switch(context);
        frostWindows.setText("Иней на окнах");
        frostWindows.setTextColor(primary);
        frostWindows.setChecked(prefs().getBoolean("praizgram_frost_windows_enabled", false));
        frostWindows.setOnCheckedChangeListener((b, checked) -> prefs().edit().putBoolean("praizgram_frost_windows_enabled", checked).apply());
        content.addView(frostWindows, new LinearLayout.LayoutParams(-1, -2));
        Switch frostMessages = new Switch(context);
        frostMessages.setText("Иней на сообщениях");
        frostMessages.setTextColor(primary);
        frostMessages.setChecked(prefs().getBoolean("praizgram_frost_messages_enabled", false));
        frostMessages.setOnCheckedChangeListener((b, checked) -> prefs().edit().putBoolean("praizgram_frost_messages_enabled", checked).apply());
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
                prefs().edit().putInt("praizgram_frost_intensity", p).apply(); updateFrost.run();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });

        addSpace(content, 12);
        content.addView(text(context, "Прозрачность окна", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch transparencyEnabled = new Switch(context);
        transparencyEnabled.setText("Включить прозрачность");
        transparencyEnabled.setTextColor(primary);
        transparencyEnabled.setChecked(prefs().getBoolean("praizgram_window_transparency_enabled", false));
        transparencyEnabled.setOnCheckedChangeListener((b, checked) -> prefs().edit().putBoolean("praizgram_window_transparency_enabled", checked).apply());
        content.addView(transparencyEnabled, new LinearLayout.LayoutParams(-1, -2));
        TextView transparencyValue = text(context, "", 13, secondary, false);
        content.addView(transparencyValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar transparency = new SeekBar(context);
        transparency.setMax(100);
        transparency.setProgress(Math.max(0, Math.min(100, prefs().getInt("praizgram_window_transparency", 35))));
        content.addView(transparency, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(42)));
        Runnable updateTransparency = () -> transparencyValue.setText("Прозрачность · " + transparency.getProgress() + "%");
        updateTransparency.run();
        transparency.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                prefs().edit().putInt("praizgram_window_transparency", p).apply(); updateTransparency.run();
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
