#!/usr/bin/env python3
from pathlib import Path

root = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
snow_path = root / "Components/PraizgramSnowView.java"
cell_path = root / "Cells/ChatMessageCell.java"

snow = snow_path.read_text(encoding="utf-8")
cell = cell_path.read_text(encoding="utf-8")

# Add message-bound snow accumulation and animated shake-off particles to the
# existing in-app overlay. Bounds and message IDs are read reflectively so the
# patch remains compatible with Telegram's changing ChatMessageCell internals.
if "drawAccumulatedMessageSnow(canvas, dt);" not in snow:
    anchor = "        if (snowEnabled || particlesActive || messageSnowEnabled) postInvalidateOnAnimation();\n    }\n\n    @Override\n    protected void onWindowVisibilityChanged"
    if snow.count(anchor) != 1:
        raise SystemExit("Snow overlay onDraw tail anchor mismatch")
    snow = snow.replace(anchor, "        drawAccumulatedMessageSnow(canvas, dt);\n        drawShakeOffParticles(canvas, dt);\n" + anchor, 1)

if "private void drawAccumulatedMessageSnow" not in snow:
    anchor = "    @Override\n    protected void onDraw(Canvas canvas) {"
    methods = r"""
    private static PraizgramSnowView activeView;
    private final java.util.HashMap<String, Float> messageSnow = new java.util.HashMap<>();
    private final java.util.HashMap<String, Integer> channelMessageLastTop = new java.util.HashMap<>();
    private final java.util.HashSet<String> channelMessageOutside = new java.util.HashSet<>();
    private final java.util.ArrayList<View> cachedMessageCells = new java.util.ArrayList<>();
    private long nextMessageScanAt;
    private boolean messageSnowNeedsFrames;
    private final java.util.ArrayList<SnowParticle> shakeParticles = new java.util.ArrayList<>();

    private static final class SnowParticle {
        float x, y, vx, vy, radius, alpha;
    }

    private static String readMessageId(View cell) {
        try {
            Object value = cell.getClass().getMethod("getPraizgramMessageKey").invoke(cell);
            return value instanceof String ? (String) value : null;
        } catch (Throwable ignore) { return null; }
    }

    private boolean readIsChannelMessage(View cell) {
        try {
            Object value = cell.getClass().getMethod("isPraizgramChannelMessage").invoke(cell);
            return Boolean.TRUE.equals(value);
        } catch (Throwable ignore) { return false; }
    }

    private boolean maybeShakeChannelMessageOnScroll(String id, View cell) {
        if (!readIsChannelMessage(cell)) {
            channelMessageLastTop.remove(id);
            channelMessageOutside.remove(id);
            return false;
        }
        int[] location = new int[2];
        cell.getLocationOnScreen(location);
        int currentTop = location[1];
        Integer previousTop = channelMessageLastTop.put(id, currentTop);
        if (previousTop == null) return false;
        int deltaTop = currentTop - previousTop;
        if (Math.abs(deltaTop) < AndroidUtilities.dp(2)) return false;

        android.graphics.Rect visible = new android.graphics.Rect();
        boolean hasVisiblePart = cell.getGlobalVisibleRect(visible);
        int cellBottom = currentTop + cell.getHeight();

        // A fast channel scroll can move a whole post beyond the viewport
        // between two animation frames. In that case getGlobalVisibleRect()
        // returns false, so determine which edge it crossed using the list's
        // visible bounds and the direction in which the cell moved.
        if (!hasVisiblePart) {
            android.graphics.Rect listVisible = new android.graphics.Rect();
            // Walk to the actual RecyclerListView. ChatMessageCell may be wrapped
            // by intermediate containers, so its immediate parent is not a
            // reliable viewport for channel posts.
            View list = null;
            android.view.ViewParent parent = cell.getParent();
            while (parent instanceof View) {
                View ancestor = (View) parent;
                if (ancestor.getClass().getName().endsWith(".RecyclerListView")) {
                    list = ancestor;
                    break;
                }
                parent = ancestor.getParent();
            }
            if (list != null && list.getGlobalVisibleRect(listVisible)) {
                boolean exitedTop = deltaTop < 0 && cellBottom <= listVisible.top + AndroidUtilities.dp(2);
                boolean exitedBottom = deltaTop > 0 && currentTop >= listVisible.bottom - AndroidUtilities.dp(2);
                if ((exitedTop || exitedBottom) && channelMessageOutside.add(id)) {
                    shakeMessageSnow(id, cell);
                    return true;
                }
            }
            return false;
        }

        boolean fullyVisible = visible.top <= currentTop + AndroidUtilities.dp(2)
                && visible.bottom >= cellBottom - AndroidUtilities.dp(2);
        if (fullyVisible) {
            channelMessageOutside.remove(id);
            return false;
        }

        // Shake as soon as the post's visible edge is clipped by the
        // viewport in the same direction as the list movement.
        boolean leavingTop = deltaTop < 0 && visible.top > currentTop + AndroidUtilities.dp(2);
        boolean leavingBottom = deltaTop > 0 && visible.bottom < cellBottom - AndroidUtilities.dp(2);
        if ((leavingTop || leavingBottom) && channelMessageOutside.add(id)) {
            shakeMessageSnow(id, cell);
            return true;
        }
        return false;
    }
    private int readCellCoordinate(View cell, String method, int fallback) {
        try {
            Object value = cell.getClass().getMethod(method).invoke(cell);
            return value instanceof Number ? ((Number) value).intValue() : fallback;
        } catch (Throwable ignore) {
            return fallback;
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

    private void drawAccumulatedMessageSnow(Canvas canvas, float dt) {
        messageSnowNeedsFrames = false;
        // This switch controls accumulation and rendering, not only the reply gesture.
        if (!prefs().getBoolean("praizgram_message_snow_enabled", true)) {
            messageSnow.clear();
            return;
        }
        if (!"sonic".equals(activeCharacter())) {
            messageSnow.clear();
            return;
        }
        if (!(getParent() instanceof ViewGroup)) return;
        ViewGroup root = (ViewGroup) getParent();
        // All message coordinates below are already converted to this overlay's
        // local coordinate space; save without applying a second translation.
        canvas.save();
        refreshMessageCellCache(root);
        for (int i = 0; i < cachedMessageCells.size(); i++) {
            View cell = cachedMessageCells.get(i);
            if (cell != null && cell.getVisibility() == VISIBLE && cell.getWidth() > 0) drawSnowOnCell(canvas, cell, dt);
        }
        canvas.restore();
    }

    private void refreshMessageCellCache(ViewGroup root) {
        long now = SystemClock.uptimeMillis();
        if (now < nextMessageScanAt) return;
        nextMessageScanAt = now + 180;
        cachedMessageCells.clear();
        collectMessageCells(root);
    }

    private void collectMessageCells(View view) {
        if (view == this || view.getVisibility() != VISIBLE) return;
        if (view.getClass().getName().endsWith(".ChatMessageCell") && view.getWidth() > 0 && view.getHeight() > 0) {
            cachedMessageCells.add(view);
            return;
        }
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) collectMessageCells(group.getChildAt(i));
        }
    }

    private void drawSnowOnCell(Canvas canvas, View view, float dt) {
        String id = readMessageId(view);
        if (id == null) return;
        if (!messageSnow.containsKey(id) && messageSnow.size() > 512) {
            messageSnow.clear();
            channelMessageLastTop.clear();
            channelMessageOutside.clear();
        }
        if (maybeShakeChannelMessageOnScroll(id, view)) return;
        if (readIsChannelMessage(view) && channelMessageOutside.contains(id)) return;
        android.graphics.Rect visibleRect = new android.graphics.Rect();
        if (!view.getGlobalVisibleRect(visibleRect)) return;
        float amount = Math.min(1f, messageSnow.containsKey(id) ? messageSnow.get(id) + dt * 0.075f : dt * 0.075f);
        messageSnow.put(id, amount);
        if (amount < 0.995f) messageSnowNeedsFrames = true;
        int[] loc = new int[2], parentLoc = new int[2];
        view.getLocationOnScreen(loc);
        getLocationOnScreen(parentLoc);
        int cellVisibleSave = canvas.save();
        canvas.clipRect(
                visibleRect.left - parentLoc[0], visibleRect.top - parentLoc[1],
                visibleRect.right - parentLoc[0], visibleRect.bottom - parentLoc[1]);
        float x = loc[0] - parentLoc[0] + readCellCoordinate(view, "getBackgroundDrawableLeft", AndroidUtilities.dp(8));
        float right = loc[0] - parentLoc[0] + readCellCoordinate(view, "getBackgroundDrawableRight", view.getWidth() - AndroidUtilities.dp(8));
        float top = loc[1] - parentLoc[1] + readCellCoordinate(view, "getBackgroundDrawableTop", AndroidUtilities.dp(4));
        if (right > x && amount > 0.015f) {
            float depth = AndroidUtilities.dp(1.0f + amount * 3.5f);
            int bubbleClipSave = canvas.save();
            android.graphics.Path bubblePath = getMessageBubbleClipPath(view, loc[0] - parentLoc[0], loc[1] - parentLoc[1]);
            if (bubblePath != null) {
                canvas.clipPath(bubblePath);
            } else {
                // Reflection fallback remains bounded to the message's upper edge.
                canvas.clipRect(x, top, right, top + depth + AndroidUtilities.dp(1));
            }
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(0xFFEAF5FF);
            paint.setAlpha((int) (215 * amount));
            android.graphics.Path ridge = new android.graphics.Path();
            ridge.moveTo(x, top + depth);
            for (int i = 0; i <= 10; i++) {
                float px = x + (right - x) * i / 10f;
                ridge.lineTo(px, top + depth * (0.32f + 0.22f * (float) Math.sin(i * 1.7 + id.hashCode())));
            }
            ridge.lineTo(right, top + depth);
            ridge.close();
            canvas.drawPath(ridge, paint);
            paint.setColor(0xFFF7FBFF);
            paint.setAlpha((int) (175 * amount));
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(AndroidUtilities.dp(0.65f));
            android.graphics.Path highlight = new android.graphics.Path();
            highlight.moveTo(x, top + depth * 0.55f);
            for (int i = 0; i <= 10; i++) {
                float px = x + (right - x) * i / 10f;
                float py = top + depth * (0.32f + 0.22f * (float) Math.sin(i * 1.7 + id.hashCode()));
                highlight.lineTo(px, py);
            }
            canvas.drawPath(highlight, paint);
            paint.setStyle(Paint.Style.FILL);
            canvas.restoreToCount(bubbleClipSave);
        }
        canvas.restoreToCount(cellVisibleSave);
    }

    private void shakeMessageSnow(String id, View cell) {
        Float accumulated = messageSnow.get(id);
        if (accumulated == null || accumulated < 0.02f) return;
        while (shakeParticles.size() + 24 > 120) shakeParticles.remove(0);
        messageSnow.put(id, 0f);
        int[] loc = new int[2];
        int[] own = new int[2];
        cell.getLocationOnScreen(loc);
        getLocationOnScreen(own);
        float left = loc[0] - own[0] + readCellCoordinate(cell, "getBackgroundDrawableLeft", AndroidUtilities.dp(8));
        float right = loc[0] - own[0] + readCellCoordinate(cell, "getBackgroundDrawableRight", cell.getWidth() - AndroidUtilities.dp(8));
        float top = loc[1] - own[1] + readCellCoordinate(cell, "getBackgroundDrawableTop", AndroidUtilities.dp(4));
        for (int i = 0; i < 24; i++) {
            SnowParticle p = new SnowParticle();
            p.x = left + random.nextFloat() * Math.max(AndroidUtilities.dp(10), right - left);
            p.y = top;
            p.vx = AndroidUtilities.dp(-85 + random.nextFloat() * 170);
            p.vy = AndroidUtilities.dp(-110 - random.nextFloat() * 100);
            p.radius = AndroidUtilities.dp(1.2f + random.nextFloat() * 2.2f);
            p.alpha = 1f;
            shakeParticles.add(p);
        }
        postInvalidateOnAnimation();
    }

    public static void shakeMessageSnowFromReply(View cell, org.telegram.messenger.MessageObject message) {
        if (cell == null || message == null || activeView == null || !"sonic".equals(activeCharacter())
                || !activeView.prefs().getBoolean("praizgram_message_snow_enabled", true)) return;
        // Use the exact MessageObject selected by Telegram's native reply gesture.
        // This avoids relying on a recycled ChatMessageCell's reflected currentMessageObject.
        String id = message.getDialogId() + ":" + message.getId();
        activeView.shakeMessageSnow(id, cell);
    }

    private void drawShakeOffParticles(Canvas canvas, float dt) {
        for (int i = shakeParticles.size() - 1; i >= 0; i--) {
            SnowParticle p = shakeParticles.get(i);
            p.x += p.vx * dt;
            p.y += p.vy * dt;
            p.vy += AndroidUtilities.dp(260) * dt;
            p.vx *= 0.985f;
            p.alpha -= dt * 1.15f;
            if (p.alpha <= 0f) {
                shakeParticles.remove(i);
                continue;
            }
            // Snowflake-shaped particles; no round decorative bubbles.
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setStrokeWidth(Math.max(AndroidUtilities.dp(0.7f), p.radius * 0.45f));
            paint.setColor(0xFFEAF5FF);
            paint.setAlpha((int) (230 * p.alpha));
            float arm = p.radius * 1.65f;
            canvas.drawLine(p.x - arm, p.y, p.x + arm, p.y, paint);
            canvas.drawLine(p.x, p.y - arm, p.x, p.y + arm, paint);
            canvas.drawLine(p.x - arm * 0.72f, p.y - arm * 0.72f, p.x + arm * 0.72f, p.y + arm * 0.72f, paint);
            canvas.drawLine(p.x - arm * 0.72f, p.y + arm * 0.72f, p.x + arm * 0.72f, p.y - arm * 0.72f, paint);
            paint.setStyle(Paint.Style.FILL);
        }
    }

"""
    if snow.count(anchor) != 1:
        raise SystemExit("Snow overlay method insertion anchor mismatch")
    snow = snow.replace(anchor, methods + anchor, 1)


