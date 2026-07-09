#!/usr/bin/env python3
"""
41_remove_legacy_icons.py — Remove ALL non-Umbra icons from the icon selector.

The selector shows 6 Umbra icons + 15 legacy NagramX/Telegram icons (flat colored
squares in black frames). This patch removes all 15 legacy entries from the
LauncherIcon enum, keeping ONLY the 6 Umbra entries.

Also removes the legacy activity-alias entries from AndroidManifest.xml so nothing
stale remains.

Usage: python3 41_remove_legacy_icons.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]

# 1. LauncherIconController.java — remove legacy enum entries
lic = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LauncherIconController.java")
if not os.path.exists(lic):
    print("  ERROR: LauncherIconController.java not found")
    sys.exit(1)

s = open(lic, encoding="utf-8").read()
orig = s

# Remove all legacy enum entries (DEFAULT through NOX) — everything after the 6 Umbra entries.
# The enum looks like:
#   UMBRA(...),
#   UMBRA_HIDDEN_U(...),
#   ...
#   UMBRA_DETAILED_ECLIPSE(...),
#   DEFAULT("DefaultIcon", ...),
#   GOOGLE("GoogleIcon", ...),
#   ...
#   NOX("NoxIcon", ...);
#
# We keep the 6 UMBRA entries and remove DEFAULT through NOX.
# Find "DEFAULT(" and remove everything from there to the ";" that ends the last entry.

# Strategy: find the first legacy entry (DEFAULT) and remove everything until the ";" 
# that ends the NOX entry.
legacy_start = s.find('        DEFAULT("DefaultIcon"')
if legacy_start == -1:
    print("  WARNING: DEFAULT entry not found — may already be removed")
else:
    # Find the ";" that ends the enum (after NOX)
    # The last entry ends with ");" (with possible premium flag)
    # Search for the semicolon after the last "NoxIcon" reference
    nox_idx = s.find('NOX("NoxIcon"', legacy_start)
    if nox_idx == -1:
        # Try without NOX (maybe already removed)
        # Find the first ";" after legacy_start
        semicolon_idx = s.find(';', legacy_start)
    else:
        semicolon_idx = s.find(';', nox_idx)
    
    if semicolon_idx != -1:
        # Remove from legacy_start to semicolon_idx (inclusive)
        s = s[:legacy_start] + '        NOX("NoxIcon", R.mipmap.icon_2_background_sa, R.mipmap.icon_foreground_sa, R.string.AppIconNox);' + s[semicolon_idx+1:]
        # Wait, we want to REMOVE all legacy, not keep NOX. Let me redo:
        pass

# Better approach: just rewrite the enum with only the 6 Umbra entries.
# Find the enum block and replace it.
old_enum_start = s.find('    public enum LauncherIcon {')
if old_enum_start != -1:
    # Find the end of the enum (matching closing brace)
    depth = 0
    enum_end = old_enum_start
    for i in range(old_enum_start, len(s)):
        if s[i] == '{':
            depth += 1
        elif s[i] == '}':
            depth -= 1
            if depth == 0:
                enum_end = i + 1
                break
    
    new_enum = '''    public enum LauncherIcon {
        UMBRA("UmbraIcon", R.drawable.ic_launcher_umbra_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbra),
        UMBRA_HIDDEN_U("UmbraIconHiddenU", R.drawable.ic_launcher_umbra_hidden_u_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraHiddenU),
        UMBRA_TOTAL_ECLIPSE("UmbraIconTotalEclipse", R.drawable.ic_launcher_umbra_total_eclipse_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraTotalEclipse),
        UMBRA_NEON_RING("UmbraIconNeonRing", R.drawable.ic_launcher_umbra_neon_ring_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraNeonRing),
        UMBRA_CRESCENT_OVERLAP("UmbraIconCrescentOverlap", R.drawable.ic_launcher_umbra_crescent_overlap_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraCrescentOverlap),
        UMBRA_DETAILED_ECLIPSE("UmbraIconDetailedEclipse", R.drawable.ic_launcher_umbra_detailed_eclipse_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraDetailedEclipse);

        public final String key;
        public final int background;
        public final int foreground;
        public final int title;
        public final boolean premium;

        private ComponentName componentName;

        public ComponentName getComponentName(Context ctx) {
            if (componentName == null) {
                componentName = new ComponentName(ctx.getPackageName(), "org.telegram.messenger." + key);
            }
            return componentName;
        }

        LauncherIcon(String key, int background, int foreground, int title) {
            this(key, background, foreground, title, false);
        }

        LauncherIcon(String key, int background, int foreground, int title, boolean premium) {
            this.key = key;
            this.background = background;
            this.foreground = foreground;
            this.title = title;
            this.premium = premium;
        }

        public boolean isNekoX() {
            return this == UMBRA;
        }
    }'''
    
    s = s[:old_enum_start] + new_enum + s[enum_end:]
    print("  LauncherIconController: enum reduced to 6 Umbra entries only")

if s != orig:
    open(lic, "w", encoding="utf-8").write(s)

# 2. AndroidManifest.xml — remove legacy activity-alias entries
manifest = os.path.join(SRC, "TMessagesProj", "src", "main", "AndroidManifest.xml")
if os.path.exists(manifest):
    s = open(manifest, encoding="utf-8").read()
    orig = s
    
    # Remove all legacy activity-alias entries (DefaultIcon, GoogleIcon, etc.)
    # Keep ONLY UmbraIcon + the 5 UmbraIcon* alternates.
    legacy_names = [
        'DefaultIcon', 'GoogleIcon', 'ColorfulIcon', 'DarkGreenIcon', 'NeonIcon',
        'NielloIcon', 'BlueIcon', 'DarkBlueIcon', 'BlurBlueIcon', 'TelegramIcon',
        'VintageIcon', 'AquaIcon', 'PremiumIcon', 'TurboIcon', 'NoxIcon',
    ]
    
    for name in legacy_names:
        # Remove the entire <activity-alias ... android:name="org.telegram.messenger.NAME" ... </activity-alias> block
        pattern = r'\s*<activity-alias\b[^>]*android:name="org\.telegram\.messenger\.' + name + r'"[^>]*>.*?</activity-alias>'
        s = re.sub(pattern, '', s, flags=re.DOTALL)
    
    if s != orig:
        open(manifest, "w", encoding="utf-8").write(s)
        print("  AndroidManifest.xml: removed 15 legacy activity-alias entries")

print("\n41_remove_legacy_icons: selector now shows ONLY 6 Umbra icons")
