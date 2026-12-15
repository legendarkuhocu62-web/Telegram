#!/usr/bin/env python3
"""Targeted Praizgram quality fixes applied after the feature generators."""
from pathlib import Path
import re

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
snow_path = ui / "Components/PraizgramSnowView.java"
settings_path = ui / "PraizgramSettingsActivity.java"

snow = snow_path.read_text(encoding="utf-8")

# Keep the snow overlay out of Android's system status/navigation bars.
needle = "        super.onDraw(canvas);\n"
clip = """        super.onDraw(canvas);
        // Keep the app-wide overlay below Android system bars. The compact settings
        // preview is already inside app content and must use its full card bounds.
        if (!preview) {
            int praizgramTopInset = Math.max(0, AndroidUtilities.statusBarHeight);
            canvas.clipRect(0, praizgramTopInset, getWidth(), getHeight());
        }
"""
if "Praizgram effects stay inside the app content" not in snow:
    if snow.count(needle) != 1:
        raise SystemExit("Snow onDraw anchor mismatch")
    snow = snow.replace(needle, clip, 1)

# Bound the particle pool and visible work at every intensity, including preview.
snow = snow.replace("private static final int MAX_FLAKES = 150;", "private static final int MAX_FLAKES = 64;")
snow = snow.replace("int count = preview ? 150 : MAX_FLAKES;", "int count = preview ? 64 : MAX_FLAKES;")
snow = snow.replace(
    "int visible = Math.max(6, Math.min(110, 6 + level));",
    "int visible = level <= 0 ? 0 : Math.max(4, Math.min(54, 4 + level / 2));"
)
# Avoid a continuous 60/90 Hz invalidation loop for a decorative effect.
snow = snow.replace("postInvalidateOnAnimation();", "postInvalidateDelayed(33);")
# Message snow animates only while fresh accumulation is growing. Once settled,
# it is redrawn by normal chat scrolling/invalidation rather than a permanent
# 30 fps overlay loop across every Telegram screen.
scheduler = "if (snowEnabled || particlesActive || messageSnowEnabled) postInvalidateDelayed(33);"
if snow.count(scheduler) != 1:
    raise SystemExit("Snow frame scheduler anchor mismatch")
snow = snow.replace(
    scheduler,
    "if ((snowEnabled && intensity() > 0) || !shakeParticles.isEmpty() || messageSnowNeedsFrames) postInvalidateDelayed(33);",
    1
)
# The message overlay's scan is expensive; message views are recycled, so a modest scan cadence is enough.
snow = snow.replace("nextMessageScanAt = now + 180;", "nextMessageScanAt = now + 420;")
# Make the active overlay available to reply-swipe handling.
ctor = """    public PraizgramSnowView(Context context, boolean preview) {
        super(context);
        this.preview = preview;"""
ctor_new = """    public PraizgramSnowView(Context context, boolean preview) {
        super(context);
        this.preview = preview;
        if (!preview) activeView = this;"""
if "if (!preview) activeView = this;" not in snow:
    if snow.count(ctor) != 1:
        raise SystemExit("PraizgramSnowView constructor anchor mismatch")
    snow = snow.replace(ctor, ctor_new, 1)

# Replace the repeated full-width branch pattern with frost that belongs to the rounded
# message surface: dense crystalline edges/corners, fading toward a clear center.
start = snow.find("    private void drawFrostBranches(")
end = snow.find("    private void drawFrostOnWindow(", start)
if start < 0 or end < 0:
    raise SystemExit("Frost drawing method anchors missing")
