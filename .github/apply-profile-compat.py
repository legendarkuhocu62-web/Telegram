from pathlib import Path



# Replace the incomplete Profile V2 implementation with a thin subclass of the
# untouched ordinary ProfileActivity. This gives V2 the complete, maintained
# profile UI and all existing handlers without duplicating 17k lines or editing
# the ordinary class itself.
profile2_path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity2.java")
profile2_source = """package org.telegram.ui;

import android.content.Context;
import android.os.Bundle;
import android.view.View;
import org.telegram.ui.Components.SharedMediaLayout;

/**
 * Profile V2 entry point backed by the complete ordinary Telegram profile.
 * ProfileActivity itself remains unchanged.
 */
public class ProfileActivity2 extends ProfileActivity {

    public ProfileActivity2(Bundle args) {
        this(args, null);
    }

    public ProfileActivity2(Bundle args, SharedMediaLayout.SharedMediaPreloader preloader) {
        super(normalizeArguments(args), preloader);
    }

    public static ProfileActivity2 of(long dialogId) {
        Bundle args = new Bundle();
        if (dialogId >= 0) {
            args.putLong("user_id", dialogId);
        } else {
            args.putLong("chat_id", -dialogId);
        }
        return new ProfileActivity2(args);
    }

    private static Bundle normalizeArguments(Bundle source) {
        Bundle args = source == null ? new Bundle() : new Bundle(source);
        if (!args.containsKey("user_id") && !args.containsKey("chat_id") && args.containsKey("dialog_id")) {
            long dialogId = args.getLong("dialog_id");
            if (dialogId >= 0) {
                args.putLong("user_id", dialogId);
            } else {
                args.putLong("chat_id", -dialogId);
            }
        }
        return args;
    }

    @Override
    public View createView(Context context) {
        View view = super.createView(context);
        if (giftsView != null) {
            giftsView.setProfileV2ReorderingEnabled(true);
        }
        return view;
    }

    public boolean isSelf() {
        return getDialogId() == getUserConfig().getClientUserId();
    }
}
"""
profile2_path.write_text(profile2_source)

# Guard the intended architecture before compiling.
if "extends ProfileActivity" not in profile2_source or "new ProfileActivity2(args)" not in profile2_source:
    raise SystemExit("ProfileActivity2 inheritance wrapper validation failed.")
ordinary_path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java")
if not ordinary_path.exists():
    raise SystemExit("Ordinary ProfileActivity.java is missing.")
print("PROFILE_V2_USES_COMPLETE_ORDINARY_PROFILE_OK")

# Compile verification follows this source update.

# Compile workflow initializes all Gradle submodules referenced by settings.gradle.
