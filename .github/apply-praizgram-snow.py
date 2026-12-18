#!/usr/bin/env python3
from pathlib import Path

root = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
settings_path = root / "SettingsActivity.java"
launch_path = root / "LaunchActivity.java"
components = root / "Components"
components.mkdir(parents=True, exist_ok=True)

settings = settings_path.read_text(encoding="utf-8")
row_anchor = '        items.add(SettingCell.Factory.of(10, IconBackgroundColors.PURPLE.top, IconBackgroundColors.PURPLE.bottom, R.drawable.settings_language, getString(R.string.SettingsLanguage), LocaleController.getCurrentLanguageName()));'
row = row_anchor + '''
        items.add(SettingCell.Factory.of(28, 0xFF55B8F2, 0xFF7167E8, R.drawable.settings_chat, "Praizgram", "Снег, сезонные эффекты и оформление"));'''
if 'SettingCell.Factory.of(28, 0xFF55B8F2' not in settings:
    if settings.count(row_anchor) != 1:
        raise SystemExit("Praizgram settings row anchor mismatch")
    settings = settings.replace(row_anchor, row, 1)

click_anchor = '''            case 17:
                showDialog(AlertsCreator.createSupportAlert(this, resourceProvider));
                break;'''
click = '''            case 28:
                presentSettingFragment(new PraizgramSettingsActivity());
                break;

''' + click_anchor
if 'case 28:' not in settings:
    if settings.count(click_anchor) != 1:
        raise SystemExit("Praizgram settings click anchor mismatch")
    settings = settings.replace(click_anchor, click, 1)
settings_path.write_text(settings, encoding="utf-8")

launch = launch_path.read_text(encoding="utf-8")
launch_anchor = '''        checkFrameMetrics();
    }

    public void checkFrameMetrics()'''
launch_replacement = '''        checkFrameMetrics();
        // In-app only: this view is attached to Telegram's own content root.
        org.telegram.ui.Components.PraizgramSnowView.attachTo(frameLayout);
    }

    public void checkFrameMetrics()'''
if "PraizgramSnowView.attachTo(frameLayout)" not in launch:
    if launch.count(launch_anchor) != 1:
        raise SystemExit("LaunchActivity root overlay anchor mismatch")
    launch = launch.replace(launch_anchor, launch_replacement, 1)
launch_path.write_text(launch, encoding="utf-8")