# Apply message-only transparency and the glass surface inside Telegram's own bubble draw pass.
if "getPraizgramMessageAlpha()" not in cell:
    anchor = "    @Override\n    public boolean onTouchEvent(MotionEvent event) {"
    methods = r"""
    private float getPraizgramMessageAlpha() {
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_message_transparency_enabled", false)) return 1f;
        int percent = Math.max(0, Math.min(80, preferences.getInt("praizgram_message_transparency", 20)));
        return 1f - percent / 100f;
    }

    private final android.graphics.Paint praizgramGlassPaint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
    private final android.graphics.Path praizgramGlassReflection = new android.graphics.Path();
    private android.graphics.Shader praizgramGlassShader;
    private int praizgramGlassLeft = Integer.MIN_VALUE, praizgramGlassTop = Integer.MIN_VALUE;
    private int praizgramGlassRight = Integer.MIN_VALUE, praizgramGlassBottom = Integer.MIN_VALUE;
    private int praizgramGlassStrength = -1;

    private void drawPraizgramGlassBackground(Canvas canvas) {
        if (currentBackgroundDrawable == null) return;
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_glass_messages_enabled", false)) return;
        int strength = Math.max(0, Math.min(100, preferences.getInt("praizgram_glass_messages_strength", 65)));
        android.graphics.Rect bounds = currentBackgroundDrawable.getBounds();
        if (bounds == null || bounds.isEmpty()) return;
        android.graphics.Path bubble = currentBackgroundDrawable.makePath();
        if (bubble == null) return;

        canvas.save();
        canvas.clipPath(bubble);
        praizgramGlassPaint.setStyle(android.graphics.Paint.Style.FILL);
        int topAlpha = 8 + strength * 20 / 100;
        if (praizgramGlassShader == null || bounds.left != praizgramGlassLeft || bounds.top != praizgramGlassTop
                || bounds.right != praizgramGlassRight || bounds.bottom != praizgramGlassBottom || strength != praizgramGlassStrength) {
            praizgramGlassLeft = bounds.left;
            praizgramGlassTop = bounds.top;
            praizgramGlassRight = bounds.right;
            praizgramGlassBottom = bounds.bottom;
            praizgramGlassStrength = strength;
            praizgramGlassShader = new android.graphics.LinearGradient(
                    bounds.left, bounds.top, bounds.right, bounds.bottom,
                    new int[]{(topAlpha << 24) | 0x00FFFFFF, 0x10E8F5FF, 0x07A9D7FF, 0x0BFFFFFF},
                    null, android.graphics.Shader.TileMode.CLAMP);
        }
        praizgramGlassPaint.setShader(praizgramGlassShader);
        canvas.drawPath(bubble, praizgramGlassPaint);
        praizgramGlassPaint.setShader(null);

        praizgramGlassPaint.setStyle(android.graphics.Paint.Style.STROKE);
        praizgramGlassPaint.setStrokeWidth(dp(0.8f + strength * 0.006f));
        praizgramGlassPaint.setColor(0x4CF4FAFF);
        canvas.drawPath(bubble, praizgramGlassPaint);

        float width = bounds.width();
        praizgramGlassReflection.reset();
        praizgramGlassReflection.moveTo(bounds.left + dp(14), bounds.top + dp(2));
        praizgramGlassReflection.cubicTo(bounds.left + width * 0.28f, bounds.top + dp(1),
                bounds.left + width * 0.62f, bounds.top + dp(5),
                bounds.right - dp(14), bounds.top + dp(2));
        praizgramGlassPaint.setStrokeWidth(dp(1.0f));
        praizgramGlassPaint.setColor(0x66FFFFFF);
        canvas.drawPath(praizgramGlassReflection, praizgramGlassPaint);
        praizgramGlassReflection.reset();
        praizgramGlassReflection.moveTo(bounds.left + dp(18), bounds.bottom - dp(3));
        praizgramGlassReflection.cubicTo(bounds.left + width * 0.34f, bounds.bottom - dp(5),
                bounds.left + width * 0.66f, bounds.bottom - dp(1),
                bounds.right - dp(18), bounds.bottom - dp(3));
        praizgramGlassPaint.setStrokeWidth(dp(0.65f));
        praizgramGlassPaint.setColor(0x2EFFFFFF);
        canvas.drawPath(praizgramGlassReflection, praizgramGlassPaint);
        praizgramGlassPaint.setStyle(android.graphics.Paint.Style.FILL);
        canvas.restore();
    }

"""
    if cell.count(anchor) != 1:
        raise SystemExit("Praizgram message alpha/glass insertion anchor mismatch")
    cell = cell.replace(anchor, methods + anchor, 1)
    old_alpha = "currentBackgroundDrawable.setAlpha((int) (255 * alphaInternal));"
    if old_alpha not in cell:
        raise SystemExit("Message background alpha draw anchors missing")
    cell = cell.replace(old_alpha, "currentBackgroundDrawable.setAlpha((int) (255 * alphaInternal * getPraizgramMessageAlpha()));")
    draw_anchor = "        drawBackgroundInternal(canvas, false);"
    if cell.count(draw_anchor) != 1:
        raise SystemExit("ChatMessageCell background draw anchor mismatch")
    cell = cell.replace(draw_anchor, draw_anchor + "\n        drawPraizgramGlassBackground(canvas);", 1)

