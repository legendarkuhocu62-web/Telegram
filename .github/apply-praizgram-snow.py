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
        f.radius = AndroidUtilities.dp(0.8f + random.nextFloat() * 2.2f);
        f.speed = AndroidUtilities.dp(22 + random.nextFloat() * 58);
        f.drift = AndroidUtilities.dp(-10 + random.nextFloat() * 20);
        f.phase = random.nextFloat() * 6.28f;
        f.alpha = 0.28f + random.nextFloat() * 0.62f;
    }

    private void drawPreviewScene(Canvas canvas) {
        float w = getWidth();
        float h = getHeight();
        previewPaint.setStyle(Paint.Style.FILL);
        previewPaint.setColor(0xFF25334A);
        canvas.drawRect(0, 0, w, h, previewPaint);
        previewPaint.setColor(0xFF344A65);
        canvas.drawCircle(w * 0.82f, h * 0.18f, Math.min(w, h) * 0.28f, previewPaint);
        previewPaint.setColor(0xBFFFFFFF);
        canvas.drawRoundRect(new RectF(w * .04f, h * .12f, w * .67f, h * .23f), AndroidUtilities.dp(12), AndroidUtilities.dp(12), previewPaint);
        canvas.drawRoundRect(new RectF(w * .30f, h * .30f, w * .95f, h * .43f), AndroidUtilities.dp(12), AndroidUtilities.dp(12), previewPaint);
        canvas.drawRoundRect(new RectF(w * .04f, h * .50f, w * .74f, h * .63f), AndroidUtilities.dp(12), AndroidUtilities.dp(12), previewPaint);
        canvas.drawRoundRect(new RectF(w * .36f, h * .70f, w * .95f, h * .83f), AndroidUtilities.dp(12), AndroidUtilities.dp(12), previewPaint);
        previewPaint.setColor(0xFFEAF2FF);
        previewPaint.setTextSize(AndroidUtilities.dp(10));
        canvas.drawText("Предпросмотр чата Praizgram", w * .07f, h * .09f, previewPaint);
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        cachedWidth = 0;
        ensureFlakes();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (preview) drawPreviewScene(canvas);
        if (!enabled()) return;

        ensureFlakes();
        long now = SystemClock.uptimeMillis();
        float dt = lastFrame == 0 ? 0.016f : Math.min(0.05f, (now - lastFrame) / 1000f);
        lastFrame = now;

        int level = intensity();
        int visible = Math.max(8, Math.min(MAX_FLAKES, 8 + level * 14 / 10));
        float width = getWidth();
        float height = getHeight();
        for (int i = 0; i < visible && i < flakes.size(); i++) {
            Flake f = flakes.get(i);
            f.y += f.speed * dt * (0.45f + level / 100f);
            f.x += (f.drift + (float) Math.sin(now / 900f + f.phase) * AndroidUtilities.dp(8)) * dt;
            if (f.y > height + f.radius || f.x < -AndroidUtilities.dp(12) || f.x > width + AndroidUtilities.dp(12)) {
                reset(f, false);
                if (f.x < 0 || f.x > width) f.x = random.nextFloat() * Math.max(1, width);
            }
            paint.setAlpha((int) (255 * f.alpha * (0.45f + level / 180f)));
            canvas.drawCircle(f.x, f.y, f.radius, paint);
            if (f.radius > AndroidUtilities.dp(2.2f)) {
                paint.setAlpha((int) (90 * f.alpha));
                canvas.drawLine(f.x - f.radius, f.y, f.x + f.radius, f.y, paint);
                canvas.drawLine(f.x, f.y - f.radius, f.x, f.y + f.radius, paint);
            }
        }
        postInvalidateOnAnimation();
    }

    @Override
    protected void onWindowVisibilityChanged(int visibility) {
        super.onWindowVisibilityChanged(visibility);
        if (visibility == VISIBLE && enabled()) postInvalidateOnAnimation();
    }
}
'''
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
import org.telegram.ui.Components.PraizgramSnowView;

public class PraizgramSettingsActivity extends BaseFragment {
    private static final String ENABLED = "praizgram_snow_enabled";
    private static final String INTENSITY = "praizgram_snow_intensity";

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
        });

        addSpace(content, 20);
        content.addView(text(context, "Предпросмотр", 18, primary, true),
                new LinearLayout.LayoutParams(-1, -2));
        addSpace(content, 8);
        FrameLayout preview = new FrameLayout(context);
        preview.setClipToOutline(true);
        preview.setBackgroundColor(0xFF25334A);
        preview.addView(new PraizgramSnowView(context, true), new FrameLayout.LayoutParams(-1, AndroidUtilities.dp(210)));
        content.addView(preview, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(210)));
        addSpace(content, 20);

        TextView intensityTitle = text(context, "Интенсивность снегопада", 17, primary, true);
        content.addView(intensityTitle, new LinearLayout.LayoutParams(-1, -2));
        TextView intensityValue = text(context, "", 13, secondary, false);
        content.addView(intensityValue, new LinearLayout.LayoutParams(-1, -2));
        SeekBar intensity = new SeekBar(context);
        intensity.setMax(100);
        int current = Math.max(0, Math.min(100, prefs().getInt(INTENSITY, 55)));
        intensity.setProgress(current);
        content.addView(intensity, new LinearLayout.LayoutParams(-1, AndroidUtilities.dp(44)));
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
