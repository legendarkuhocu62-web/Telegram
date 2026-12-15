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
        if (!"sonic".equals(activeCharacter()) || !prefs().getBoolean(MESSAGE_SNOW, true)) return;''', 1)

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
            // Frost is drawn inside ChatMessageCell before its text and media,
            // so this overlay only refreshes the affected cell and never covers content.
            cell.postInvalidateOnAnimation();
        }
    }

    private android.graphics.Path getMessageBubbleClipPath(View cell, float offsetX, float offsetY) {
        try {
            java.lang.reflect.Field field = cell.getClass().getDeclaredField("currentBackgroundDrawable");
            field.setAccessible(true);
            Object drawable = field.get(cell);
            if (drawable == null) return null;
            Object value = drawable.getClass().getMethod("makePath").invoke(drawable);
            if (!(value instanceof android.graphics.Path)) return null;
            android.graphics.Path path = new android.graphics.Path((android.graphics.Path) value);
            android.graphics.Matrix matrix = new android.graphics.Matrix();
            matrix.setTranslate(offsetX, offsetY);
            path.transform(matrix);
            return path;
        } catch (Throwable ignore) {
            return null;
        }
    }

    private void drawFrostBranches(Canvas canvas, float left, float right, float top, float bottom, int strength) {
        if (right <= left || bottom <= top || strength <= 0) return;
        // A soft edge deposit with sparse, irregular crystals; no repeated tree-like motifs.
        float edgeDepth = AndroidUtilities.dp(3.5f + strength * 0.13f);
        paint.setStyle(Paint.Style.FILL);
        int edgeAlpha = Math.min(78, 12 + strength / 2);
        paint.setColor(0xFFDCEEFF);
        paint.setAlpha(255);
        paint.setShader(new android.graphics.LinearGradient(
                left, top, left, top + Math.max(AndroidUtilities.dp(1), edgeDepth),
                new int[]{(edgeAlpha << 24) | 0x00E8F7FF, (edgeAlpha / 2 << 24) | 0x00D5EEFF, 0x00000000},
                null, android.graphics.Shader.TileMode.CLAMP));
        android.graphics.Path edge = new android.graphics.Path();
        edge.moveTo(left, top);
        for (int i = 0; i <= 32; i++) {
            float x = left + (right - left) * i / 32f;
            float wave = (float) Math.sin(i * 2.17f + 0.8f) * 0.34f
                    + (float) Math.sin(i * 0.73f + 1.9f) * 0.28f;
            float y = top + edgeDepth * (0.28f + Math.abs(wave));
            edge.lineTo(x, y);
        }
        edge.lineTo(right, top);
        edge.close();
        canvas.drawPath(edge, paint);
        paint.setShader(null);

        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        paint.setStrokeWidth(AndroidUtilities.dp(0.55f));
        paint.setColor(0xFFEAF6FF);
        paint.setAlpha(Math.min(135, 22 + strength));
        int clusters = Math.max(3, Math.min(11, (int) ((right - left) / AndroidUtilities.dp(48))));
        for (int i = 0; i < clusters; i++) {
            float seed = (i * 0.6180339f + 0.17f) % 1f;
            float x = left + (right - left) * seed;
            float reach = AndroidUtilities.dp(3.5f + ((i * 7) % 9) * 0.7f + strength * 0.035f);
            float lean = (((i * 13) % 7) - 3) * AndroidUtilities.dp(0.45f);
            float endX = x + lean;
            float endY = top + reach;
            canvas.drawLine(x, top + AndroidUtilities.dp(0.8f), endX, endY, paint);
            // Uneven side facets create natural crystalline edges without a repeated silhouette.
            if ((i & 1) == 0) {
                canvas.drawLine(x + lean * 0.25f, top + reach * 0.34f,
                        x - reach * 0.42f, top + reach * 0.62f, paint);
            }
            if (i % 3 != 1) {
                canvas.drawLine(x + lean * 0.55f, top + reach * 0.61f,
                        x + reach * 0.31f, top + reach * 0.84f, paint);
            }
            if (i % 4 == 0) {
                canvas.drawLine(x - AndroidUtilities.dp(0.7f), top + AndroidUtilities.dp(1.2f),
                        x + AndroidUtilities.dp(0.7f), top + AndroidUtilities.dp(1.2f), paint);
            }
        }
        // Keep the strongest frost near the two upper corners, fading toward the center.
        paint.setStyle(Paint.Style.STROKE);
        paint.setAlpha(Math.min(105, 18 + strength * 3 / 4));
        for (int corner = 0; corner < 2; corner++) {
            float cx = corner == 0 ? left : right;
            float direction = corner == 0 ? 1f : -1f;
            float span = Math.min(AndroidUtilities.dp(18), (right - left) * 0.18f);
            for (int k = 1; k <= 3; k++) {
                float offset = span * k / 3f;
                canvas.drawLine(cx, top + offset * 0.18f,
                        cx + direction * offset, top + offset * 0.72f, paint);
            }
        }
        paint.setStyle(Paint.Style.FILL);
    }

    private void drawFrostOnWindow(Canvas canvas) {
        if (!"amy".equals(activeCharacter()) || !prefs().getBoolean(FROST_WINDOWS, false)) return;
        int strength = Math.max(0, Math.min(100, prefs().getInt(FROST_INTENSITY, 55)));
        if (strength == 0 || getWidth() <= 0 || getHeight() <= 0) return;

        int windowSave = canvas.save();
        android.graphics.Path windowClip = new android.graphics.Path();
        windowClip.addRoundRect(new android.graphics.RectF(0, 0, getWidth(), getHeight()),
                AndroidUtilities.dp(12), AndroidUtilities.dp(12), android.graphics.Path.Direction.CW);
        canvas.clipPath(windowClip);

        // Crystal-bearing frost along the upper edge, mirrored to the lower edge.
        drawFrostBranches(canvas, 0, getWidth(), 0, getHeight(), strength);
        int mirrorSave = canvas.save();
        canvas.translate(0, getHeight());
        canvas.scale(1f, -1f);
        drawFrostBranches(canvas, 0, getWidth(), 0, getHeight(), strength);
        canvas.restoreToCount(mirrorSave);

        // Side deposits fade inward instead of forming opaque white bars.
        float sideDepth = AndroidUtilities.dp(8 + strength * 0.10f);
        paint.setStyle(Paint.Style.FILL);
        paint.setShader(new android.graphics.LinearGradient(0, 0, sideDepth, 0,
                new int[]{0x35E8F7FF, 0x18D5EEFF, 0x00000000}, null, android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(0, 0, sideDepth, getHeight(), paint);
        paint.setShader(new android.graphics.LinearGradient(getWidth() - sideDepth, 0, getWidth(), 0,
                new int[]{0x00000000, 0x18D5EEFF, 0x35E8F7FF}, null, android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(getWidth() - sideDepth, 0, getWidth(), getHeight(), paint);
        paint.setShader(null);

        // Sparse irregular crystals on both vertical edges; the center remains unobstructed.
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        paint.setStrokeWidth(AndroidUtilities.dp(0.55f));
        paint.setColor(0xFFEAF6FF);
        paint.setAlpha(Math.min(112, 18 + strength));
        int clusters = Math.max(3, Math.min(9, (int) (getHeight() / AndroidUtilities.dp(72))));
        for (int i = 0; i < clusters; i++) {
            float y = getHeight() * ((i * 0.6180339f + 0.13f) % 1f);
            float reach = AndroidUtilities.dp(4 + ((i * 7) % 8) + strength * 0.045f);
            float bend = AndroidUtilities.dp((((i * 5) % 7) - 3) * 0.45f);
            canvas.drawLine(0, y, reach, y + bend, paint);
            canvas.drawLine(reach * 0.48f, y + bend * 0.45f,
                    reach * 0.76f, y + bend * 0.45f + reach * 0.36f, paint);
            canvas.drawLine(getWidth(), y + AndroidUtilities.dp(5), getWidth() - reach, y + bend, paint);
            canvas.drawLine(getWidth() - reach * 0.48f, y + bend * 0.45f,
                    getWidth() - reach * 0.76f, y + bend * 0.45f + reach * 0.36f, paint);
        }
        paint.setStyle(Paint.Style.FILL);
        paint.setShader(null);
        canvas.restoreToCount(windowSave);
    }

"""
    # The message-snow generator may already have installed this helper to
    # clip accumulated snow to rounded bubbles. Avoid emitting a duplicate Java method.
    if "private android.graphics.Path getMessageBubbleClipPath(View cell" in snow:
        helper_start = method.find("    private android.graphics.Path getMessageBubbleClipPath(View cell")
        helper_end = method.find("    private void drawFrostBranches(", helper_start)
        if helper_start >= 0 and helper_end > helper_start:
            method = method[:helper_start] + method[helper_end:]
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
            preview.invalidate();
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
                preview.invalidate();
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
            preview.invalidate();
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
                preview.invalidate();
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
            preview.invalidate();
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
                preview.invalidate();
            }
            @Override public void onStartTrackingTouch(SeekBar s) { }
            @Override public void onStopTrackingTouch(SeekBar s) { }
        });

'''
if "Снег на сообщениях" not in settings:
    if settings.count(footer) != 1: raise SystemExit("settings footer anchor mismatch")
    settings = settings.replace(footer, controls + footer, 1)

