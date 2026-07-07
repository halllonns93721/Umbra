#!/usr/bin/env python3
"""
Generate Umbra icon assets from the 6 reference images.
Outputs to patches/rebrand/icons/ with a directory structure matching Android res/.

Reference images are 1024x1024 RGB. We produce:
  - Legacy launcher PNGs (ic_launcher_umbra{,_round}) at mdpi..xxxhdpi
  - Adaptive foreground PNGs (ic_launcher_umbra_foreground) at mdpi..xxxhdpi
  - Same for 5 alternates (hidden_u, total_eclipse, neon_ring, crescent_overlap, detailed_eclipse)
  - Monochrome notification glyph (umbra_notification) at mdpi..xxhdpi
  - Play Store icon (icon_umbra_512.png)

Run locally (has Pillow). Output is committed to the repo for CI to copy.
"""
import os, math
from PIL import Image, ImageDraw, ImageFilter

UPLOAD = "/home/z/my-project/upload"
OUT = os.path.join(os.path.dirname(__file__), "icons")

# (ref_filename, slug) — slug becomes the resource name suffix
ICONS = [
    ("Основная — 3D Glassmorphism Eclipse.png", "umbra"),           # MAIN default
    ("Hidden U.png",                "umbra_hidden_u"),
    ("Total Eclipse.png",           "umbra_total_eclipse"),
    ("Neon Ring.png",               "umbra_neon_ring"),
    ("Crescent Overlap.png",        "umbra_crescent_overlap"),
    ("Detailed Eclipse.png",        "umbra_detailed_eclipse"),
]

# Android launcher icon densities (legacy): dp -> px at each density
LEGACY = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
# Adaptive foreground: 108dp at each density
FOREGROUND = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
# Notification: 24dp
NOTIF = {"mdpi": 24, "hdpi": 36, "xhdpi": 48, "xxhdpi": 72}

BRAND_BG = (0x0E, 0x0E, 0x12, 0xFF)  # #0E0E12 dark graphite

def load_ref(fname):
    path = os.path.join(UPLOAD, fname)
    img = Image.open(path).convert("RGBA")
    return img

def resize_cover(img, size):
    """Resize to cover `size`x`size` and center-crop."""
    w, h = img.size
    scale = max(size / w, size / h)
    nw, nh = int(w * scale + 0.5), int(h * scale + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - size) // 2
    top = (nh - size) // 2
    return img.crop((left, top, left + size, top + size))

def make_round_mask(size):
    """Circular mask for round icon variant."""
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    return mask

def apply_round(img, size):
    """Apply circular mask to image."""
    masked = img.copy()
    masked.putalpha(make_round_mask(size))
    return masked

def make_foreground(img, canvas_size):
    """
    Adaptive icon foreground: image centered in canvas_size with ~66% safe zone.
    The image content occupies the center ~66% of the 108dp canvas.
    """
    safe = int(canvas_size * 0.66 + 0.5)
    fg = resize_cover(img, safe)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    offset = (canvas_size - safe) // 2
    canvas.paste(fg, (offset, offset), fg)
    return canvas

def generate_launcher_icons(img, slug):
    """Generate legacy + round + foreground + adaptive XML for one icon."""
    for density, size in LEGACY.items():
        d = os.path.join(OUT, f"mipmap-{density}")
        os.makedirs(d, exist_ok=True)
        # Legacy square
        resize_cover(img, size).save(os.path.join(d, f"ic_launcher_{slug}.png"))
        # Round
        apply_round(resize_cover(img, size), size).save(os.path.join(d, f"ic_launcher_{slug}_round.png"))
    # Foregrounds
    for density, size in FOREGROUND.items():
        d = os.path.join(OUT, f"mipmap-{density}")
        os.makedirs(d, exist_ok=True)
        make_foreground(img, size).save(os.path.join(d, f"ic_launcher_{slug}_foreground.png"))

def generate_adaptive_xml(slug):
    """Generate mipmap-anydpi-v26/ic_launcher_{slug}.xml + _round.xml."""
    d = os.path.join(OUT, "mipmap-anydpi-v26")
    os.makedirs(d, exist_ok=True)
    body = f'''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_umbra_background" />
    <foreground android:drawable="@mipmap/ic_launcher_{slug}_foreground" />
</adaptive-icon>
'''
    open(os.path.join(d, f"ic_launcher_{slug}.xml"), "w").write(body)
    open(os.path.join(d, f"ic_launcher_{slug}_round.xml"), "w").write(body)

def generate_notification_glyph():
    """
    White crescent silhouette for the status-bar notification icon.
    Android notification small icons MUST be white/transparent (system tints them).
    We draw a crescent: a filled circle with a smaller circle subtracted from
    the upper-left, leaving a crescent along the bottom-right edge — matching
    the Umbra 'eclipse' brand mark.
    """
    for density, size in NOTIF.items():
        d = os.path.join(OUT, f"drawable-{density}")
        os.makedirs(d, exist_ok=True)
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        cx, cy = size / 2, size / 2
        R = size * 0.42
        # Main filled circle
        draw.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(255, 255, 255, 255))
        # Subtract (cut) a circle offset upper-left to leave bottom-right crescent
        R2 = R * 0.82
        ox, oy = -R * 0.28, -R * 0.28
        draw.ellipse((cx - R2 + ox, cy - R2 + oy, cx + R2 + ox, cy + R2 + oy),
                     fill=(0, 0, 0, 0))
        img.save(os.path.join(d, "umbra_notification.png"))

def generate_playstore_icon(img):
    """512x512 Play Store icon."""
    d = os.path.join(OUT, "playstore")
    os.makedirs(d, exist_ok=True)
    resize_cover(img, 512).save(os.path.join(d, "icon_umbra_512.png"))

def generate_colors_xml():
    """colors.xml with the icon background color."""
    d = os.path.join(OUT, "values")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "umbra_colors.xml"), "w").write(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<resources>\n'
        '    <color name="ic_launcher_umbra_background">#0E0E12</color>\n'
        '    <color name="umbra_accent">#7A5CFF</color>\n'
        '    <color name="umbra_accent_highlight">#B9A7FF</color>\n'
        '    <color name="umbra_dark_bg">#0E0E12</color>\n'
        '</resources>\n'
    )

def main():
    os.makedirs(OUT, exist_ok=True)
    print("Generating Umbra icon assets...")
    for fname, slug in ICONS:
        print(f"  {slug} <- {fname}")
        img = load_ref(fname)
        generate_launcher_icons(img, slug)
        generate_adaptive_xml(slug)
        if slug == "umbra":
            generate_playstore_icon(img)
    generate_notification_glyph()
    generate_colors_xml()
    # Count output files
    count = sum(len(files) for _, _, files in os.walk(OUT))
    print(f"\nDone. {count} files generated under {OUT}/")
    # Print tree
    for root, dirs, files in sorted(os.walk(OUT)):
        rel = os.path.relpath(root, OUT)
        if files:
            print(f"  {rel}/: {len(files)} files")
            for f in sorted(files)[:4]:
                print(f"    {f}")
            if len(files) > 4:
                print(f"    ... ({len(files) - 4} more)")

if __name__ == "__main__":
    main()