snow_view = r'''package org.telegram.ui.Components;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;

import java.util.ArrayList;
import java.util.Random;

public final class PraizgramSnowView extends View {
    private static final String ENABLED = "praizgram_snow_enabled";
    private static final String INTENSITY = "praizgram_snow_intensity";
    private static final String SNOW_MODE = "praizgram_snow_mode";
    private static final String SNOW_SHAPE = "praizgram_snow_shape";
    private static final int MAX_FLAKES = 150;

    private static final class Flake {
        float x, y, radius, speed, drift, phase, alpha;
    }

    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint previewPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final ArrayList<Flake> flakes = new ArrayList<>();
    private final Random random = new Random();
    private final boolean preview;
    private long lastFrame;
    private int cachedWidth, cachedHeight;
    private int frameIntensity = 55;

    public PraizgramSnowView(Context context) {
        this(context, false);
    }

    public PraizgramSnowView(Context context, boolean preview) {
        super(context);
        this.preview = preview;
        setWillNotDraw(false);
        setClickable(false);
        setFocusable(false);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        paint.setColor(Color.WHITE);
        previewPaint.setColor(Color.WHITE);
        ensureFlakes();
    }

    public static void attachTo(FrameLayout root) {
        if (root == null) return;
        for (int i = 0; i < root.getChildCount(); i++) {
            if (root.getChildAt(i) instanceof PraizgramSnowView) return;
        }
        PraizgramSnowView view = new PraizgramSnowView(root.getContext());
        root.addView(view, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));
        view.bringToFront();
    }

    public static void invalidateActive() {
        if (activeView != null && activeView.getWindowVisibility() == VISIBLE) {
            activeView.postInvalidateOnAnimation();
        }
    }

    private SharedPreferences prefs() {
        return MessagesController.getGlobalMainSettings();
    }

    private int intensity() {
        return Math.max(0, Math.min(100, prefs().getInt(INTENSITY, 55)));
    }

    private boolean enabled() {
        return preview || prefs().getBoolean(ENABLED, false);
    }

    private void ensureFlakes() {
        if (getWidth() <= 0 || getHeight() <= 0) return;
        if (cachedWidth == getWidth() && cachedHeight == getHeight() && !flakes.isEmpty()) return;
        cachedWidth = getWidth();
        cachedHeight = getHeight();
        flakes.clear();
        int count = preview ? 150 : MAX_FLAKES;
        for (int i = 0; i < count; i++) {
            Flake f = new Flake();
            reset(f, true);
            flakes.add(f);
        }
        lastFrame = 0;
    }

    private void reset(Flake f, boolean randomY) {
        f.x = random.nextFloat() * Math.max(1, getWidth());
        f.y = randomY ? random.nextFloat() * Math.max(1, getHeight()) : -random.nextFloat() * AndroidUtilities.dp(24);
        f.radius = AndroidUtilities.dp(3.0f + random.nextFloat() * 2.5f);
        f.speed = AndroidUtilities.dp(22 + random.nextFloat() * 58);
        f.drift = AndroidUtilities.dp(-10 + random.nextFloat() * 20);
        f.phase = random.nextFloat() * 6.28f;
        f.alpha = 0.28f + random.nextFloat() * 0.62f;
    }

    private void drawPreviewScene(Canvas canvas) {
        final float w = getWidth();
        final float h = getHeight();
        final float d = AndroidUtilities.density;
        if (w <= 0 || h <= 0) return;

        // A compact Telegram-like chat preview, not placeholder message bars.
        previewPaint.setStyle(Paint.Style.FILL);
        previewPaint.setShader(null);
        previewPaint.setColor(0xFF101D36);
        canvas.drawRect(0, 0, w, h, previewPaint);

        // Night-sky wallpaper and subtle moon glow.
        previewPaint.setColor(0xFF172B50);
        canvas.drawRect(0, h * 0.18f, w, h, previewPaint);
        previewPaint.setColor(0xFF294777);
        canvas.drawCircle(w * 0.82f, h * 0.34f, Math.min(w, h) * 0.22f, previewPaint);
        previewPaint.setColor(0xFFB7D5FF);
        canvas.drawCircle(w * 0.82f, h * 0.34f, Math.min(w, h) * 0.075f, previewPaint);

        // Small stars.
        previewPaint.setColor(0x99D8E8FF);
        float[][] stars = {{.08f,.28f},{.21f,.36f},{.42f,.25f},{.59f,.39f},{.91f,.24f},{.73f,.48f},{.13f,.61f},{.86f,.62f}};
        for (float[] star : stars) {
            canvas.drawCircle(w * star[0], h * star[1], AndroidUtilities.dp(0.9f), previewPaint);
        }

        // Distant city silhouette at the bottom of the wallpaper.
        previewPaint.setColor(0xFF0D1A31);
        float base = h * 0.82f;
        float[] bx = {0,.07f,.15f,.23f,.31f,.40f,.49f,.58f,.68f,.77f,.87f,.95f};
        float[] bh = {.10f,.18f,.13f,.22f,.15f,.27f,.16f,.21f,.12f,.25f,.17f,.11f};
        for (int i = 0; i < bx.length; i++) {
            float left = w * bx[i];
            float right = i == bx.length - 1 ? w : w * bx[i + 1];
            float top = base - h * bh[i];
            canvas.drawRect(left, top, right + AndroidUtilities.dp(1), h, previewPaint);
        }
        previewPaint.setColor(0x668FC5FF);
        for (int i = 0; i < 26; i++) {
            float x = w * (0.04f + (i % 13) * 0.075f);
            float y = base + h * (0.025f + (i / 13) * 0.045f);
            canvas.drawRect(x, y, x + AndroidUtilities.dp(2), y + AndroidUtilities.dp(3), previewPaint);
        }

        // Chat header.
        float header = AndroidUtilities.dp(43);
        previewPaint.setColor(0xF5101A32);
        canvas.drawRect(0, 0, w, header, previewPaint);
        previewPaint.setColor(0xFF5CA8FF);
        canvas.drawCircle(AndroidUtilities.dp(48), header * .5f, AndroidUtilities.dp(14), previewPaint);
        previewPaint.setColor(Color.WHITE);
        previewPaint.setTextAlign(Paint.Align.CENTER);
        previewPaint.setTypeface(android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.BOLD));
        previewPaint.setTextSize(AndroidUtilities.dp(13));
        canvas.drawText("S", AndroidUtilities.dp(48), header * .5f + AndroidUtilities.dp(4.5f), previewPaint);
        previewPaint.setTextAlign(Paint.Align.LEFT);
        previewPaint.setTextSize(AndroidUtilities.dp(12));
        canvas.drawText("Соник", AndroidUtilities.dp(69), header * .43f, previewPaint);
        previewPaint.setColor(0xFF9EB6D9);
        previewPaint.setTypeface(android.graphics.Typeface.DEFAULT);
        previewPaint.setTextSize(AndroidUtilities.dp(9));
        canvas.drawText("в сети", AndroidUtilities.dp(69), header * .72f, previewPaint);
        previewPaint.setColor(0xFFEAF2FF);
        previewPaint.setStrokeWidth(AndroidUtilities.dp(1.8f));
        previewPaint.setStyle(Paint.Style.STROKE);
        float ax = AndroidUtilities.dp(17), ay = header * .5f;
        canvas.drawLine(ax + AndroidUtilities.dp(5), ay - AndroidUtilities.dp(6), ax - AndroidUtilities.dp(1), ay, previewPaint);
        canvas.drawLine(ax - AndroidUtilities.dp(1), ay, ax + AndroidUtilities.dp(5), ay + AndroidUtilities.dp(6), previewPaint);
        canvas.drawLine(w - AndroidUtilities.dp(48), ay - AndroidUtilities.dp(4), w - AndroidUtilities.dp(42), ay + AndroidUtilities.dp(4), previewPaint);
        canvas.drawLine(w - AndroidUtilities.dp(42), ay + AndroidUtilities.dp(4), w - AndroidUtilities.dp(36), ay - AndroidUtilities.dp(4), previewPaint);
        previewPaint.setStyle(Paint.Style.FILL);

        // Message bubbles.
        float pad = AndroidUtilities.dp(9);
        float bubbleH = Math.max(AndroidUtilities.dp(28), h * .14f);
        float left = pad;
        float right = w - pad;
        previewPaint.setColor(0xE82A3B5C);
        canvas.drawRoundRect(new RectF(left, header + h * .10f, w * .69f, header + h * .10f + bubbleH), AndroidUtilities.dp(13), AndroidUtilities.dp(13), previewPaint);
        previewPaint.setColor(0xFFECF3FF);
        previewPaint.setTextSize(AndroidUtilities.dp(10));
        previewPaint.setTypeface(android.graphics.Typeface.DEFAULT);
        canvas.drawText("Привет! Как дела?", left + AndroidUtilities.dp(10), header + h * .10f + bubbleH * .57f, previewPaint);

        previewPaint.setColor(0xFF315CC2);
        float outTop = header + h * .31f;
        canvas.drawRoundRect(new RectF(w * .31f, outTop, right, outTop + bubbleH), AndroidUtilities.dp(13), AndroidUtilities.dp(13), previewPaint);
        previewPaint.setColor(Color.WHITE);
        canvas.drawText("Отлично! ❄", w * .31f + AndroidUtilities.dp(10), outTop + bubbleH * .57f, previewPaint);

        previewPaint.setColor(0xE82A3B5C);
        float inTop = header + h * .52f;
        canvas.drawRoundRect(new RectF(left, inTop, w * .77f, inTop + bubbleH), AndroidUtilities.dp(13), AndroidUtilities.dp(13), previewPaint);
        previewPaint.setColor(0xFFECF3FF);
        canvas.drawText("Снег красиво выглядит!", left + AndroidUtilities.dp(10), inTop + bubbleH * .57f, previewPaint);

        // Composer strip, anchored to the bottom of the preview.
        float composerTop = h - AndroidUtilities.dp(39);
        previewPaint.setColor(0xF5101A32);
        canvas.drawRect(0, composerTop, w, h, previewPaint);
        previewPaint.setColor(0xFF25395E);
        canvas.drawRoundRect(new RectF(pad, composerTop + AndroidUtilities.dp(5), w - pad, h - AndroidUtilities.dp(5)), AndroidUtilities.dp(18), AndroidUtilities.dp(18), previewPaint);
        previewPaint.setColor(0xFFB5C5E0);
        previewPaint.setTextSize(AndroidUtilities.dp(10));
        canvas.drawText("Сообщение", pad + AndroidUtilities.dp(13), composerTop + AndroidUtilities.dp(24), previewPaint);
        previewPaint.setStyle(Paint.Style.STROKE);
        previewPaint.setStrokeWidth(AndroidUtilities.dp(1.5f));
        canvas.drawCircle(w - AndroidUtilities.dp(25), composerTop + AndroidUtilities.dp(20), AndroidUtilities.dp(5), previewPaint);
        previewPaint.setStyle(Paint.Style.FILL);
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        cachedWidth = 0;
        ensureFlakes();
    }

    private void drawSnowflake(Canvas canvas, Flake f, int mode, int shape) {
        float r = f.radius;
        float alpha = Math.min(1f, f.alpha * (0.62f + frameIntensity / 260f));
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        if (mode == 0) {
            paint.setColor(0x665D789D);
            paint.setAlpha((int) (105 * alpha));
            paint.setStrokeWidth(Math.max(AndroidUtilities.dp(1.5f), r * 0.34f));
            drawSnowArms(canvas, f, r, shape, AndroidUtilities.dp(0.8f), paint);
            paint.setColor(0xFFEAF6FF);
            paint.setAlpha((int) (245 * alpha));
            paint.setStrokeWidth(Math.max(AndroidUtilities.dp(1.1f), r * 0.25f));
            drawSnowArms(canvas, f, r * 0.94f, shape, 0, paint);
            // No round center highlights: keep volumetric flakes crystalline, not bubble-like.
        } else {
            paint.setColor(0xFFEAF4FF);
            paint.setAlpha((int) (225 * alpha));
            paint.setStrokeWidth(Math.max(AndroidUtilities.dp(1.0f), r * 0.22f));
            drawSnowArms(canvas, f, r, shape, 0, paint);
            // Keep the center clear; the arms already define the snowflake shape.
        }
        paint.setStyle(Paint.Style.FILL);
    }

    private void drawSnowArms(Canvas canvas, Flake f, float r, int shape, float offset, Paint p) {
        int arms = shape == 1 ? 8 : (shape == 2 ? 4 : (shape == 5 ? 12 : 6));
        float cx = f.x + offset;
        float cy = f.y + offset;
        for (int arm = 0; arm < arms; arm++) {
            double angle = Math.PI * 2.0 * arm / arms + f.phase * 0.035;
            float dx = (float) Math.cos(angle) * r;
            float dy = (float) Math.sin(angle) * r;
            float ex = cx + dx, ey = cy + dy;
            canvas.drawLine(cx, cy, ex, ey, p);
            if (shape == 4) {
                float bx = cx + dx * 0.62f, by = cy + dy * 0.62f, branch = r * 0.28f;
                canvas.drawLine(bx, by, bx + (float)Math.cos(angle + Math.PI / 2) * branch,
                        by + (float)Math.sin(angle + Math.PI / 2) * branch, p);
            } else if (shape == 5) {
                float inner = r * 0.78f;
                canvas.drawLine(cx + (float)Math.cos(angle) * inner, cy + (float)Math.sin(angle) * inner, ex, ey, p);
            } else if (shape == 6) {
                float cap = r * 0.22f;
                canvas.drawLine(ex - (float)Math.sin(angle) * cap, ey + (float)Math.cos(angle) * cap,
                        ex + (float)Math.sin(angle) * cap, ey - (float)Math.cos(angle) * cap, p);
            } else {
                float branchAt = shape == 3 ? 0.42f : (shape == 7 ? 0.48f : 0.58f);
                float branch = r * (shape == 2 ? 0.32f : (shape == 7 ? 0.34f : 0.38f));
                float bx = cx + dx * branchAt, by = cy + dy * branchAt;
                double sideA = angle + Math.PI * 0.70, sideB = angle - Math.PI * 0.70;
                canvas.drawLine(bx, by, bx + (float)Math.cos(sideA) * branch, by + (float)Math.sin(sideA) * branch, p);
                canvas.drawLine(bx, by, bx + (float)Math.cos(sideB) * branch, by + (float)Math.sin(sideB) * branch, p);
                if (shape == 3 || shape == 7) {
                    float twig = branch * 0.48f, tx = cx + dx * 0.78f, ty = cy + dy * 0.78f;
                    canvas.drawLine(tx, ty, tx + (float)Math.cos(sideA) * twig, ty + (float)Math.sin(sideA) * twig, p);
                    canvas.drawLine(tx, ty, tx + (float)Math.cos(sideB) * twig, ty + (float)Math.sin(sideB) * twig, p);
                }
            }
        }
        if (shape == 4) {
            android.graphics.Path hex = new android.graphics.Path();
            for (int i = 0; i < 6; i++) {
                float x = cx + (float)Math.cos(Math.PI * 2 * i / 6 + f.phase * 0.035) * r * 0.48f;
                float y = cy + (float)Math.sin(Math.PI * 2 * i / 6 + f.phase * 0.035) * r * 0.48f;
                if (i == 0) hex.moveTo(x, y); else hex.lineTo(x, y);
            }
            hex.close();
            canvas.drawPath(hex, p);
        }
    }

    private View findComposerView(View view) {
        if (view == null) return null;
        if (view != this && view.getClass().getName().contains("ChatActivityEnterView")) return view;
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                View found = findComposerView(group.getChildAt(i));
                if (found != null) return found;
            }
        }
        return null;
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (preview) drawPreviewScene(canvas);
        boolean snowEnabled = enabled();
        boolean frostEnabled = prefs().getBoolean("praizgram_frost_windows_enabled", false)
                || prefs().getBoolean("praizgram_frost_messages_enabled", false);
        boolean particlesActive = !shakeParticles.isEmpty();
        if (!snowEnabled && !frostEnabled && !particlesActive) return;

        long now = SystemClock.uptimeMillis();
        float dt = lastFrame == 0 ? 0.016f : Math.min(0.05f, (now - lastFrame) / 1000f);
        lastFrame = now;
        if (snowEnabled) {
            ensureFlakes();
            int level = intensity();
            frameIntensity = level;
            int frameMode = prefs().getInt(SNOW_MODE, 0);
            int frameShape = prefs().getInt(SNOW_SHAPE, 0);
            int visible = Math.max(6, Math.min(110, 6 + level));
            float width = getWidth();
            float height = getHeight();
            // The global snowfall must never draw over the message composer.
            canvas.save();
            View composer = findComposerView(getRootView());
            if (composer != null && composer != this && composer.getWidth() > 0 && composer.getHeight() > 0) {
                int[] ownLocation = new int[2];
                int[] composerLocation = new int[2];
                getLocationOnScreen(ownLocation);
                composer.getLocationOnScreen(composerLocation);
                float left = composerLocation[0] - ownLocation[0];
                float top = composerLocation[1] - ownLocation[1];
                canvas.clipRect(left, top, left + composer.getWidth(), top + composer.getHeight(), android.graphics.Region.Op.DIFFERENCE);
            }
            for (int i = 0; i < visible && i < flakes.size(); i++) {
                Flake f = flakes.get(i);
                f.y += f.speed * dt * (0.45f + level / 100f);
                f.x += (f.drift + (float) Math.sin(now / 900f + f.phase) * AndroidUtilities.dp(8)) * dt;
                if (f.y > height + f.radius || f.x < -AndroidUtilities.dp(12) || f.x > width + AndroidUtilities.dp(12)) {
                    reset(f, false);
                    if (f.x < 0 || f.x > width) f.x = random.nextFloat() * Math.max(1, width);
                }
                drawSnowflake(canvas, f, frameMode, frameShape);
            }
            canvas.restore();
        }
        if (snowEnabled || particlesActive) postInvalidateOnAnimation();
    }

    @Override
    protected void onWindowVisibilityChanged(int visibility) {
        super.onWindowVisibilityChanged(visibility);
        if (visibility == VISIBLE && (enabled()
                || prefs().getBoolean("praizgram_frost_windows_enabled", false)
                || prefs().getBoolean("praizgram_frost_messages_enabled", false))) {
            lastFrame = 0;
            postInvalidateOnAnimation();
        } else {
            lastFrame = 0;
        }
    }

    @Override
    protected void onDetachedFromWindow() {
        super.onDetachedFromWindow();
        lastFrame = 0;
        flakes.clear();
        if (activeView == this) activeView = null;
    }
}
'''

