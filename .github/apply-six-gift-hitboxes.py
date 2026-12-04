from pathlib import Path

path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/Stars/ProfileGiftsView.java")
source = path.read_text(encoding="utf-8")

old_draw = """            if (alpha <= 0.0f) return;
            final float gsz = dp(45);
            bounds.set(cx - gsz / 2, cy - gsz / 2, cx + gsz / 2, cy + gsz / 2);
            canvas.save();
            canvas.translate(cx, cy);
            canvas.rotate(rotate);
            final float scale = ascale * bounce.getScale(0.1f);
"""
new_draw = """            final float gsz = dp(45);
            final float hitScale = Math.max(0.65f, ascale * bounce.getScale(0.1f));
            // Refresh hit bounds for every gift on every layout frame, even
            // while its entrance alpha is zero. Otherwise some gifts retain
            // empty/stale bounds and cannot be dragged.
            bounds.set(
                    cx - gsz * hitScale / 2f,
                    cy - gsz * hitScale / 2f,
                    cx + gsz * hitScale / 2f,
                    cy + gsz * hitScale / 2f
            );
            if (alpha <= 0.0f) return;
            canvas.save();
            canvas.translate(cx, cy);
            canvas.rotate(rotate);
            final float scale = ascale * bounce.getScale(0.1f);
"""
if old_draw not in source:
    raise SystemExit("Gift.draw hit-bounds anchor did not match pinned source")
source = source.replace(old_draw, new_draw, 1)

old_hit = """    public Gift getGiftUnder(float x, float y) {
        for (int i = 0; i < gifts.size(); ++i) {
            if (gifts.get(i).bounds.contains(x, y))
                return gifts.get(i);
        }
        return null;
    }
"""
new_hit = """    public Gift getGiftUnder(float x, float y) {
        Gift best = null;
        float bestDistance = Float.MAX_VALUE;
        for (int i = 0; i < gifts.size(); ++i) {
            Gift gift = gifts.get(i);
            if (!gift.bounds.contains(x, y)) continue;
            float dx = gift.bounds.centerX() - x;
            float dy = gift.bounds.centerY() - y;
            float distance = dx * dx + dy * dy;
            if (distance < bestDistance) {
                bestDistance = distance;
                best = gift;
            }
        }
        return best;
    }
"""
if old_hit not in source:
    raise SystemExit("getGiftUnder hit-test anchor did not match pinned source")
source = source.replace(old_hit, new_hit, 1)

path.write_text(source, encoding="utf-8")
print("SIX_GIFT_HITBOX_REFRESH_AND_NEAREST_HIT_TEST_OK")
