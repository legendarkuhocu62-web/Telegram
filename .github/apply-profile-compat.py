from pathlib import Path
import re

root = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui")
source_path = root / "ProfileActivity.java"
target_path = root / "ProfileActivity2.java"
birthday_path = root / "ProfileBirthdayEffect.java"

if not source_path.exists() or not birthday_path.exists():
    raise SystemExit("Required ordinary profile sources are missing.")

source = source_path.read_text(encoding="utf-8")
profile2_source = re.sub(r"\bProfileActivity\b", "ProfileActivity2", source)

factory_methods = """
    public static BaseFragment createIfEnabled(Bundle args) {
        if (MessagesController.getGlobalMainSettings().getBoolean("profile_v2_enabled", false)) {
            return new ProfileActivity2(args);
        }
        return new ProfileActivity(args);
    }

    public static BaseFragment createIfEnabled(Bundle args, SharedMediaLayout.SharedMediaPreloader preloader) {
        if (MessagesController.getGlobalMainSettings().getBoolean("profile_v2_enabled", false)) {
            return new ProfileActivity2(args, preloader);
        }
        return new ProfileActivity(args, preloader);
    }

    public static BaseFragment createIfEnabled(long dialogId) {
        if (MessagesController.getGlobalMainSettings().getBoolean("profile_v2_enabled", false)) {
            return ProfileActivity2.of(dialogId);
        }
        return ProfileActivity.of(dialogId);
    }

    public static long getDialogId(BaseFragment fragment) {
        if (fragment instanceof ProfileActivity2) return ((ProfileActivity2) fragment).getDialogId();
        if (fragment instanceof ProfileActivity) return ((ProfileActivity) fragment).getDialogId();
        return 0L;
    }

    public static SharedMediaLayout getSharedMediaLayout(BaseFragment fragment) {
        if (fragment instanceof ProfileActivity2) return ((ProfileActivity2) fragment).sharedMediaLayout;
        if (fragment instanceof ProfileActivity) return ((ProfileActivity) fragment).sharedMediaLayout;
        return null;
    }

    public static void scrollToSharedMedia(BaseFragment fragment) {
        if (fragment instanceof ProfileActivity2) ((ProfileActivity2) fragment).scrollToSharedMedia();
        else if (fragment instanceof ProfileActivity) ((ProfileActivity) fragment).scrollToSharedMedia();
    }

    public static void setPlayProfileAnimation(BaseFragment fragment, int type) {
        if (fragment instanceof ProfileActivity2) ((ProfileActivity2) fragment).setPlayProfileAnimation(type);
        else if (fragment instanceof ProfileActivity) ((ProfileActivity) fragment).setPlayProfileAnimation(type);
    }

    public static void setChatInfo(BaseFragment fragment, TLRPC.ChatFull value) {
        if (fragment instanceof ProfileActivity2) ((ProfileActivity2) fragment).setChatInfo(value);
        else if (fragment instanceof ProfileActivity) ((ProfileActivity) fragment).setChatInfo(value);
    }

    public static void setUserInfo(BaseFragment fragment, TLRPC.UserFull value,
            ProfileChannelCell.ChannelMessageFetcher channelMessageFetcher,
            ProfileBirthdayEffect.BirthdayEffectFetcher birthdayAssetsFetcher) {
        if (fragment instanceof ProfileActivity2) ((ProfileActivity2) fragment).setUserInfo(value, channelMessageFetcher, birthdayAssetsFetcher);
        else if (fragment instanceof ProfileActivity) ((ProfileActivity) fragment).setUserInfo(value, channelMessageFetcher, birthdayAssetsFetcher);
    }

"""
profile2_source = profile2_source.replace(
    "    public static ProfileActivity2 of(long dialogId) {",
    factory_methods + "    public static ProfileActivity2 of(long dialogId) {",
    1
)

# Reuse the original avatar widget as a base type so existing gallery, story,
# and blur components can accept the V2 avatar without changing their behavior.
old_avatar_decl = "public static class AvatarImageView extends BackupImageView implements SizeNotifierFrameLayout.IViewWithInvalidateCallback {"
new_avatar_decl = "public static class AvatarImageView extends ProfileActivity.AvatarImageView {"
if old_avatar_decl not in profile2_source:
    raise SystemExit("Profile V2 avatar class declaration was not found.")
profile2_source = profile2_source.replace(old_avatar_decl, new_avatar_decl, 1)

