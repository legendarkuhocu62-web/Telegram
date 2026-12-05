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
    private final android.graphics.Path avatarOcclusionPath = new android.graphics.Path();
    private float avatarBaseScaleX = 1f;
    private float avatarBaseScaleY = 1f;
"""
    if field_anchor not in gifts:
        raise SystemExit("ProfileGiftsView active field anchor missing")
    gifts = gifts.replace(field_anchor, fields + field_anchor, 1)

    attach_anchor = "    protected void onAttachedToWindow() {\n        super.onAttachedToWindow();"
    attach_new = attach_anchor + """
        AUDIO_VIEWS.add(new WeakReference<>(this));
        if (avatarContainer != null) {
            avatarBaseScaleX = avatarContainer.getScaleX();
            avatarBaseScaleY = avatarContainer.getScaleY();
        }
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
        if (avatarContainer != null) {
            avatarContainer.setScaleX(avatarBaseScaleX);
            avatarContainer.setScaleY(avatarBaseScaleY);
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
        float targetMotion = profileV2ReorderingEnabled && audioPlaying ? (0.58f + 0.42f * Math.max(0f, Math.min(1f, audioLevel))) : 0f;
        audioMotion += (targetMotion - audioMotion) * Math.min(1f, dt * (targetMotion > audioMotion ? 5.0f : 1.65f));
        if (profileV2ReorderingEnabled) {
            // Keep a barely visible neutral-white halo at rest; music only
            // strengthens the shared avatar/outline pulse.
            float pulseWave = audioPlaying ? (float) (0.5 + 0.5 * Math.sin(now / 1000.0 * 5.2)) : 0f;
            float pulse = audioMotion * (0.65f + 0.35f * pulseWave);
            audioFramePaint.setStyle(Paint.Style.STROKE);
            audioFramePaint.setStrokeWidth(dp(1.2f + pulse * 2.2f));
            audioFramePaint.setColor(0xFFFFFFFF);
            audioFramePaint.setAlpha((int) (17 + 52 * pulse));
            canvas.drawCircle(acx, acy, Math.min(aw, ah) * 0.5f + dp(5 + pulse * 4), audioFramePaint);
            // Pulse the actual avatar container with the same waveform envelope.
            if (avatarContainer != null) {
                float avatarScale = 1f + 0.018f * pulse;
                avatarContainer.setScaleX(avatarBaseScaleX * avatarScale);
                avatarContainer.setScaleY(avatarBaseScaleY * avatarScale);
            }
            postInvalidateOnAnimation();
        } else {
            audioFramePaint.setAlpha(0);
        }
"""
    if draw_anchor not in gifts:
        raise SystemExit("ProfileGiftsView avatar center anchor missing")
    gifts = gifts.replace(draw_anchor, draw_code, 1)

    gift_draw_anchor = "            gift.draw(canvas, gx, gy, scale, 0, alpha, draggingGift && pressedGift == gift ? 1.2f : 1f);"
    gift_draw_new = """            float giftRotate = 0f;
            boolean pickedUp = profileV2ReorderingEnabled && draggingGift && pressedGift == gift;
            float angle = 0f;
            if (profileV2ReorderingEnabled && !pickedUp) {
                // All six gifts share one elliptical orbit and one angular speed.
                // Their only difference is a fixed 60-degree phase offset.
                // The orbit runs continuously and is independent of music playback.
                final float t = now / 1000f;
                final int slot = Math.floorMod(gift.position, 6);
                final float phase = (float) (slot * Math.PI / 3.0);
                final float speed = 0.90f;
                // The six gifts occupy the same full ellipse. Its rear half is
                // clipped by the avatar, leaving the visible lower U-shaped track.
                final float orbitX = Math.max(dp(52f), aw * 0.82f);
                final float orbitY = Math.max(dp(48f), ah * 0.62f);
                angle = t * speed + phase;
                gx = acx + (float) Math.cos(angle) * orbitX;
                gy = acy + (float) Math.sin(angle) * orbitY;
                scale *= 1f + 0.012f * (float) Math.sin(angle * 1.7f);
                giftRotate = 1.5f * (float) Math.sin(angle * 0.7f);
            } else if (pickedUp) {
                gx = dragX;
                gy = dragY;
                scale *= 1.78f;
            }
            if (profileV2ReorderingEnabled && gift.moveAnimating && !pickedUp) {
                float moveProgress = gift.moveAnimation.set(1f);
                if (moveProgress < 0.999f) postInvalidateOnAnimation();
                if (moveProgress >= 0.999f) gift.moveAnimating = false;
            }
            if (pickedUp) {
                // Broad, soft profile-wide pickup light, tinted by this gift.
                audioFramePaint.setStyle(Paint.Style.FILL);
                audioFramePaint.setColor(gift.color);
                audioFramePaint.setAlpha(5);
                canvas.drawCircle(gx, gy, dp(42), audioFramePaint);
            }
            float giftAlpha = alpha;
            if (profileV2ReorderingEnabled && !pickedUp && Math.sin(angle) < 0f) {
                // True silhouette occlusion: rear gifts and their bubbles are
                // clipped out of the avatar circle instead of merely faded.
                canvas.save();
                avatarOcclusionPath.reset();
                avatarOcclusionPath.addCircle(acx, acy, Math.min(aw, ah) * 0.5f, android.graphics.Path.Direction.CW);
                canvas.clipPath(avatarOcclusionPath, android.graphics.Region.Op.DIFFERENCE);
                gift.draw(canvas, gx, gy, scale, giftRotate, giftAlpha, 1f);
                canvas.restore();
            } else {
                gift.draw(canvas, gx, gy, scale, giftRotate, giftAlpha, pickedUp ? 1.72f : 1f);
            }"""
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
print("PROFILE_AUDIO_REACTIVE_GIFTS_AND_WHITE_AVATAR_PULSE_OK")
