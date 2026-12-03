from pathlib import Path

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
    class_start = s.find(new_decl)
    if class_start < 0:
        raise SystemExit("Объявление AvatarImageView не найдено.")
    ctor_start = s.find("public AvatarImageView(", class_start)
    if ctor_start < 0:
        raise SystemExit("Конструктор AvatarImageView не найден.")
    brace_start = s.find("{", ctor_start)
    if brace_start < 0:
        raise SystemExit("Начало конструктора не найдено.")
    depth = 0
    ctor_end = -1
    for i in range(brace_start, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                ctor_end = i + 1
                break
    if ctor_end < 0:
        raise SystemExit("Не удалось определить конец конструктора.")
    s = s[:ctor_end] + "\n\n" + methods + s[ctor_end:]

if "ProfileStoriesView.AvatarProvider" not in s or "public boolean isAvatarVisible()" not in s:
    raise SystemExit("Проверка совместимости AvatarProvider не пройдена.")
p.write_text(s)
print("PROFILE_ACTIVITY_AVATAR_PROVIDER_COMPAT_OK")

# ProfileActionsView keeps self-profile actions in a separate list. The normal
# applyVisibleActions path does not rebuild that list for MODE_MY_PROFILE, so
# repeated profile refreshes append the same three buttons again.
actions_path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/Components/ProfileActionsView.java")
actions_source = actions_path.read_text()
guard = "if (mode == MODE_MY_PROFILE) {\n            actions.clear();\n        }"
if guard not in actions_source:
    import re
    pattern = r"(public\s+void\s+beginApplyingActions\s*\(\s*\)\s*\{\s*isApplying\s*=\s*true\s*;\s*)allAvailableActions\.clear\(\s*\);"
    match = re.search(pattern, actions_source)
    if match is None:
        raise SystemExit("Не удалось безопасно исправить beginApplyingActions() в ProfileActionsView.java; файл не изменён.")
    replacement = match.group(1) + "if (mode == MODE_MY_PROFILE) {\n            actions.clear();\n        }\n        allAvailableActions.clear();"
    actions_source = actions_source[:match.start()] + replacement + actions_source[match.end():]
    actions_path.write_text(actions_source)
if guard not in actions_path.read_text():
    raise SystemExit("Проверка очистки self-profile actions не пройдена.")
print("PROFILE_ACTIONS_SELF_LIST_RESET_OK")