# Add the glass surface to the real Telegram composer before its child controls are drawn.
composer_path = root / "Components/ChatActivityEnterView.java"
composer = composer_path.read_text(encoding="utf-8")
if "drawPraizgramComposerGlass(canvas);" not in composer:
    dispatch_anchor = "    @Override\n    protected void dispatchDraw(Canvas canvas) {"
    composer_methods = r"""
    private final android.graphics.Paint praizgramComposerGlassPaint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
    private final android.graphics.RectF praizgramComposerGlassRect = new android.graphics.RectF();
    private final android.graphics.Path praizgramComposerGlassReflection = new android.graphics.Path();
    private android.graphics.Shader praizgramComposerGlassShader;
    private int praizgramComposerGlassWidth = -1, praizgramComposerGlassHeight = -1, praizgramComposerGlassStrength = -1;

    private void drawPraizgramComposerGlass(Canvas canvas) {
        android.content.SharedPreferences preferences = org.telegram.messenger.MessagesController.getGlobalMainSettings();
        if (!preferences.getBoolean("praizgram_glass_composer_enabled", false)) return;
        int strength = Math.max(0, Math.min(100, preferences.getInt("praizgram_glass_composer_strength", 70)));
        android.graphics.RectF rect = praizgramComposerGlassRect;
        rect.set(0, 0, getWidth(), getHeight());
        if (rect.isEmpty()) return;
        float radius = dp(18);
        int alpha = 7 + strength * 18 / 100;
        praizgramComposerGlassPaint.setStyle(android.graphics.Paint.Style.FILL);
        if (praizgramComposerGlassShader == null || praizgramComposerGlassWidth != getWidth()
                || praizgramComposerGlassHeight != getHeight() || praizgramComposerGlassStrength != strength) {
            praizgramComposerGlassWidth = getWidth();
            praizgramComposerGlassHeight = getHeight();
            praizgramComposerGlassStrength = strength;
            praizgramComposerGlassShader = new android.graphics.LinearGradient(
                    rect.left, rect.top, rect.right, rect.bottom,
                    new int[]{(alpha << 24) | 0x00FFFFFF, 0x10E8F4FF, 0x07B4DFFF, 0x0BFFFFFF},
                    null, android.graphics.Shader.TileMode.CLAMP);
        }
        praizgramComposerGlassPaint.setShader(praizgramComposerGlassShader);
        canvas.drawRoundRect(rect, radius, radius, praizgramComposerGlassPaint);
        praizgramComposerGlassPaint.setShader(null);
        praizgramComposerGlassPaint.setStyle(android.graphics.Paint.Style.STROKE);
        praizgramComposerGlassPaint.setStrokeWidth(dp(0.9f));
        praizgramComposerGlassPaint.setColor(0x4CF4FAFF);
        canvas.drawRoundRect(rect, radius, radius, praizgramComposerGlassPaint);
        praizgramComposerGlassReflection.reset();
        praizgramComposerGlassReflection.moveTo(rect.left + radius, rect.top + dp(1));
        praizgramComposerGlassReflection.cubicTo(rect.left + rect.width() * 0.32f, rect.top + dp(1),
                rect.left + rect.width() * 0.66f, rect.top + dp(5),
                rect.right - radius, rect.top + dp(2));
        praizgramComposerGlassPaint.setStrokeWidth(dp(1.1f));
        praizgramComposerGlassPaint.setColor(0x66FFFFFF);
        canvas.drawPath(praizgramComposerGlassReflection, praizgramComposerGlassPaint);
        praizgramComposerGlassReflection.reset();
        praizgramComposerGlassReflection.moveTo(rect.left + radius, rect.bottom - dp(3));
        praizgramComposerGlassReflection.cubicTo(rect.left + rect.width() * 0.34f, rect.bottom - dp(5),
                rect.left + rect.width() * 0.66f, rect.bottom - dp(1),
                rect.right - radius, rect.bottom - dp(3));
        praizgramComposerGlassPaint.setStrokeWidth(dp(0.65f));
        praizgramComposerGlassPaint.setColor(0x2EFFFFFF);
        canvas.drawPath(praizgramComposerGlassReflection, praizgramComposerGlassPaint);
        praizgramComposerGlassPaint.setStyle(android.graphics.Paint.Style.FILL);
    }

"""
    if composer.count(dispatch_anchor) != 1:
        raise SystemExit("Praizgram composer dispatch anchor mismatch")
    composer = composer.replace(dispatch_anchor, composer_methods + dispatch_anchor + "\n        drawPraizgramComposerGlass(canvas);", 1)
    composer_path.write_text(composer, encoding="utf-8")

