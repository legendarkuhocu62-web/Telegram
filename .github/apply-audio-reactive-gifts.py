from pathlib import Path
import re

root = Path("upstream/TMessagesProj/src/main/java/org/telegram")
gifts_path = root / "ui/Stars/ProfileGiftsView.java"
media_path = root / "messenger/MediaController.java"

gifts = gifts_path.read_text(encoding="utf-8")
media = media_path.read_text(encoding="utf-8")

# Add weakly-held view listeners so profile views receive the same waveform
# already produced by Telegram's audio visualizer, without owning playback.
if "updateAudioVisualizer(boolean playing, float[] values)" not in gifts:
    gifts = gifts.replace(
        "import java.util.List;\n",
        "import java.util.List;\nimport org.telegram.messenger.UserConfig;\nimport java.util.concurrent.CopyOnWriteArrayList;\nimport java.lang.ref.WeakReference;\n",
        1
    )
    anchor = "public class ProfileGiftsView extends View implements NotificationCenter.NotificationCenterDelegate {"
    block = """
    private static final CopyOnWriteArrayList<WeakReference<ProfileGiftsView>> AUDIO_VIEWS = new CopyOnWriteArrayList<>();
    private static volatile float sharedAudioLevel;
    private static volatile boolean sharedAudioPlaying;

    public static boolean hasAudioVisualizerViews() {
        for (WeakReference<ProfileGiftsView> ref : AUDIO_VIEWS) {
            ProfileGiftsView view = ref.get();
            if (view != null && view.isAttachedToWindow()) return true;
            if (view == null) AUDIO_VIEWS.remove(ref);
        }
        return false;
    }

    public static void updateAudioVisualizer(boolean playing, float[] values) {
        float level = 0f;
        if (playing && values != null && values.length > 0) {
            double sum = 0.0;
            for (float value : values) {
                float v = Math.max(0f, Math.min(1f, Math.abs(value)));
                sum += v * v;
            }
            level = (float) Math.sqrt(sum / values.length);
            level = Math.max(0f, Math.min(1f, level * 1.8f));
        }
        sharedAudioPlaying = playing;
        sharedAudioLevel = level;
        AndroidUtilities.runOnUIThread(() -> {
            for (WeakReference<ProfileGiftsView> ref : AUDIO_VIEWS) {
                ProfileGiftsView view = ref.get();
                if (view == null) {
                    AUDIO_VIEWS.remove(ref);
                } else {
                    // Device playback belongs to the signed-in account, not every profile.
                    boolean ownProfile = view.profileV2ReorderingEnabled && view.dialogId == UserConfig.getInstance(view.currentAccount).getClientUserId();
                    view.audioLevel = ownProfile ? sharedAudioLevel : 0f;
                    view.audioPlaying = ownProfile && sharedAudioPlaying;
                    view.invalidate();
                }
            }
        });
    }

"""
    if anchor not in gifts:
        raise SystemExit("ProfileGiftsView class anchor missing")
    gifts = gifts.replace(anchor, anchor + "\n" + block, 1)

    # Per-view animation state and reusable paint.
    field_anchor = "    private boolean active = true;"
    fields = """
    private float audioLevel;
    private boolean audioPlaying;
    private float audioMotion;
    private long lastAudioFrameMs;
    private final Paint audioFramePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
"""
    if field_anchor not in gifts:
        raise SystemExit("ProfileGiftsView active field anchor missing")
    gifts = gifts.replace(field_anchor, fields + field_anchor, 1)

    attach_anchor = "    protected void onAttachedToWindow() {\n        super.onAttachedToWindow();"
    attach_new = attach_anchor + """
        AUDIO_VIEWS.add(new WeakReference<>(this));
        boolean ownProfile = profileV2ReorderingEnabled && dialogId == UserConfig.getInstance(currentAccount).getClientUserId();
        audioLevel = ownProfile ? sharedAudioLevel : 0f;
        audioPlaying = ownProfile && sharedAudioPlaying;
"""
    if attach_anchor not in gifts:
        raise SystemExit("ProfileGiftsView attach anchor missing")
    gifts = gifts.replace(attach_anchor, attach_new, 1)

    detach_anchor = "    protected void onDetachedFromWindow() {\n        super.onDetachedFromWindow();"
    detach_new = detach_anchor + """
        for (WeakReference<ProfileGiftsView> ref : AUDIO_VIEWS) {
            ProfileGiftsView view = ref.get();
            if (view == null || view == this) AUDIO_VIEWS.remove(ref);
        }
"""
    if detach_anchor not in gifts:
        raise SystemExit("ProfileGiftsView detach anchor missing")
    gifts = gifts.replace(detach_anchor, detach_new, 1)

    # Draw a sound-reactive halo around the avatar and rotate the gift artwork
    # by the current waveform level. Touch bounds remain unchanged.
    draw_anchor = "        final float realCY = realY + realH / 2.0f;\n"
    draw_code = draw_anchor + """
        long now = android.os.SystemClock.uptimeMillis();
        float dt = lastAudioFrameMs == 0 ? 0f : Math.min(0.05f, (now - lastAudioFrameMs) / 1000f);
        lastAudioFrameMs = now;
        float targetMotion = profileV2ReorderingEnabled && audioPlaying ? Math.max(0.16f, audioLevel) : 0f;
        audioMotion += (targetMotion - audioMotion) * Math.min(1f, dt * (targetMotion > audioMotion ? 3.8f : 2.2f));
        if (profileV2ReorderingEnabled && audioMotion > 0.005f) {
            float pulse = audioMotion;
            audioFramePaint.setStyle(Paint.Style.STROKE);
            audioFramePaint.setStrokeWidth(dp(2.0f + pulse * 3.0f));
            audioFramePaint.setColor(0xFFB8F4FF);
            audioFramePaint.setAlpha((int) (45 + 125 * pulse));
            canvas.drawCircle(acx, acy, Math.min(aw, ah) * 0.5f + dp(7 + pulse * 10), audioFramePaint);
            postInvalidateOnAnimation();
        } else {
            audioFramePaint.setAlpha(0);
        }
"""
    if draw_anchor not in gifts:
        raise SystemExit("ProfileGiftsView avatar center anchor missing")
    gifts = gifts.replace(draw_anchor, draw_code, 1)

    gift_draw_anchor = "            gift.draw(canvas, gx, gy, scale, 0, alpha, draggingGift && pressedGift == gift ? 1.2f : 1f);"
    gift_draw_new = """            if (profileV2ReorderingEnabled && audioMotion > 0.005f && !(draggingGift && pressedGift == gift)) {
                // Independent, non-circular floating paths. Every gift has its
                // own phase and two incommensurate frequencies, so the orbs
                // drift around the avatar instead of orbiting in a rigid ring.
                final float t = now / 1000f;
                final float phase = (gift.id % 1009) * 0.017f + gift.position * 0.71f;
                final float strength = audioMotion * (0.72f + 0.28f * (float) Math.sin(t * 2.1f + phase));
                gx += dp(25f) * strength * (float) Math.sin(t * 0.83f + phase)
                    + dp(11f) * strength * (float) Math.sin(t * 1.37f + phase * 1.7f);
                gy += dp(22f) * strength * (float) Math.cos(t * 0.69f + phase * 1.13f)
                    + dp(13f) * strength * (float) Math.sin(t * 1.11f + phase * 0.63f);
                scale *= 1f + 0.045f * strength * (float) Math.sin(t * 2.6f + phase);
            }
            gift.draw(canvas, gx, gy, scale, 0, alpha, draggingGift && pressedGift == gift ? 1.2f : 1f);"""
    if gift_draw_anchor not in gifts:
        raise SystemExit("ProfileGiftsView gift draw anchor missing")
    gifts = gifts.replace(gift_draw_anchor, gift_draw_new, 1)
    gifts_path.write_text(gifts, encoding="utf-8")

