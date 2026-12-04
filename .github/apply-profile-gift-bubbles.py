from pathlib import Path

path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/Stars/ProfileGiftsView.java")
source = path.read_text(encoding="utf-8")

# The reference animation uses a family of translucent orbs: one dominant
# gift bubble and several smaller satellites. Their hue is not selected from
# a palette; every orb inherits the backdrop color of its own collectible.
# Gate the effect on the V2-only reorder flag so the ordinary profile remains
# visually identical to upstream.
paint_fields = """        private final Paint bubbleFillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bubbleEdgePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bubbleHighlightPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
"""
if "private final Paint bubbleFillPaint" not in source:
    marker = "        public void copy(Gift b) {"
    if marker not in source:
        raise SystemExit("Gift.copy insertion point was not found after Profile V2 preparation.")
    source = source.replace(marker, paint_fields + marker, 1)

draw_anchor = """            canvas.rotate(rotate);
            final float scale = ascale * bounce.getScale(0.1f);
            canvas.scale(scale, scale);
            particles.process();"""
draw_replacement = """            canvas.rotate(rotate);
            final float scale = ascale * bounce.getScale(0.1f);
            canvas.scale(scale, scale);

            // Bubbles are permanent in Profile V2; playback only intensifies them.
            if (profileV2ReorderingEnabled) {
                final float motion = Math.min(1f, audioMotion);
                final boolean pickedUp = draggingGift && pressedGift == this;
                final float time = android.os.SystemClock.uptimeMillis() / 1000f;
                final float phase = time * 2.0f + (id % 997) * 0.019f;
                final float pulse = 0.98f + (0.025f + 0.055f * motion) * (float) Math.sin(phase);
                final float pickupScale = pickedUp ? 1.28f : 1f;
                final float radius = gsz * 0.88f * pulse * pickupScale;
                final int glowAlpha = Math.max(0, Math.min(255, (int) (alpha * (18f + 62f * motion) * (pickedUp ? 1.05f : 1f))));

                bubbleFillPaint.setStyle(Paint.Style.FILL);
                bubbleFillPaint.setColor(color);
                bubbleFillPaint.setAlpha(glowAlpha / 3);
                canvas.drawCircle(0, 0, radius * 1.55f, bubbleFillPaint);
                bubbleFillPaint.setAlpha(glowAlpha / 2);
                canvas.drawCircle(0, 0, radius * 1.20f, bubbleFillPaint);
                bubbleFillPaint.setAlpha(glowAlpha);
                canvas.drawCircle(0, 0, radius, bubbleFillPaint);

                bubbleEdgePaint.setStyle(Paint.Style.STROKE);
                bubbleEdgePaint.setStrokeWidth(dp(1.0f + motion * 0.8f + (pickedUp ? 0.35f : 0f)));
                bubbleEdgePaint.setColor(0xFFFFFFFF);
                bubbleEdgePaint.setAlpha(Math.max(0, Math.min(255, (int) (alpha * (38f + 92f * motion) * (pickedUp ? 1.05f : 1f)))));
                canvas.drawCircle(0, 0, radius - dp(0.6f), bubbleEdgePaint);

                bubbleHighlightPaint.setStyle(Paint.Style.FILL);
                bubbleHighlightPaint.setColor(0xFFFFFFFF);
                bubbleHighlightPaint.setAlpha(Math.max(0, Math.min(255, (int) (alpha * (24f + 60f * motion)))));
                canvas.drawCircle(-radius * 0.30f, -radius * 0.34f, radius * 0.19f, bubbleHighlightPaint);
            }

            particles.process();"""

if "final float radius = gsz * 0.78f * pulse;" not in source:
    if draw_anchor not in source:
        raise SystemExit("Gift bubble draw insertion anchor was not found.")
    source = source.replace(draw_anchor, draw_replacement, 1)

path.write_text(source, encoding="utf-8")
print("PROFILE_V2_GIFT_COLOR_BUBBLES_OK")