# Settings changes must redraw the actual visible Telegram message cells as well as the overlay.
if "activeView.cachedMessageCells" not in snow:
    invalidate_anchor = "            activeView.postInvalidateOnAnimation();"
    if snow.count(invalidate_anchor) != 1:
        raise SystemExit("Praizgram active overlay invalidation anchor mismatch")
    snow = snow.replace(invalidate_anchor, invalidate_anchor + """
            if (activeView.getRootView() != null) activeView.getRootView().postInvalidateOnAnimation();
            for (int i = 0; i < activeView.cachedMessageCells.size(); i++) {
                View cell = activeView.cachedMessageCells.get(i);
                if (cell != null) cell.postInvalidateOnAnimation();
            }""", 1)

# Keep the current overlay discoverable by ChatMessageCell touch handling.
# Restore the active overlay reference when LaunchActivity reuses an existing
# child after a detach/reattach cycle.
existing_anchor = "            if (root.getChildAt(i) instanceof PraizgramSnowView) return;"
existing_replacement = """            if (root.getChildAt(i) instanceof PraizgramSnowView) {
                activeView = (PraizgramSnowView) root.getChildAt(i);
                return;
            }"""
if existing_anchor in snow and existing_replacement not in snow:
    snow = snow.replace(existing_anchor, existing_replacement, 1)