# The settings preview uses Telegram's real message cells, ActionBar and composer.
snow_view = snow_view.replace("        if (preview) drawPreviewScene(canvas);", "")
preview_start = snow_view.find("    private void drawPreviewScene(Canvas canvas) {")
preview_end = snow_view.find("    @Override", preview_start)
if preview_start >= 0 and preview_end > preview_start:
    snow_view = snow_view[:preview_start] + snow_view[preview_end:]
if "private void drawPreviewScene" in snow_view or "canvas.drawCircle(" in snow_view:
    raise SystemExit("Fake canvas preview or round snow particles remain in PraizgramSnowView")

preview_class = r'''package org.telegram.ui.Components;

import android.app.Activity;
import android.content.Context;
import android.graphics.BitmapFactory;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.ChatMessageCell;

public final class PraizgramChatPreviewView extends LinearLayout {
    private ImageView headerAvatar;
    private TextView headerName;

    public PraizgramChatPreviewView(Context context, BaseFragment fragment) {
        super(context);
        setOrientation(VERTICAL);
        setClipToPadding(true);
        setBackgroundColor(Theme.getColor(Theme.key_chat_wallpaper));

        ActionBar header = new ActionBar(context);
        header.setTitle("");
        header.setBackButtonImage(R.drawable.ic_ab_back);
        header.setBackgroundColor(Theme.getColor(Theme.key_actionBarDefault));
        FrameLayout.LayoutParams headerAvatarParams = new FrameLayout.LayoutParams(
                AndroidUtilities.dp(36), AndroidUtilities.dp(36), Gravity.LEFT | Gravity.CENTER_VERTICAL);
        headerAvatarParams.leftMargin = AndroidUtilities.dp(56);
        headerAvatar = new ImageView(context);
        headerAvatar.setScaleType(ImageView.ScaleType.CENTER_CROP);
        GradientDrawable avatarMask = new GradientDrawable();
        avatarMask.setShape(GradientDrawable.OVAL);
        avatarMask.setColor(0xFFFFFFFF);
        headerAvatar.setBackground(avatarMask);
        headerAvatar.setClipToOutline(true);
        headerAvatar.setImageDrawable(new BitmapDrawable(getResources(),
                BitmapFactory.decodeResource(getResources(), R.drawable.sonic_sonic_icon)));
        header.addView(headerAvatar, headerAvatarParams);
        headerName = new TextView(context);
        headerName.setText("Соник");
        headerName.setTextColor(Theme.getColor(Theme.key_actionBarDefaultTitle));
        headerName.setTextSize(17);
        headerName.setTypeface(android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.NORMAL));
        FrameLayout.LayoutParams headerNameParams = new FrameLayout.LayoutParams(
                -2, -2, Gravity.LEFT | Gravity.CENTER_VERTICAL);
        headerNameParams.leftMargin = AndroidUtilities.dp(100);
        header.addView(headerName, headerNameParams);
        addView(header, new LinearLayout.LayoutParams(-1, ActionBar.getCurrentActionBarHeight()));

        FrameLayout messages = new FrameLayout(context);
        Drawable wallpaper = Theme.getCachedWallpaperNonBlocking();
        if (wallpaper != null) {
            Drawable copy = wallpaper.getConstantState() != null ? wallpaper.getConstantState().newDrawable().mutate() : wallpaper;
            messages.setBackground(copy);
        }
        addView(messages, new LinearLayout.LayoutParams(-1, 0, 1f));

        int account = UserConfig.selectedAccount;
        long selfId = UserConfig.getInstance(account).getClientUserId();
        int date = (int) (System.currentTimeMillis() / 1000L);
        TLRPC.User sonic = new TLRPC.TL_user();
        sonic.id = 900001;
        sonic.first_name = "Соник";
        Drawable sonicAvatar = new BitmapDrawable(getResources(),
                BitmapFactory.decodeResource(getResources(), R.drawable.sonic_sonic_icon));

        TLRPC.Message incoming = new TLRPC.TL_message();
        incoming.message = "Привет! Готов к приключению?";
        incoming.date = date - 90;
        incoming.dialog_id = sonic.id;
        incoming.flags = 259;
        incoming.from_id = new TLRPC.TL_peerUser();
        incoming.from_id.user_id = sonic.id;
        incoming.peer_id = new TLRPC.TL_peerUser();
        incoming.peer_id.user_id = sonic.id;
        incoming.id = 91001;
        incoming.media = new TLRPC.TL_messageMediaEmpty();
        incoming.out = false;
        MessageObject incomingObject = new MessageObject(account, incoming, true, false);
        incomingObject.customName = "Соник";
        incomingObject.customAvatarDrawable = sonicAvatar;
        incomingObject.forceAvatar = true;
        incomingObject.resetLayout();

        TLRPC.Message outgoing = new TLRPC.TL_message();
        outgoing.message = "Погнали! ❄";
        outgoing.date = date - 45;
        outgoing.dialog_id = sonic.id;
        outgoing.flags = 259;
        outgoing.from_id = new TLRPC.TL_peerUser();
        outgoing.from_id.user_id = selfId;
        outgoing.peer_id = new TLRPC.TL_peerUser();
        outgoing.peer_id.user_id = sonic.id;
        outgoing.id = 91002;
        outgoing.media = new TLRPC.TL_messageMediaEmpty();
        outgoing.out = true;
        MessageObject outgoingObject = new MessageObject(account, outgoing, true, false);
        outgoingObject.resetLayout();

        ChatMessageCell first = new ChatMessageCell(context, account, false, null, null);
        first.isChat = true;
        first.setFullyDraw(true);
        first.setMessageObject(incomingObject, null, false, false, false);
        FrameLayout.LayoutParams firstParams = new FrameLayout.LayoutParams(-1, -2, Gravity.TOP);
        firstParams.leftMargin = AndroidUtilities.dp(4);
        firstParams.rightMargin = AndroidUtilities.dp(4);
        firstParams.topMargin = AndroidUtilities.dp(8);
        messages.addView(first, firstParams);

        ChatMessageCell second = new ChatMessageCell(context, account, false, null, fragment.getResourceProvider());
        second.isChat = true;
        second.setFullyDraw(true);
        second.setMessageObject(outgoingObject, null, false, false, false);
        FrameLayout.LayoutParams secondParams = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
        secondParams.leftMargin = AndroidUtilities.dp(4);
        secondParams.rightMargin = AndroidUtilities.dp(4);
        secondParams.bottomMargin = AndroidUtilities.dp(8);
        messages.addView(second, secondParams);
        View messageBlocker = new View(context);
        messageBlocker.setClickable(true);
        messages.addView(messageBlocker, new FrameLayout.LayoutParams(-1, -1));

        Activity activity = fragment.getParentActivity();
        if (activity != null) {
            SizeNotifierFrameLayout composerContainer = new SizeNotifierFrameLayout(context);
            ChatActivityEnterView composer = new ChatActivityEnterView(activity, composerContainer, null, true);
            composer.setFocusable(false);
            composerContainer.addView(composer, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
            View composerBlocker = new View(context);
            composerBlocker.setClickable(true);
            composerContainer.addView(composerBlocker, new FrameLayout.LayoutParams(-1, -1));
            addView(composerContainer, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(56)));
        } else {
            View fallback = new View(context);
            fallback.setBackgroundColor(Theme.getColor(Theme.key_chat_messagePanelBackground));
            addView(fallback, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(48)));
        }
    }
}
'''
(components / "PraizgramChatPreviewView.java").write_text(preview_class, encoding="utf-8")

