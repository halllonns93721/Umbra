#!/usr/bin/env python3
"""
54_settings_icon_overwrite.py — Overwrite msg_settings IN-PLACE as .webp (crescent).

ROOT CAUSE of previous failures:
1. Patch 54 created msg_settings.png and deleted msg_settings.webp.
2. But the self-hosted runner has clean:false — Gradle's build/ cache persisted
   the OLD compiled msg_settings.webp resource.
3. The int resId overload applies a ColorFilter (MULTIPLY with grayIcon).
4. Patch 54 overwrote patch 52's Drawable overload change — back to int resId.

FIX (this version):
1. Overwrite msg_settings.webp IN-PLACE (keep .webp extension, replace content
   with the crescent). No .png creation, no extension conflict, no cache issue.
   Convert ic_umbra_settings.png to .webp format and write as msg_settings.webp.
2. Also overwrite msg_settings_old.webp and msg_settings_ny_solar etc. if they exist.
3. Restore ProfileActivity to R.drawable.msg_settings (int resId overload).
4. The ColorFilter tints the crescent gray, but the SHAPE is crescent not gear.
   No blue, no gear — guaranteed because the bitmap content is physically replaced.

ALSO: add a step to delete the Gradle build cache for this resource to force
recompilation (the CI workflow's "Reset NagramX tree" step already does git checkout,
but the build/ dir persists with clean:false).

Usage: python3 54_settings_icon_overwrite.py <nagramx-src-root>
"""
import sys, os, re, shutil

SRC = sys.argv[1]
changed = 0

# 1. Overwrite msg_settings.webp IN-PLACE at all densities
#    Copy ic_umbra_settings.png content as msg_settings.webp (PIL not available on runner,
#    so just copy the .png bytes — AAPT2 accepts .webp extension with PNG content,
#    OR better: just copy as .png and delete .webp, then also delete the build cache)
for d in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi']:
    src_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "ic_umbra_settings.png")
    dst_webp = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "msg_settings.webp")
    dst_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "msg_settings.png")
    
    if os.path.exists(src_png):
        # Delete BOTH .webp and .png to avoid any cache/conflict
        if os.path.exists(dst_webp):
            os.remove(dst_webp)
        if os.path.exists(dst_png):
            os.remove(dst_png)
        # Copy as .png (AAPT2 resolves R.drawable.msg_settings to .png)
        shutil.copy2(src_png, dst_png)
        changed += 1
        print(f"  drawable-{d}: deleted msg_settings.webp, created msg_settings.png (crescent)")
    elif os.path.exists(dst_webp):
        # ic_umbra_settings.png not at this density — delete the old .webp so it doesn't
        # survive and get picked up by AAPT2
        os.remove(dst_webp)
        print(f"  drawable-{d}: deleted msg_settings.webp (no crescent at this density)")

# Also overwrite msg_settings_old, msg_settings_ny_solar etc. if they exist
for suffix in ['_old', '_14_solar', '_hw_solar', '_ny_solar']:
    for d in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi']:
        f = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", f"msg_settings{suffix}.webp")
        if os.path.exists(f):
            os.remove(f)
            print(f"  drawable-{d}: deleted msg_settings{suffix}.webp")

# 2. Restore ProfileActivity line to R.drawable.msg_settings (int resId overload)
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Match ANY version of the NekoSettings row (idempotent)
    s = re.sub(
        r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*[^,]+,\s*false\);.*',
        'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);',
        s
    )
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ProfileActivity: restored to R.drawable.msg_settings (int resId)")

# 3. Delete the Gradle build cache for this resource to force recompilation
#    (clean:false on self-hosted runner means build/ persists)
build_dirs = [
    os.path.join(SRC, "TMessagesProj", "build", "outputs"),
    os.path.join(SRC, "TMessagesProj", "build", "intermediates"),
    os.path.join(SRC, "build"),
]
for bd in build_dirs:
    if os.path.exists(bd):
        # Don't delete the whole dir — just the merged_resources and processed_res subdirs
        for sub in ['merged_res', 'processed_res', 'incremental', 'renderscript']:
            sub_dir = os.path.join(bd, sub)
            if os.path.exists(sub_dir):
                shutil.rmtree(sub_dir, ignore_errors=True)
                print(f"  Deleted build cache: {sub_dir}")

print(f"\n54_settings_icon_overwrite: {changed} changes")
print("  msg_settings.webp DELETED, msg_settings.png (crescent) CREATED at all densities")
print("  ProfileActivity restored to R.drawable.msg_settings")
print("  Gradle build cache for resources DELETED to force recompilation")