if "activeView = view;" not in snow:
    anchor = "        PraizgramSnowView view = new PraizgramSnowView(root.getContext());"
    if snow.count(anchor) != 1:
        raise SystemExit("Snow attach anchor mismatch")
    snow = snow.replace(anchor, anchor + "\n        activeView = view;", 1)

# Expose the stable dialog/message key; the actual shake is triggered by ChatActivity's native reply callback.
if "getPraizgramMessageKey()" not in cell:
    anchor = "    @Override\n    public boolean onTouchEvent(MotionEvent event) {"
    accessor = """    public String getPraizgramMessageKey() {
        return currentMessageObject == null ? null : currentMessageObject.getDialogId() + ":" + currentMessageObject.getId();
    }

    public boolean isPraizgramChannelMessage() {
        return currentMessageObject != null && currentMessageObject.messageOwner != null
                && currentMessageObject.messageOwner.peer_id != null
                && currentMessageObject.messageOwner.peer_id.channel_id != 0;
    }

"""
    if cell.count(anchor) != 1:
        raise SystemExit("ChatMessageCell key accessor anchor mismatch")
    cell = cell.replace(anchor, accessor + anchor, 1)

chat_path = root / "ChatActivity.java"
chat = chat_path.read_text(encoding="utf-8")
native_reply_anchor = "                        MessageObject message = getSlidingMessageObject();\n                        final boolean allowReplyOnOpenTopic = canSendMessageToTopic(message);"
if "PraizgramSnowView.shakeMessageSnowFromReply(slidingView, message);" not in chat:
    if chat.count(native_reply_anchor) != 1:
        raise SystemExit("Native swipe-to-reply callback anchor mismatch")
    chat = chat.replace(native_reply_anchor,
        "                        MessageObject message = getSlidingMessageObject();\n"
        "                        org.telegram.ui.Components.PraizgramSnowView.shakeMessageSnowFromReply(slidingView, message);\n"
        "                        final boolean allowReplyOnOpenTopic = canSendMessageToTopic(message);", 1)