# Forward actual ExoPlayer visualizer samples into the profile overlay.
if "ProfileGiftsView.updateAudioVisualizer(playing, values);" not in media:
    import_anchor = "import org.telegram.ui.AspectRatioFrameLayout;\n"
    if import_anchor not in media:
        raise SystemExit("MediaController UI import anchor missing")
    media = media.replace(import_anchor, import_anchor + "import org.telegram.ui.Stars.ProfileGiftsView;\n", 1)
    waveform_anchor = "Theme.getCurrentAudiVisualizerDrawable().setWaveform(playing, animate, values);"
    if waveform_anchor not in media:
        raise SystemExit("MediaController audio visualizer callback missing")
    media = media.replace(waveform_anchor, waveform_anchor + "\n                        ProfileGiftsView.updateAudioVisualizer(playing, values);", 1)

    need_update_anchor = "return Theme.getCurrentAudiVisualizerDrawable().getParentView() != null;"
    if need_update_anchor not in media:
        raise SystemExit("MediaController visualizer needUpdate anchor missing")
    media = media.replace(
        need_update_anchor,
        "return Theme.getCurrentAudiVisualizerDrawable().getParentView() != null || ProfileGiftsView.hasAudioVisualizerViews();",
        1
    )

# Stop the profile effects immediately when playback is cleaned up.
stop_anchor = "            playingMessageObject = null;"
if "ProfileGiftsView.updateAudioVisualizer(false, null);" not in media:
    if stop_anchor not in media:
        raise SystemExit("MediaController cleanup stop anchor missing")
    media = media.replace(stop_anchor, stop_anchor + "\n            ProfileGiftsView.updateAudioVisualizer(false, null);", 1)

# Pausing stops the sound response; the next waveform callback resumes it.
pause_anchor = "                isPaused = true;"
if "ProfileGiftsView.updateAudioVisualizer(false, null);" not in media[media.find(pause_anchor):media.find(pause_anchor)+500]:
    if pause_anchor not in media:
        raise SystemExit("MediaController pause anchor missing")
    media = media.replace(pause_anchor, pause_anchor + "\n                ProfileGiftsView.updateAudioVisualizer(false, null);", 1)

media_path.write_text(media, encoding="utf-8")
print("PROFILE_AUDIO_REACTIVE_GIFTS_PATCH_OK")