frost_method = r"""
    private void drawFrostBranches(Canvas canvas, float left, float right, float top, float bottom, int strength) {
        if (right <= left || bottom <= top || strength <= 0) return;
        float width = right - left;
        float height = bottom - top;
        float radius = AndroidUtilities.dp(13);
        android.graphics.Path bubble = new android.graphics.Path();
        bubble.addRoundRect(new RectF(left, top, right, bottom), radius, radius, android.graphics.Path.Direction.CW);
        canvas.save();
        canvas.clipPath(bubble);

        // Soft frozen-glass edge tint, fading toward the center of the message.
        int edgeAlpha = Math.max(12, Math.min(112, 14 + strength));
        paint.setStyle(Paint.Style.FILL);
        paint.setShader(new android.graphics.LinearGradient(
                left, top, left, top + Math.min(height * 0.62f, AndroidUtilities.dp(42)),
                new int[]{(edgeAlpha << 24) | 0x00E8F7FF, (edgeAlpha / 2 << 24) | 0x00D5EEFF, 0x00000000},
                null, android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(left, top, right, Math.min(bottom, top + AndroidUtilities.dp(44)), paint);
        paint.setShader(null);
        paint.setShader(new android.graphics.LinearGradient(
                left, bottom - Math.min(height * 0.62f, AndroidUtilities.dp(42)), left, bottom,
                new int[]{0x00000000, (edgeAlpha / 2 << 24) | 0x00D5EEFF, (edgeAlpha << 24) | 0x00E8F7FF},
                null, android.graphics.Shader.TileMode.CLAMP));
        canvas.drawRect(left, Math.max(top, bottom - AndroidUtilities.dp(44)), right, bottom, paint);
        paint.setShader(null);

        // Natural ice growth is concentrated at the bubble rim and corners.
        // Avoid evenly repeated tree motifs across the message text.
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        paint.setStrokeWidth(AndroidUtilities.dp(0.55f + strength * 0.003f));
        paint.setColor(0xFFEAF7FF);
        paint.setAlpha(Math.max(22, Math.min(132, 20 + strength)));
        float reach = Math.min(Math.min(width, height) * 0.30f, AndroidUtilities.dp(24 + strength * 0.10f));
        for (int corner = 0; corner < 4; corner++) {
            float cx = (corner == 0 || corner == 2) ? left + AndroidUtilities.dp(1) : right - AndroidUtilities.dp(1);
            float cy = (corner == 0 || corner == 1) ? top + AndroidUtilities.dp(1) : bottom - AndroidUtilities.dp(1);
            float sx = (corner == 0 || corner == 2) ? 1f : -1f;
            float sy = (corner == 0 || corner == 1) ? 1f : -1f;
            for (int arm = 0; arm < 2; arm++) {
                float offset = arm == 0 ? 0.12f : 0.30f;
                float ex = cx + sx * reach * (0.72f - arm * 0.13f);
                float ey = cy + sy * reach * (offset + arm * 0.48f);
                android.graphics.Path crystal = new android.graphics.Path();
                crystal.moveTo(cx, cy);
                crystal.lineTo(cx + sx * reach * (0.24f + arm * 0.08f), cy + sy * reach * (0.10f + arm * 0.06f));
                crystal.lineTo(ex, ey);
                canvas.drawPath(crystal, paint);
                float branchX = cx + sx * reach * (0.38f + arm * 0.10f);
                float branchY = cy + sy * reach * (0.16f + arm * 0.23f);
                float branchLen = reach * (0.16f + arm * 0.035f);
                canvas.drawLine(branchX, branchY,
                        branchX - sx * branchLen * 0.62f, branchY + sy * branchLen, paint);
                canvas.drawLine(branchX + sx * reach * 0.12f, branchY + sy * reach * 0.08f,
                        branchX + sx * (reach * 0.12f + branchLen * 0.55f),
                        branchY + sy * (reach * 0.08f + branchLen * 0.75f), paint);
            }
        }
        // Fine crystalline rim glints, deliberately sparse and strongest near corners.
        paint.setStyle(Paint.Style.FILL);
        for (int i = 0; i < 10; i++) {
            float t = (i + 0.5f) / 10f;
            float edgeWeight = Math.max(0f, 1f - Math.min(t, 1f - t) * 2.8f);
            if (edgeWeight <= 0.08f) continue;
            float x = left + width * t;
            float y = top + AndroidUtilities.dp(1 + ((i * 7) % 4));
            paint.setAlpha((int) (Math.min(90, 18 + strength * 0.55f) * edgeWeight));
            float glint = AndroidUtilities.dp(0.55f + (i % 3) * 0.16f);
            android.graphics.Path glintPath = new android.graphics.Path();
            glintPath.moveTo(x, y - glint);
            glintPath.lineTo(x + glint * 0.65f, y);
            glintPath.lineTo(x, y + glint);
            glintPath.lineTo(x - glint * 0.65f, y);
            glintPath.close();
            canvas.drawPath(glintPath, paint);
        }
        paint.setStyle(Paint.Style.FILL);
        paint.setShader(null);
        canvas.restore();
    }

"""
snow = snow[:start] + frost_method + snow[end:]

