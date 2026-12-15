#!/usr/bin/env python3
"""Bind the Praizgram settings preview to the same live effect preferences as Telegram chats."""
from pathlib import Path

ui = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
snow_path = ui / "Components/PraizgramSnowView.java"
snow = snow_path.read_text(encoding="utf-8")

# The settings preview is a real Telegram chat, so keep its overlay addressable
# and invalidate its ChatMessageCells whenever any shared effect control changes.
field = "    private static PraizgramSnowView activeView;"
if field not in snow:
    raise SystemExit("Praizgram active overlay field missing")
if "private static PraizgramSnowView activePreviewView;" not in snow:
    snow = snow.replace(field, field + "\n    private static PraizgramSnowView activePreviewView;", 1)

ctor_anchor = "        if (!preview) activeView = this;"
if ctor_anchor not in snow:
    raise SystemExit("Praizgram overlay constructor anchor missing")
if "if (preview) activePreviewView = this;" not in snow:
    snow = snow.replace(ctor_anchor, ctor_anchor + "\n        if (preview) activePreviewView = this;", 1)

# A preview must obey the actual snow switch; it must not force snow on just
# because it is displayed in the settings page.
old_enabled = "        return preview || prefs().getBoolean(ENABLED, false);"
if old_enabled not in snow:
    raise SystemExit("Praizgram preview snow gate anchor missing")
snow = snow.replace(old_enabled, "        return prefs().getBoolean(ENABLED, false);", 1)

# Replace the invalidation method as a whole, preserving one source of truth
# for both the live app overlay and the settings preview.
start = snow.find("    public static void invalidateActive() {")
end = snow.find("    private SharedPreferences prefs()", start)
if start < 0 or end < 0:
    raise SystemExit("Praizgram invalidation method boundaries missing")
method = """    public static void invalidateActive() {
        invalidateView(activeView);
        invalidateView(activePreviewView);
    }

    private static void invalidateView(PraizgramSnowView view) {
        if (view == null || view.getWindowVisibility() != VISIBLE) return;
        view.postInvalidateDelayed(33);
        View root = view.getRootView();
        if (root != null) root.postInvalidateOnAnimation();
        for (int i = 0; i < view.cachedMessageCells.size(); i++) {
            View cell = view.cachedMessageCells.get(i);
            if (cell != null) cell.postInvalidateOnAnimation();
        }
    }

"""
snow = snow[:start] + method + snow[end:]

# Release the preview reference when its settings screen is destroyed.
detach_anchor = """        if (activeView == this) activeView = null;"""
if detach_anchor in snow and "if (activePreviewView == this) activePreviewView = null;" not in snow:
    snow = snow.replace(detach_anchor, detach_anchor + "\n        if (activePreviewView == this) activePreviewView = null;", 1)

snow_path.write_text(snow, encoding="utf-8")
print("PRAIZGRAM_LIVE_PREVIEW_EFFECT_BINDING_APPLIED")
