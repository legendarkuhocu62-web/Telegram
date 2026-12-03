from pathlib import Path
import re

p = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java")
s = p.read_text()

old_decl = "public static class AvatarImageView extends BackupImageView implements SizeNotifierFrameLayout.IViewWithInvalidateCallback"
new_decl = old_decl + ", org.telegram.ui.Stories.ProfileStoriesView.AvatarProvider"
if new_decl not in s:
    if s.count(old_decl) != 1:
        raise SystemExit("Не найдено ровно одно объявление AvatarImageView; файл не изменён.")
    s = s.replace(old_decl, new_decl, 1)

methods = """        @Override
        public boolean isAvatarVisible() { return drawAvatar; }
        @Override
        public void setAvatarVisible(boolean visible) { drawAvatar = visible; }
        @Override
        public void setAvatarBounceScale(float scale) { bounceScale = scale; invalidate(); }
        @Override
        public void invalidateAvatar() { invalidate(); }
        @Override
        public View getAvatarView() { return this; }
"""
if "public boolean isAvatarVisible()" not in s:
    anchor = "            this.blurEnabled = true; // actionsSize > 0;"
    if s.count(anchor) != 1:
        raise SystemExit("Не найден единственный якорь createBlurEffect; файл не изменён.")
    s = s.replace(anchor, anchor + "\n\n" + methods, 1)

if "ProfileStoriesView.AvatarProvider" not in s or "public boolean isAvatarVisible()" not in s:
    raise SystemExit("Проверка совместимости AvatarProvider не пройдена.")
p.write_text(s)
print("PROFILE_ACTIVITY_AVATAR_PROVIDER_COMPAT_OK")
