from pathlib import Path

path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/Stars/ProfileGiftsView.java")
source = path.read_text(encoding="utf-8")

# The reference animation uses a family of translucent orbs: one dominant
# gift bubble and several smaller satellites. Their hue is not selected from
# a palette; every orb inherits the backdrop color of its own collectible.
# Gate the effect on the V2-only reorder flag so the ordinary profile remains
# visually identical to upstream.
anchor = """        public final ButtonBounce bounce = new ButtonBounce(ProfileGiftsView.this);

        public void copy(Gift b) {"""
replacement = """        public final ButtonBounce bounce = new ButtonBounce(ProfileGiftsView.this);
        private final Paint bubbleFillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bubbleEdgePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bubbleHighlightPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public void copy(Gift b) {"""
if "private final Paint bubbleFillPaint" not in source:
    if anchor not in source:
        raise SystemExit("Gift bubble paint insertion anchor was not found.")
    source = source.replace(anchor, replacement, 1)

draw_anchor = """            canvas.rotate(rotate);
            final float scale = ascale * bounce.getScale(0.1f);
            canvas.scale(scale, scale);
            particles.process();"""
draw_replacement = """            canvas.rotate(rotate);
            final float scale = ascale * bounce.getScale(0.1f);
            canvas.scale(scale, scale);

            if (profileV2ReorderingEnabled) {
                final float time = android.os.SystemClock.uptimeMillis() / 1000f;
                final float phase = time * 1.35f + (id % 997) * 0.013f;
                final float pulse = 0.94f + 0.06f * (float) Math.sin(phase * 1.7f);
                final float radius = gsz * 0.47f * pulse;
                final int bubbleAlpha = Math.max(0, Math.min(255, (int) (alpha * 82f)));

                // Main glass bubble: color comes directly from this gift's
                // collectible backdrop (center_color), never a fixed palette.
                bubbleFillPaint.setStyle(Paint.Style.FILL);
                bubbleFillPaint.setColor(color);
                bubbleFillPaint.setAlpha(bubbleAlpha);
                canvas.drawCircle(0, 0, radius, bubbleFillPaint);

                bubbleEdgePaint.setStyle(Paint.Style.STROKE);
                bubbleEdgePaint.setStrokeWidth(dp(1.15f));
                bubbleEdgePaint.setColor(0xFFFFFFFF);
                bubbleEdgePaint.setAlpha(Math.max(0, Math.min(255, (int) (alpha * 118f))));
                canvas.drawCircle(0, 0, radius - dp(0.6f), bubbleEdgePaint);

                // Three differently sized satellites create the distinct
                // small/medium/large bubble silhouettes seen in the reference.
                final float orbit = radius * 0.82f;
                for (int bubble = 0; bubble < 3; bubble++) {
                    final float angle = phase + bubble * 2.0943951f;
                    final float size = dp(bubble == 0 ? 5.5f : (bubble == 1 ? 3.7f : 2.4f));
                    final float bx = (float) Math.cos(angle) * orbit;
                    final float by = (float) Math.sin(angle) * orbit;
                    bubbleFillPaint.setColor(color);
                    bubbleFillPaint.setAlpha(Math.max(0, Math.min(255, (int) (alpha * (bubble == 0 ? 92f : 62f)))));
                    canvas.drawCircle(bx, by, size, bubbleFillPaint);
                    bubbleEdgePaint.setStrokeWidth(dp(0.8f));
                    bubbleEdgePaint.setAlpha(Math.max(0, Math.min(255, (int) (alpha * 150f))));
                    canvas.drawCircle(bx, by, size, bubbleEdgePaint);
                }

                // Soft specular glint makes the orb read as glass rather than
                // a flat colored disk.
                bubbleHighlightPaint.setStyle(Paint.Style.FILL);
                bubbleHighlightPaint.setColor(0xFFFFFFFF);
                bubbleHighlightPaint.setAlpha(Math.max(0, Math.min(255, (int) (alpha * 92f))));
                canvas.drawCircle(-radius * 0.34f, -radius * 0.36f, radius * 0.17f, bubbleHighlightPaint);
                ProfileGiftsView.this.postInvalidateOnAnimation();
            }

            particles.process();"""
if "final float time = android.os.SystemClock.uptimeMillis() / 1000f;" not in source:
    if draw_anchor not in source:
        raise SystemExit("Gift bubble draw insertion anchor was not found.")
    source = source.replace(draw_anchor, draw_replacement, 1)

path.write_text(source, encoding="utf-8")
print("PROFILE_V2_GIFT_COLOR_BUBBLES_OK")
