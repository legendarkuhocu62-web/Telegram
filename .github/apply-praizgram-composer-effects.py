#!/usr/bin/env python3
from pathlib import Path

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
settings_path = ui / "PraizgramSettingsActivity.java"
composer_path = ui / "Components/ChatActivityEnterView.java"
settings = settings_path.read_text(encoding="utf-8")
composer = composer_path.read_text(encoding="utf-8")

# Keep composer transparency inside Shadow's own preview/settings block.
if "praizgram_composer_transparency_enabled" not in settings:
    shadow_preview = '        addPraizgramPreview(context, content, "shadow", "Шедоу · Liquid Glass нижней панели", 4);'
    controls = r"""
        addSpace(content, 12);
        content.addView(text(context, "Прозрачность поля ввода", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        Switch composerTransparency = new Switch(context);
        composerTransparency.setText("Убрать фон поля ввода");
        composerTransparency.setTextColor(primary);
        composerTransparency.setChecked(prefs().getBoolean("praizgram_composer_transparency_enabled", false));
        composerTransparency.setOnCheckedChangeListener((button, checked) -> {
            prefs().edit().putBoolean("praizgram_composer_transparency_enabled", checked).apply();
            PraizgramSnowView.invalidateActive();
        });
        content.addView(composerTransparency, new LinearLayout.LayoutParams(-1, -2));
        TextView composerTransparencyValue = text(context, "", 13, secondary, false);
        content.addView(composerTransparencyValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar composerTransparencyStrength = new SeekBar(context);
        composerTransparencyStrength.setMax(100);
        composerTransparencyStrength.setProgress(Math.max(0, Math.min(100, prefs().getInt("praizgram_composer_transparency", 100))));
        content.addView(composerTransparencyStrength, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(42)));
        Runnable updateComposerTransparency = () -> composerTransparencyValue.setText("Прозрачность поля ввода · " + composerTransparencyStrength.getProgress() + "%");
        updateComposerTransparency.run();
        composerTransparencyStrength.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                prefs().edit().putInt("praizgram_composer_transparency", progress).apply();
                updateComposerTransparency.run();
                PraizgramSnowView.invalidateActive();
            }
            @Override public void onStartTrackingTouch(SeekBar seekBar) { }
            @Override public void onStopTrackingTouch(SeekBar seekBar) { }
        });
"""
    if settings.count(shadow_preview) != 1:
        raise SystemExit("Shadow preview anchor missing for composer transparency")
    settings = settings.replace(shadow_preview, shadow_preview + "\n" + controls, 1)