# Message-bound snowfall is an independent effect. Keep its overlay drawing even
# when the general screen snowfall switch is off.
early_return = "        if (!snowEnabled && !frostEnabled && !particlesActive) return;"
updated_early_return = "        if (!snowEnabled && !frostEnabled && !particlesActive && !messageSnowEnabled) return;"
if early_return in snow:
    snow = snow.replace(early_return, """        boolean messageSnowEnabled = "sonic".equals(activeCharacter())
                && prefs().getBoolean("praizgram_message_snow_enabled", true);
        if (!snowEnabled && !frostEnabled && !particlesActive && !messageSnowEnabled) return;""", 1)
elif updated_early_return not in snow:
    raise SystemExit("Message snow onDraw activation guard mismatch")

draw_tail = "        if (snowEnabled || particlesActive) postInvalidateOnAnimation();"
updated_draw_tail = "        if (snowEnabled || particlesActive || messageSnowEnabled) postInvalidateOnAnimation();"
if draw_tail in snow:
    snow = snow.replace(draw_tail, updated_draw_tail, 1)
elif updated_draw_tail not in snow:
    raise SystemExit("Message snow frame scheduling anchor mismatch")

snow_path.write_text(snow, encoding="utf-8")
cell_path.write_text(cell, encoding="utf-8")
chat_path.write_text(chat, encoding="utf-8")
print("PRAIZGRAM_MESSAGE_SNOW_ACCUMULATION_AND_SHAKE_PATCH_OK")