# The overlay's own animation should stop immediately when disabled or hidden.
snow = snow.replace(
    "        if (snowEnabled || particlesActive) postInvalidateDelayed(33);",
    "        if ((snowEnabled && intensity() > 0) || particlesActive) postInvalidateDelayed(33);"
)
snow_path.write_text(snow, encoding="utf-8")

settings = settings_path.read_text(encoding="utf-8")
# Slightly enlarge the compact live preview without turning it into a full chat screen.
settings = settings.replace("AndroidUtilities.dp(250)", "AndroidUtilities.dp(286)", 1)

# Use one logical selection for all eight snowflake shapes. Independent RadioGroups
# previously allowed stale checked states across rows.
old_start = settings.find("        LinearLayout shapeOptions = new LinearLayout(context);")
old_end_marker = "        content.addView(shapeOptions, new LinearLayout.LayoutParams(-1, -2));"
old_end = settings.find(old_end_marker, old_start)
if old_start < 0 or old_end < 0:
    raise SystemExit("Snow shape selector block anchors missing")
old_end += len(old_end_marker)
shape_block = r"""        LinearLayout shapeOptions = new LinearLayout(context);
        shapeOptions.setOrientation(LinearLayout.VERTICAL);
        String[] shapeNames = {"Классическая", "Звёздная", "Кристалл", "Дендрит", "Пластинка", "Иглы", "Столбик", "Ажурная"};
        RadioButton[] shapeButtons = new RadioButton[shapeNames.length];
        int savedShape = Math.max(0, Math.min(shapeNames.length - 1, prefs().getInt(SNOW_SHAPE, 0)));
        for (int row = 0; row < 4; row++) {
            LinearLayout shapeRow = new LinearLayout(context);
            shapeRow.setOrientation(LinearLayout.HORIZONTAL);
            for (int column = 0; column < 2; column++) {
                final int index = row * 2 + column;
                RadioButton option = new RadioButton(context);
                shapeButtons[index] = option;
                option.setText(shapeNames[index]);
                option.setTextColor(primary);
                option.setId(View.generateViewId());
                option.setChecked(index == savedShape);
                option.setOnClickListener(v -> {
                    for (int j = 0; j < shapeButtons.length; j++) {
                        shapeButtons[j].setChecked(j == index);
                    }
                    prefs().edit().putInt(SNOW_SHAPE, index).apply();
                    PraizgramSnowView.invalidateActive();
                });
                shapeRow.addView(option, new LinearLayout.LayoutParams(0, -2, 1f));
            }
            shapeOptions.addView(shapeRow, new LinearLayout.LayoutParams(-1, -2));
        }
        content.addView(shapeOptions, new LinearLayout.LayoutParams(-1, -2));"""
settings = settings[:old_start] + shape_block + settings[old_end:]

# Force the radio group to reflect saved mode and invalidate the live effect on changes.
settings = settings.replace(
    'modeGroup.setOnCheckedChangeListener((group, checkedId) -> prefs().edit().putInt(SNOW_MODE, checkedId == volumetric.getId() ? 0 : 1).apply());',
    'modeGroup.setOnCheckedChangeListener((group, checkedId) -> {\n            prefs().edit().putInt(SNOW_MODE, checkedId == volumetric.getId() ? 0 : 1).apply();\n            PraizgramSnowView.invalidateActive();\n            preview.invalidate();\n        });'
)
settings_path.write_text(settings, encoding="utf-8")
print("PRAIZGRAM_QUALITY_FIXES_APPLIED")