old_birthday_call = "birthdayEffect = new ProfileBirthdayEffect(this, birthdayFetcher);"
new_birthday_call = "birthdayEffect = new ProfileBirthdayEffect(this, getListView(), birthdayRow, getCurrentAccount(), getDialogId(), birthdayFetcher);"
if old_birthday_call not in profile2_source:
    raise SystemExit("Profile V2 birthday effect call was not found.")
profile2_source = profile2_source.replace(old_birthday_call, new_birthday_call, 1)

if "public class ProfileActivity2 extends BaseFragment implements" not in profile2_source:
    raise SystemExit("Standalone ProfileActivity2 class declaration was not generated.")
if "public ProfileActivity2(Bundle args)" not in profile2_source:
    raise SystemExit("Standalone ProfileActivity2 constructor was not generated.")
if "ProfileActivity2.this" not in profile2_source:
    raise SystemExit("Inner callbacks were not rebound to ProfileActivity2.")
if "NotificationCenter.closeProfileActivity" not in profile2_source:
    raise SystemExit("NotificationCenter close-profile event was unexpectedly changed.")

target_path.write_text(profile2_source, encoding="utf-8")


# Route direct profile navigation through the V2 factory when the debug switch
# is enabled. Calls that require a concrete ProfileActivity variable or create
# an anonymous subclass are left unchanged and continue using the ordinary UI.
source_root = root.parent

# Route the main profile tab through Profile V2 without relying on fragile
# unified-diff line numbers; this anchor is stable across the pinned source.
main_tabs_path = root / "MainTabsActivity.java"
main_tabs = main_tabs_path.read_text(encoding="utf-8")
main_tabs_anchor = """args.putBoolean("hasMainTabs", true);
            return new ProfileActivity(args);"""
main_tabs_replacement = """args.putBoolean("hasMainTabs", true);
            if (MessagesController.getGlobalMainSettings().getBoolean("profile_v2_enabled", false)) {
                return new ProfileActivity2(args);
            }
            return new ProfileActivity(args);"""
if main_tabs_anchor not in main_tabs:
    raise SystemExit("MainTabsActivity profile-tab insertion anchor was not found.")
main_tabs = main_tabs.replace(main_tabs_anchor, main_tabs_replacement, 1)
main_tabs_path.write_text(main_tabs, encoding="utf-8")

# Add the Profile V2 debug toggle with source anchors instead of a line-number
# dependent unified-diff hunk. Use a fully-qualified preference type so no
# import ordering or existing import is assumed.
debug_settings_path = root / "DebugSettingsActivity.java"
debug_settings = debug_settings_path.read_text(encoding="utf-8")

debug_id_anchor = "    private static final int ID_GROUP_CALL_ENGINE = 48;\n"
debug_id_replacement = debug_id_anchor + "    private static final int ID_PROFILE_V2 = 49;\n"
if "private static final int ID_PROFILE_V2 = 49;" not in debug_settings:
    if debug_id_anchor not in debug_settings:
        raise SystemExit("DebugSettingsActivity ID insertion anchor was not found.")
    debug_settings = debug_settings.replace(debug_id_anchor, debug_id_replacement, 1)

debug_rows_anchor = '        items.add(UItem.asHeader("Interface"));\n'
debug_rows_replacement = debug_rows_anchor + """        items.add(UItem.asCheck(ID_PROFILE_V2, "Profile V2").setChecked(
            MessagesController.getGlobalMainSettings().getBoolean("profile_v2_enabled", false)
        ));
"""
if 'UItem.asCheck(ID_PROFILE_V2, "Profile V2")' not in debug_settings:
    if debug_rows_anchor not in debug_settings:
        raise SystemExit("DebugSettingsActivity Interface rows anchor was not found.")
    debug_settings = debug_settings.replace(debug_rows_anchor, debug_rows_replacement, 1)

debug_click_anchor = "        switch (item.id) {\n"
debug_click_replacement = debug_click_anchor + """            case ID_PROFILE_V2: {
                android.content.SharedPreferences prefs = MessagesController.getGlobalMainSettings();
                boolean enabled = !prefs.getBoolean("profile_v2_enabled", false);
                prefs.edit().putBoolean("profile_v2_enabled", enabled).apply();
                break;
            }
"""
if "case ID_PROFILE_V2:" not in debug_settings:
    if debug_click_anchor not in debug_settings:
        raise SystemExit("DebugSettingsActivity click-handler anchor was not found.")
    debug_settings = debug_settings.replace(debug_click_anchor, debug_click_replacement, 1)

