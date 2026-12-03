from pathlib import Path
import re

source_path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java")
target_path = Path("upstream/TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity2.java")

if not source_path.exists():
    raise SystemExit("Ordinary ProfileActivity.java is missing.")

source = source_path.read_text(encoding="utf-8")

# Build a real independent source copy. Only exact Java identifier references
# are renamed; NotificationCenter.closeProfileActivity remains untouched.
profile2_source = re.sub(r"\\bProfileActivity\\b", "ProfileActivity2", source)

if "public class ProfileActivity2 extends BaseFragment implements" not in profile2_source:
    raise SystemExit("Standalone ProfileActivity2 class declaration was not generated.")
if "public ProfileActivity2(Bundle args)" not in profile2_source:
    raise SystemExit("Standalone ProfileActivity2 constructor was not generated.")
if "ProfileActivity2.this" not in profile2_source:
    raise SystemExit("Inner callbacks were not rebound to ProfileActivity2.")
if "NotificationCenter.closeProfileActivity" not in profile2_source:
    raise SystemExit("NotificationCenter close-profile event was unexpectedly changed.")

target_path.write_text(profile2_source, encoding="utf-8")
print(f"PROFILE_V2_STANDALONE_COPY_OK: {len(profile2_source.splitlines())} lines")

# Guard that the ordinary class was not modified by this script.
if source_path.read_text(encoding="utf-8") != source:
    raise SystemExit("Ordinary ProfileActivity.java was modified unexpectedly.")