# Render Amy's message frost in ChatMessageCell's own background pass, below text.
cell_path = ui / "Cells/ChatMessageCell.java"
cell = cell_path.read_text(encoding="utf-8")
if "drawPraizgramFrostOnBubble(canvas);" not in cell:
    frost_method = r"""
    private final android.graphics.Paint praizgramFrostPaint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
    private final android.graphics.Path praizgramFrostEdge = new android.graphics.Path();

    private void drawPraizgramFrostOnBubble(Canvas canvas) {
        if (!"amy".equals(org.telegram.ui.Components.PraizgramSnowView.activeCharacter())) return;
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_frost_messages_enabled", false) || currentBackgroundDrawable == null) return;
        int strength = Math.max(0, Math.min(100, preferences.getInt("praizgram_frost_intensity", 55)));
        if (strength == 0) return;
        android.graphics.Rect bounds = currentBackgroundDrawable.getBounds();
        if (bounds == null || bounds.isEmpty()) return;
        android.graphics.Path bubble = currentBackgroundDrawable.makePath();
        if (bubble == null) return;

        canvas.save();
        canvas.clipPath(bubble);
        float depth = dp(3.0f + strength * 0.075f);
        int tintAlpha = Math.min(46, 8 + strength / 3);
        int tint = android.graphics.Color.argb(tintAlpha, 218, 238, 255);
        int softTint = android.graphics.Color.argb(tintAlpha / 2, 218, 238, 255);
        praizgramFrostPaint.setStyle(android.graphics.Paint.Style.FILL);

        // Thin icy gradients on all four rims; the center of the message stays clear.
        praizgramFrostPaint.setShader(new android.graphics.LinearGradient(
                0, bounds.top, 0, bounds.top + depth,
                new int[]{tint, softTint, 0x00000000}, new float[]{0f, 0.48f, 1f},
                android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(bounds.left, bounds.top, bounds.right, bounds.top + depth, praizgramFrostPaint);
        praizgramFrostPaint.setShader(new android.graphics.LinearGradient(
                0, bounds.bottom - depth, 0, bounds.bottom,
                new int[]{0x00000000, softTint, tint}, new float[]{0f, 0.52f, 1f},
                android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(bounds.left, bounds.bottom - depth, bounds.right, bounds.bottom, praizgramFrostPaint);
        praizgramFrostPaint.setShader(new android.graphics.LinearGradient(
                bounds.left, 0, bounds.left + depth, 0,
                new int[]{tint, softTint, 0x00000000}, new float[]{0f, 0.48f, 1f},
                android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(bounds.left, bounds.top, bounds.left + depth, bounds.bottom, praizgramFrostPaint);
        praizgramFrostPaint.setShader(new android.graphics.LinearGradient(
                bounds.right - depth, 0, bounds.right, 0,
                new int[]{0x00000000, softTint, tint}, new float[]{0f, 0.52f, 1f},
                android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(bounds.right - depth, bounds.top, bounds.right, bounds.bottom, praizgramFrostPaint);
        praizgramFrostPaint.setShader(null);

        // Irregular crystalline growth is denser near the four corners.
        praizgramFrostPaint.setStyle(android.graphics.Paint.Style.STROKE);
        praizgramFrostPaint.setStrokeCap(android.graphics.Paint.Cap.ROUND);
        praizgramFrostPaint.setStrokeJoin(android.graphics.Paint.Join.ROUND);
        praizgramFrostPaint.setStrokeWidth(dp(0.55f));
        praizgramFrostPaint.setColor(0xFFEAF6FF);
        praizgramFrostPaint.setAlpha(Math.min(128, 22 + strength));
        for (int edge = 0; edge < 4; edge++) {
            boolean horizontal = edge < 2;
            float length = horizontal ? bounds.width() : bounds.height();
            int clusters = Math.max(3, Math.min(9, (int) (length / Math.max(1, dp(48)))));
            for (int i = 0; i < clusters; i++) {
                float seed = (i * 0.6180339f + 0.17f) % 1f;
                float t = length * seed;
                float reach = dp(2.8f + ((i * 7 + edge * 3) % 7) * 0.42f + strength * 0.035f);
                float lean = (((i * 13 + edge * 5) % 7) - 3) * dp(0.38f);
                float x, y, tipX, tipY;
                if (edge == 0) {
                    x = bounds.left + t; y = bounds.top + dp(0.7f);
                    tipX = x + lean; tipY = bounds.top + reach;
                } else if (edge == 1) {
                    x = bounds.left + t; y = bounds.bottom - dp(0.7f);
                    tipX = x + lean; tipY = bounds.bottom - reach;
                } else if (edge == 2) {
                    x = bounds.left + dp(0.7f); y = bounds.top + t;
                    tipX = bounds.left + reach; tipY = y + lean;
                } else {
                    x = bounds.right - dp(0.7f); y = bounds.top + t;
                    tipX = bounds.right - reach; tipY = y + lean;
                }
                canvas.drawLine(x, y, tipX, tipY, praizgramFrostPaint);
                float branch = reach * 0.36f;
                if (horizontal) {
                    float direction = edge == 0 ? 1f : -1f;
                    canvas.drawLine(x + lean * 0.28f, y + direction * reach * 0.34f,
                            x - branch * 0.55f, y + direction * reach * 0.66f, praizgramFrostPaint);
                    canvas.drawLine(x + lean * 0.55f, y + direction * reach * 0.55f,
                            x + branch * 0.48f, y + direction * reach * 0.82f, praizgramFrostPaint);
                } else {
                    float direction = edge == 2 ? 1f : -1f;
                    canvas.drawLine(x + direction * reach * 0.34f, y + lean * 0.28f,
                            x + direction * reach * 0.66f, y - branch * 0.55f, praizgramFrostPaint);
                    canvas.drawLine(x + direction * reach * 0.55f, y + lean * 0.55f,
                            x + direction * reach * 0.82f, y + branch * 0.48f, praizgramFrostPaint);
                }
            }
        }

        // Sparse icy glints at the rim, never across message text.
        praizgramFrostPaint.setStyle(android.graphics.Paint.Style.FILL);
        for (int i = 0; i < 8; i++) {
            float t = (i + 0.5f) / 8f;
            float edgeWeight = Math.max(0f, 1f - Math.min(t, 1f - t) * 2.4f);
            if (edgeWeight < 0.12f) continue;
            praizgramFrostPaint.setAlpha((int) (Math.min(96, 18 + strength * 0.6f) * edgeWeight));
            canvas.drawCircle(bounds.left + bounds.width() * t,
                    bounds.top + dp(1 + (i % 3)), dp(0.45f + (i % 2) * 0.2f), praizgramFrostPaint);
        }
        canvas.restore();
        praizgramFrostPaint.setStyle(android.graphics.Paint.Style.FILL);
        praizgramFrostPaint.setShader(null);
    }

"""
    touch_anchor = "    @Override\n    public boolean onTouchEvent(MotionEvent event) {"
    if cell.count(touch_anchor) != 1:
        raise SystemExit("ChatMessageCell frost method insertion anchor mismatch")
    cell = cell.replace(touch_anchor, frost_method + touch_anchor, 1)
    glass_call = "        drawPraizgramGlassBackground(canvas);"
    if cell.count(glass_call) != 1:
        raise SystemExit("ChatMessageCell glass draw anchor mismatch for frost layering")
    cell = cell.replace(glass_call, glass_call + "\n        drawPraizgramFrostOnBubble(canvas);", 1)
    cell_path.write_text(cell, encoding="utf-8")

snow_path.write_text(snow, encoding="utf-8")
settings_path.write_text(settings, encoding="utf-8")
print("PRAIZGRAM_FROST_AND_SETTINGS_FIXES_APPLIED")