debug_settings_path.write_text(debug_settings, encoding="utf-8")
print("PROFILE_V2_DEBUG_TOGGLE_INSERTED")

# Keep the pinned-gift limit within the six draggable slots, independent of
# the exact surrounding line numbers in the upstream file.
gifts_limit_path = root / "Stars" / "ProfileGiftsView.java"
gifts_limit = gifts_limit_path.read_text(encoding="utf-8")
gifts_limit_pattern = r"(?m)^(\s*)maxCount = MessagesController\.getInstance\(currentAccount\)\.config\.stargiftsPinnedToTopLimit\.get\(\);$"
gifts_limit, replacements = re.subn(
    gifts_limit_pattern,
    r"\1maxCount = Math.min(6, Math.max(0, MessagesController.getInstance(currentAccount).config.stargiftsPinnedToTopLimit.get()));",
    gifts_limit,
    count=1
)
if replacements != 1:
    raise SystemExit("Profile gifts pinned-limit assignment was not found.")
gifts_limit_path.write_text(gifts_limit, encoding="utf-8")
for java_path in source_root.rglob("*.java"):
    if java_path in (source_path, target_path):
        continue
    text = java_path.read_text(encoding="utf-8")
    updated = text.replace("ProfileActivity.of(", "org.telegram.ui.ProfileActivity2.createIfEnabled(")
    updated = re.sub(
        r"((?:presentFragment|openFragment|showAsSheet|addFragmentToStack)\s*\()\s*new ProfileActivity\(([^()]*)\)(?!\s*\{)",
        r"\1org.telegram.ui.ProfileActivity2.createIfEnabled(\2)",
        updated
    )
    updated = updated.replace(
        "openFragment(new ProfileActivity(userArgs(user)))",
        "openFragment(org.telegram.ui.ProfileActivity2.createIfEnabled(userArgs(user)))"
    )
    updated = re.sub(
        r"(:\s*)new ProfileActivity\(([^()]*)\)(?!\s*\{)",
        r"\1org.telegram.ui.ProfileActivity2.createIfEnabled(\2)",
        updated
    )
    if java_path.name == "ChatAvatarContainer.java":
        updated = updated.replace(
            "final ProfileActivity fragment = new ProfileActivity(args, sharedMediaPreloader);",
            "final org.telegram.ui.ActionBar.BaseFragment fragment = org.telegram.ui.ProfileActivity2.createIfEnabled(args, sharedMediaPreloader);"
        )
        updated = updated.replace("fragment.setUserInfo(", "org.telegram.ui.ProfileActivity2.setUserInfo(fragment, ")
        updated = updated.replace("fragment.setChatInfo(", "org.telegram.ui.ProfileActivity2.setChatInfo(fragment, ")
        updated = updated.replace("fragment.setPlayProfileAnimation(", "org.telegram.ui.ProfileActivity2.setPlayProfileAnimation(fragment, ")

    if java_path.name == "StarsController.java":
        updated = updated.replace(
            "final ProfileActivity profileActivity = new ProfileActivity(args);",
            "final org.telegram.ui.ActionBar.BaseFragment profileActivity = org.telegram.ui.ProfileActivity2.createIfEnabled(args);"
        )
        updated = updated.replace("profileActivity.sharedMediaLayout", "org.telegram.ui.ProfileActivity2.getSharedMediaLayout(profileActivity)")
        updated = updated.replace("profileActivity.scrollToSharedMedia()", "org.telegram.ui.ProfileActivity2.scrollToSharedMedia(profileActivity)")
        updated = updated.replace(
            "fragment instanceof ProfileActivity && ((ProfileActivity) fragment).getDialogId() == dialogId",
            "(fragment instanceof ProfileActivity || fragment instanceof org.telegram.ui.ProfileActivity2) && org.telegram.ui.ProfileActivity2.getDialogId(fragment) == dialogId"
        )
        updated = updated.replace("((ProfileActivity) fragment).sharedMediaLayout", "org.telegram.ui.ProfileActivity2.getSharedMediaLayout(fragment)")
        updated = updated.replace("((ProfileActivity) fragment).scrollToSharedMedia()", "org.telegram.ui.ProfileActivity2.scrollToSharedMedia(fragment)")

    if java_path.name == "MessagesController.java":
        updated = updated.replace(
            "fragment instanceof ProfileActivity) {\n                    peerId = ((ProfileActivity) fragment).getDialogId();",
            "(fragment instanceof ProfileActivity || fragment instanceof org.telegram.ui.ProfileActivity2)) {\n                    peerId = org.telegram.ui.ProfileActivity2.getDialogId(fragment);"
        )

    if updated != text:
        java_path.write_text(updated, encoding="utf-8")