(components / "PraizgramSnowView.java").write_text(snow_view, encoding="utf-8")

settings_activity = r'''package org.telegram.ui;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.SizeNotifierFrameLayout;
import org.telegram.ui.Components.PraizgramSnowView;
import org.telegram.ui.Components.PraizgramChatPreviewView;
import org.telegram.ui.Cells.AppIconsSelectorCell;
import org.telegram.messenger.UserConfig;

public class PraizgramSettingsActivity extends BaseFragment {
    private static final String ENABLED = "praizgram_snow_enabled";
    private static final String INTENSITY = "praizgram_snow_intensity";
    private static final String SNOW_MODE = "praizgram_snow_mode";
    private static final String SNOW_SHAPE = "praizgram_snow_shape";

    private SharedPreferences prefs() {
        return MessagesController.getGlobalMainSettings();
    }

    private TextView text(Context context, String value, int size, int color, boolean bold) {
        TextView v = new TextView(context);
        v.setText(value);
        v.setTextSize(size);
        v.setTextColor(color);
        if (bold) v.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return v;
    }

    private void addSpace(LinearLayout layout, int dp) {
        View space = new View(layout.getContext());
        layout.addView(space, new LinearLayout.LayoutParams(1, AndroidUtilities.dp(dp)));
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(org.telegram.messenger.R.drawable.ic_ab_back);
        actionBar.setTitle("Praizgram");
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) finishFragment();
            }
        });

        FrameLayout root = new FrameLayout(context);
        root.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        root.addView(actionBar, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, ActionBar.getCurrentActionBarHeight()));

        ScrollView scroll = new ScrollView(context);
        scroll.setFillViewport(true);
        LinearLayout content = new LinearLayout(context);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(AndroidUtilities.dp(18), AndroidUtilities.dp(18), AndroidUtilities.dp(18), AndroidUtilities.dp(28));
        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT, ScrollView.LayoutParams.WRAP_CONTENT));
        root.addView(scroll, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT, Gravity.TOP, 0, ActionBar.getCurrentActionBarHeight() / AndroidUtilities.density, 0, 0));

        int primary = Theme.getColor(Theme.key_windowBackgroundWhiteBlackText);
        int secondary = Theme.getColor(Theme.key_windowBackgroundWhiteGrayText);

        content.addView(text(context, "Сезонные эффекты", 22, primary, true),
                new LinearLayout.LayoutParams(-1, -2));
        content.addView(text(context, "Кастомизация Praizgram", 14, secondary, false),
                new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 14);
        content.addView(text(context, "Иконки приложения", 19, primary, true),
                new LinearLayout.LayoutParams(-1, -2));
        content.addView(text(context, "Основные", 15, secondary, true),
                new LinearLayout.LayoutParams(-1, -2));
        AppIconsSelectorCell standardIcons = new AppIconsSelectorCell(context, this, UserConfig.selectedAccount, false);
        content.addView(standardIcons, new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 8);
        content.addView(text(context, "Sonic the Hedgehog", 15, secondary, true),
                new LinearLayout.LayoutParams(-1, -2));
        AppIconsSelectorCell sonicIcons = new AppIconsSelectorCell(context, this, UserConfig.selectedAccount, true);
        content.addView(sonicIcons, new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 18);

        LinearLayout enableRow = new LinearLayout(context);
        enableRow.setGravity(Gravity.CENTER_VERTICAL);
        enableRow.setOrientation(LinearLayout.HORIZONTAL);
        TextView enableLabel = text(context, "Включить снег", 17, primary, true);
        enableRow.addView(enableLabel, new LinearLayout.LayoutParams(0, -2, 1f));
        Switch toggle = new Switch(context);
        toggle.setChecked(prefs().getBoolean(ENABLED, false));
        enableRow.addView(toggle, new LinearLayout.LayoutParams(-2, -2));
        content.addView(enableRow, new LinearLayout.LayoutParams(-1, -2));
        content.addView(text(context, "Снег будет отображаться внутри Telegram: в чатах, профилях и настройках.", 13, secondary, false),
                new LinearLayout.LayoutParams(-1, -2));
        toggle.setOnCheckedChangeListener((button, checked) -> {
            prefs().edit().putBoolean(ENABLED, checked).apply();
            PraizgramSnowView.invalidateActive();
        });

        // Independent Sonic-only switch for snow accumulating on chat bubbles.
        LinearLayout messageSnowRow = new LinearLayout(context);
        messageSnowRow.setGravity(Gravity.CENTER_VERTICAL);
        messageSnowRow.setOrientation(LinearLayout.HORIZONTAL);
        TextView messageSnowLabel = text(context, "Снег на сообщениях", 17, primary, true);
        messageSnowRow.addView(messageSnowLabel, new LinearLayout.LayoutParams(0, -2, 1f));
        Switch messageSnowToggle = new Switch(context);
        messageSnowToggle.setChecked(prefs().getBoolean("praizgram_message_snow_enabled", false));
        messageSnowRow.addView(messageSnowToggle, new LinearLayout.LayoutParams(-2, -2));
        content.addView(messageSnowRow, new LinearLayout.LayoutParams(-1, -2));
        messageSnowToggle.setOnCheckedChangeListener((button, checked) -> {
            prefs().edit().putBoolean("praizgram_message_snow_enabled", checked).apply();
            PraizgramSnowView.invalidateActive();
        });
        content.addView(text(context, "Снег накапливается на пузырях сообщений в образце Соника и обычных чатах Telegram. Его можно стряхнуть свайпом.", 13, secondary, false),
                new LinearLayout.LayoutParams(-1, -2));

        addSpace(content, 20);
        content.addView(text(context, "Предпросмотр", 18, primary, true),
                new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 8);
        FrameLayout preview = new FrameLayout(context);
        preview.setClipToOutline(true);
        preview.addView(new PraizgramChatPreviewView(context, this), new FrameLayout.LayoutParams(-1, -1));
        preview.addView(new PraizgramSnowView(context, true), new FrameLayout.LayoutParams(-1, -1));
        content.addView(preview, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(250)));
        addSpace(content, 16);

        content.addView(text(context, "Вид снежинок", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        RadioGroup modeGroup = new RadioGroup(context);
        modeGroup.setOrientation(LinearLayout.HORIZONTAL);
        RadioButton volumetric = new RadioButton(context);
        volumetric.setText("Объёмные");
        RadioButton flat = new RadioButton(context);
        flat.setText("Плоские хлопья");
        volumetric.setId(View.generateViewId());
        flat.setId(View.generateViewId());
        modeGroup.addView(volumetric, new RadioGroup.LayoutParams(0, -2, 1f));
        modeGroup.addView(flat, new RadioGroup.LayoutParams(0, -2, 1f));
        int savedMode = prefs().getInt(SNOW_MODE, 0);
        (savedMode == 0 ? volumetric : flat).setChecked(true);
        modeGroup.setOnCheckedChangeListener((group, checkedId) ->
            prefs().edit().putInt(SNOW_MODE, checkedId == volumetric.getId() ? 0 : 1).apply());
        content.addView(modeGroup, new LinearLayout.LayoutParams(-1, -2));

        content.addView(text(context, "Форма снежинки", 17, primary, true), new LinearLayout.LayoutParams(-1, -2));
        LinearLayout shapeOptions = new LinearLayout(context);
        shapeOptions.setOrientation(LinearLayout.VERTICAL);
        String[] shapeNames = {"Классическая", "Звёздная", "Кристалл", "Дендрит", "Пластинка", "Иглы", "Столбик", "Ажурная"};
        RadioButton[] shapeButtons = new RadioButton[shapeNames.length];
        RadioGroup[] shapeRows = new RadioGroup[4];
        int savedShape = Math.max(0, Math.min(shapeNames.length - 1, prefs().getInt(SNOW_SHAPE, 0)));
        for (int row = 0; row < 4; row++) {
            shapeRows[row] = new RadioGroup(context);
            shapeRows[row].setOrientation(LinearLayout.HORIZONTAL);
            for (int column = 0; column < 2; column++) {
                final int index = row * 2 + column;
                RadioButton option = new RadioButton(context);
                shapeButtons[index] = option;
                option.setText(shapeNames[index]);
                option.setId(View.generateViewId());
                option.setTextColor(primary);
                shapeRows[row].addView(option, new RadioGroup.LayoutParams(0, -2, 1f));
                if (index == savedShape) option.setChecked(true);
            }
            shapeRows[row].setOnCheckedChangeListener((group, checkedId) -> {
                for (int i = 0; i < shapeButtons.length; i++) {
                    if (shapeButtons[i].getId() == checkedId) {
                        for (int j = 0; j < shapeButtons.length; j++) {
                            if (j != i && shapeButtons[j].isChecked()) shapeButtons[j].setChecked(false);
                        }
                        prefs().edit().putInt(SNOW_SHAPE, i).apply();
                        PraizgramSnowView.invalidateActive();
                    }
                }
            });
            shapeOptions.addView(shapeRows[row], new LinearLayout.LayoutParams(-1, -2));
        }
        content.addView(shapeOptions, new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 16);

        TextView intensityTitle = text(context, "Интенсивность снегопада", 17, primary, true);
        content.addView(intensityTitle, new LinearLayout.LayoutParams(-1, -2));
        TextView intensityValue = text(context, "", 13, secondary, false);
        content.addView(intensityValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar intensity = new SeekBar(context);
        intensity.setMax(100);
        int current = Math.max(0, Math.min(100, prefs().getInt(INTENSITY, 55)));
        intensity.setProgress(current);
        content.addView(intensity, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(44)));
        LinearLayout intensityPresets = new LinearLayout(context);
        intensityPresets.setOrientation(LinearLayout.HORIZONTAL);
        String[] presetLabels = {"Слабый", "Средний", "Сильный"};
        int[] presetValues = {20, 55, 90};
        for (int i = 0; i < presetValues.length; i++) {
            final int preset = presetValues[i];
            TextView presetButton = text(context, presetLabels[i], 14, primary, true);
            presetButton.setGravity(Gravity.CENTER);
            android.graphics.drawable.GradientDrawable presetBackground = new android.graphics.drawable.GradientDrawable();
            presetBackground.setColor(0x1FFFFFFF);
            presetBackground.setCornerRadius(AndroidUtilities.dp(12));
            presetButton.setBackground(presetBackground);
            presetButton.setOnClickListener(v -> intensity.setProgress(preset));
            LinearLayout.LayoutParams presetParams = new LinearLayout.LayoutParams(0, AndroidUtilities.dp(36), 1f);
            presetParams.setMargins(AndroidUtilities.dp(3), 0, AndroidUtilities.dp(3), 0);
            intensityPresets.addView(presetButton, presetParams);
        }
        content.addView(intensityPresets, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(40)));
        Runnable updateLabel = () -> {
            int value = intensity.getProgress();
            String label = value < 30 ? "Слабый" : value < 70 ? "Средний" : "Сильный";
            intensityValue.setText(label + " · " + value + "%");
        };
        updateLabel.run();
        intensity.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override
            public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                prefs().edit().putInt(INTENSITY, progress).apply();
                updateLabel.run();
                PraizgramSnowView.invalidateActive();
            }
            @Override public void onStartTrackingTouch(SeekBar seekBar) { }
            @Override public void onStopTrackingTouch(SeekBar seekBar) { }
        });

        addSpace(content, 14);
        content.addView(text(context, "Настройки сохраняются автоматически. Эффект не использует системное наложение и не появляется в других приложениях.", 13, secondary, false),
                new LinearLayout.LayoutParams(-1, -2));

        fragmentView = root;
        return fragmentView;
    }
}
'''
(root / "PraizgramSettingsActivity.java").write_text(settings_activity, encoding="utf-8")
print("PRAIZGRAM_SNOW_IN_APP_INTEGRATION_APPLIED")