# Apply only to the actual composer background. Keep the existing Glass preference independent.
if "applyPraizgramComposerTransparency()" not in composer:
    anchor = "    @Override\n    protected void dispatchDraw(Canvas canvas) {"
    methods = r"""
    private final android.graphics.Paint praizgramComposerNeonPaint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
    private final java.util.WeakHashMap<android.view.View, android.graphics.drawable.Drawable> praizgramComposerBackgrounds = new java.util.WeakHashMap<>();
    private final java.util.WeakHashMap<android.view.View, Integer> praizgramComposerBackgroundAlphas = new java.util.WeakHashMap<>();

    private void applyPraizgramComposerTransparency() {
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        boolean previewAllowed = praizgramPreviewEffectMode < 0 || praizgramPreviewEffectMode == 4;
        boolean enabled = previewAllowed && preferences.getBoolean("praizgram_composer_transparency_enabled", false);
        int transparency = enabled ? Math.max(0, Math.min(100, preferences.getInt("praizgram_composer_transparency", 100))) : 0;
        applyPraizgramComposerBackgroundAlpha(this, transparency, true);
    }

    private void applyPraizgramComposerBackgroundAlpha(android.view.View view, int transparency, boolean root) {
        if (view == null) return;
        boolean eligible = root || view instanceof android.view.ViewGroup || view instanceof android.widget.EditText;
        if (eligible) {
            android.graphics.drawable.Drawable current = view.getBackground();
            if (current != null) {
                android.graphics.drawable.Drawable saved = praizgramComposerBackgrounds.get(view);
                if (saved != current) {
                    android.graphics.drawable.Drawable owned = current.mutate();
                    view.setBackground(owned);
                    praizgramComposerBackgrounds.put(view, owned);
                    praizgramComposerBackgroundAlphas.put(view, owned.getAlpha());
                    current = owned;
                }
                Integer original = praizgramComposerBackgroundAlphas.get(view);
                int baseAlpha = original == null ? 255 : original;
                current.setAlpha(Math.max(0, Math.min(255, baseAlpha * (100 - transparency) / 100)));
            }
        }
        if (view instanceof android.view.ViewGroup) {
            android.view.ViewGroup group = (android.view.ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                android.view.View child = group.getChildAt(i);
                if (child == null || child instanceof android.widget.ImageView
                        || child instanceof android.widget.Button
                        || child instanceof android.widget.ImageButton) continue;
                int[] own = new int[2];
                int[] childLocation = new int[2];
                getLocationOnScreen(own);
                child.getLocationOnScreen(childLocation);
                int top = childLocation[1] - own[1];
                if (top >= getHeight() * 0.25f) {
                    applyPraizgramComposerBackgroundAlpha(child, transparency, false);
                }
            }
        }
    }

    private void drawPraizgramComposerNeon(Canvas canvas) {
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (praizgramPreviewEffectMode >= 0 && praizgramPreviewEffectMode != 4) return;
        if (!preferences.getBoolean("praizgram_composer_transparency_enabled", false)) return;
        int[] own = new int[2];
        getLocationOnScreen(own);
        praizgramComposerNeonPaint.setStyle(android.graphics.Paint.Style.STROKE);
        praizgramComposerNeonPaint.setStrokeWidth(dp(1.05f));
        praizgramComposerNeonPaint.setColor(0xEFFFFFFF);
        praizgramComposerNeonPaint.setShadowLayer(dp(4), 0, 0, 0xCCFFFFFF);
        drawPraizgramComposerNeonChildren(this, canvas, own);
        praizgramComposerNeonPaint.clearShadowLayer();
        praizgramComposerNeonPaint.setStyle(android.graphics.Paint.Style.FILL);
    }

    private void drawPraizgramComposerNeonChildren(android.view.ViewGroup group, Canvas canvas, int[] own) {
        for (int i = 0; i < group.getChildCount(); i++) {
            android.view.View child = group.getChildAt(i);
            if (child == null || child.getVisibility() != VISIBLE) continue;
            if (child instanceof android.widget.EditText) {
                ((android.widget.EditText) child).setShadowLayer(dp(1.4f), 0, 0, 0x99FFFFFF);
            }
            if (child instanceof android.widget.ImageView && child.getWidth() >= dp(18) && child.getHeight() >= dp(18)) {
                int[] location = new int[2];
                child.getLocationOnScreen(location);
                float left = location[0] - own[0];
                float top = location[1] - own[1];
                if (top > getHeight() * 0.42f && top < getHeight() + dp(8)) {
                    float inset = dp(2);
                    canvas.drawRoundRect(left + inset, top + inset,
                            left + child.getWidth() - inset, top + child.getHeight() - inset,
                            dp(8), dp(8), praizgramComposerNeonPaint);
                }
            }
            if (child instanceof android.view.ViewGroup) {
                drawPraizgramComposerNeonChildren((android.view.ViewGroup) child, canvas, own);
            }
        }
    }

"""
    if composer.count(anchor) != 1:
        raise SystemExit("Composer dispatch method anchor mismatch")
    composer = composer.replace(anchor, methods + anchor, 1)
    call_anchor = "    protected void dispatchDraw(Canvas canvas) {\n"
    if composer.count(call_anchor) != 1:
        raise SystemExit("Composer dispatch body anchor mismatch")
    composer = composer.replace(call_anchor, call_anchor + "        applyPraizgramComposerTransparency();\n", 1)

# Draw the white neon contours after the glass backdrop call, before children are dispatched.
glass_call = "        drawPraizgramComposerGlass(canvas);"
if "drawPraizgramComposerNeon(canvas);" not in composer:
    if composer.count(glass_call) != 1:
        raise SystemExit("Composer glass draw call anchor mismatch")
    composer = composer.replace(glass_call, glass_call + "\n        drawPraizgramComposerNeon(canvas);", 1)

settings_path.write_text(settings, encoding="utf-8")
composer_path.write_text(composer, encoding="utf-8")
print("PRAIZGRAM_COMPOSER_TRANSPARENCY_AND_WHITE_NEON_APPLIED")