# SharedMediaLayout must initialize the gifts/stories containers for both
# profile implementations. The original gate excluded ProfileActivity2.
shared_media_path = root / "Components" / "SharedMediaLayout.java"
shared_media = shared_media_path.read_text(encoding="utf-8")
old_profile_gate = "} else if (profileActivity instanceof ProfileActivity) {"
new_profile_gate = "} else if (profileActivity instanceof ProfileActivity || profileActivity instanceof ProfileActivity2) {"
if old_profile_gate not in shared_media:
    raise SystemExit("SharedMediaLayout profile container gate was not found.")
shared_media = shared_media.replace(old_profile_gate, new_profile_gate, 1)
old_dialog_cast = "((ProfileActivity) profileActivity).getDialogId()"
new_dialog_getter = "ProfileActivity2.getDialogId(profileActivity)"
if old_dialog_cast not in shared_media:
    raise SystemExit("SharedMediaLayout ProfileActivity dialog-id cast was not found.")
shared_media = shared_media.replace(old_dialog_cast, new_dialog_getter, 1)
shared_media_path.write_text(shared_media, encoding="utf-8")
print("PROFILE_V2_SHARED_MEDIA_GIFTS_CONTAINER_OK")

# Gift position easing was added by the consolidated patch; keep it V2-only.
move_animation_line = "            } else if (gift.moveAnimating) {"
if move_animation_line in gifts_limit:
    gifts_limit = gifts_limit.replace(move_animation_line, "            } else if (profileV2ReorderingEnabled && gift.moveAnimating) {", 1)
    gifts_limit_path.write_text(gifts_limit, encoding="utf-8")

# Enable the already-implemented drag-and-drop gift arrangement only in V2.
gift_view_creation = "giftsView = new ProfileGiftsView(context, currentAccount, getDialogId(), avatarContainer, avatarImage, resourcesProvider);"
if gift_view_creation not in profile2_source:
    raise SystemExit("Profile V2 gifts view creation was not found.")
profile2_source = profile2_source.replace(
    gift_view_creation,
    gift_view_creation + "\n        giftsView.setProfileV2ReorderingEnabled(true);",
    1
)
target_path.write_text(profile2_source, encoding="utf-8")
print("PROFILE_V2_GIFT_DRAG_REORDER_ENABLED")

# Generalize the birthday-effect view's data inputs while retaining the old
# constructor for the untouched ordinary ProfileActivity.
birthday = birthday_path.read_text(encoding="utf-8")
birthday = birthday.replace(
    "    private final ProfileActivity profileActivity;\n",
    "    private final RecyclerListView profileListView;\n    private final int birthdayRow;\n",
    1
)
old_constructor = """    public ProfileBirthdayEffect(ProfileActivity profileActivity, BirthdayEffectFetcher fetcher) {
        super(profileActivity.getContext());

        this.currentAccount = profileActivity.getCurrentAccount();
        this.dialogId = profileActivity.getDialogId();
        this.profileActivity = profileActivity;
        this.fetcher = fetcher;
    }
"""
new_constructor = """    public ProfileBirthdayEffect(ProfileActivity profileActivity, BirthdayEffectFetcher fetcher) {
        this(profileActivity, profileActivity.getListView(), profileActivity.birthdayRow,
                profileActivity.getCurrentAccount(), profileActivity.getDialogId(), fetcher);
    }

    public ProfileBirthdayEffect(BaseFragment profileFragment, RecyclerListView listView, int birthdayRow,
                                 int currentAccount, long dialogId, BirthdayEffectFetcher fetcher) {
        super(profileFragment.getContext());

        this.currentAccount = currentAccount;
        this.dialogId = dialogId;
        this.profileListView = listView;
        this.birthdayRow = birthdayRow;
        this.fetcher = fetcher;
    }
"""
if old_constructor not in birthday:
    raise SystemExit("ProfileBirthdayEffect constructor block did not match pinned source.")
birthday = birthday.replace(old_constructor, new_constructor, 1)
birthday = birthday.replace(
    "        RecyclerListView listView = profileActivity.getListView();\n        final int position = profileActivity.birthdayRow;\n",
    "        RecyclerListView listView = profileListView;\n        final int position = birthdayRow;\n",
    1
)
if "import org.telegram.ui.ActionBar.BaseFragment;" not in birthday:
    birthday = birthday.replace(
        "import org.telegram.ui.ActionBar.Theme;\n",
        "import org.telegram.ui.ActionBar.BaseFragment;\nimport org.telegram.ui.ActionBar.Theme;\n",
        1
    )
if "this.profileActivity" in birthday or "RecyclerListView listView = profileActivity.getListView()" in birthday:
    raise SystemExit("A stale ProfileActivity field reference remains in ProfileBirthdayEffect.")
birthday_path.write_text(birthday, encoding="utf-8")


# Keep the ordinary profile's gift view unchanged. The reorder behavior is
# enabled only by ProfileActivity2; visual styling and click-outside handling
# stay identical to upstream for ordinary ProfileActivity.
gifts_path = root / "Stars" / "ProfileGiftsView.java"
gifts = gifts_path.read_text(encoding="utf-8")
gifts = gifts.replace("    private final View avatarImage;", "    private final ProfileActivity.AvatarImageView avatarImage;", 1)
gifts = gifts.replace(
    "public ProfileGiftsView(Context context, int currentAccount, long dialogId, @NonNull View avatarContainer, View avatarImage, Theme.ResourcesProvider resourcesProvider)",
    "public ProfileGiftsView(Context context, int currentAccount, long dialogId, @NonNull View avatarContainer, ProfileActivity.AvatarImageView avatarImage, Theme.ResourcesProvider resourcesProvider)",
    1
)
# Restore upstream sizing and glow rendering for the ordinary profile.
gifts = gifts.replace("final float gsz = dp(60);", "final float gsz = dp(45);", 1)
gifts = gifts.replace(
    "gradientPaint.setAlpha(Math.min(255, Math.max(0, (int) (0xFF * alpha * gradientAlpha))));",
    "gradientPaint.setAlpha((int) (0xFF * alpha * gradientAlpha));",
    1
)
gifts = gifts.replace(
    "new RadialGradient(0, 0, dp(22.5f), new int[]{Theme.multAlpha(g.color, 0.85f), Theme.multAlpha(g.color, 0.38f), Theme.multAlpha(g.color, 0.0f)}, new float[]{0, 0.48f, 1}, Shader.TileMode.CLAMP)",
    "new RadialGradient(0, 0, dp(22.5f), new int[]{g.color, Theme.multAlpha(g.color, 0.0f)}, new float[]{0, 1}, Shader.TileMode.CLAMP)",
    1
)
move_start = gifts.index("        } else if (event.getAction() == MotionEvent.ACTION_MOVE)")
move_end = gifts.index("        } else if (event.getAction() == MotionEvent.ACTION_UP)", move_start)
move_block = """        } else if (event.getAction() == MotionEvent.ACTION_MOVE) {
            if (pressedGift != null) {
                if (!profileV2ReorderingEnabled) {
                    final Gift hit = getGiftUnder(x, y);
                    if (pressedGift != hit) {
                        pressedGift.bounce.setPressed(false);
                        pressedGift = null;
                    }
                    return pressedGift != null;
                }
                float dx = x - touchDownX;
                float dy = y - touchDownY;
                if (!draggingGift && dx * dx + dy * dy > dp(8) * dp(8)) {
                    draggingGift = true;
                }
                if (draggingGift) {
                    dragX = x;
                    dragY = y;
                    invalidate();
                }
                return true;
            }
"""
gifts = gifts[:move_start] + move_block + gifts[move_end:]
if "private final View avatarImage" in gifts:
    raise SystemExit("Ordinary gift view compatibility changes were not applied.")
gifts_path.write_text(gifts, encoding="utf-8")

if source_path.read_text(encoding="utf-8") != source:
    raise SystemExit("Ordinary ProfileActivity.java was modified unexpectedly.")

print(f"PROFILE_V2_STANDALONE_COPY_OK: {len(profile2_source.splitlines())} lines")
print("PROFILE_BIRTHDAY_EFFECT_SHARED_INPUTS_OK")
