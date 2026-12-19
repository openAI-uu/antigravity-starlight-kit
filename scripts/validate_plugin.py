import json
import os
import sys
import xml.etree.ElementTree as ET
from PIL import Image

DEFAULT_INSTALLED = os.path.join(
    os.path.expanduser("~"), ".gemini", "config", "plugins", "antigravity-starlight-theme"
)
LOCAL_BUNDLE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "theme-plugin"))

if len(sys.argv) > 1:
    ROOT = os.path.abspath(sys.argv[1])
elif os.path.isdir(DEFAULT_INSTALLED):
    ROOT = DEFAULT_INSTALLED
else:
    ROOT = LOCAL_BUNDLE

print("Validating theme plugin at:", ROOT)

pj = json.load(open(os.path.join(ROOT, "plugin.json"), encoding="utf-8"))
print("plugin.json OK:", pj["name"], "|", pj.get("displayName", ""), "| v" + pj.get("version", ""))

themes_dir = os.path.join(ROOT, "themes")
theme_files = sorted(f for f in os.listdir(themes_dir) if f.endswith(".json"))
assert theme_files, "No theme JSON files found!"


def hex_to_rgb(h):
    h = h.lstrip("#")[:6]
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def lum(rgb):
    def ch(c):
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def cr(c1, c2):
    l1, l2 = lum(hex_to_rgb(c1)), lum(hex_to_rgb(c2))
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


all_ok = True
for tf in theme_files:
    tp = os.path.join(themes_dir, tf)
    sz = os.path.getsize(tp)
    assert sz <= 64 * 1024, f"{tf} exceeds 64 KiB"
    tj = json.load(open(tp, encoding="utf-8"))
    print(f"\nTheme: {tj['id']} | label: {tj['label']} | mode: {tj['mode']} | {sz} bytes")

    s = tj["seeds"]
    sy = tj.get("syntax", {})
    checks = [
        ("fg on bg", s["foreground"], s["background"], 4.5),
        ("fg on card", s["foreground"], s["card"], 4.5),
        ("primaryFg on primary", s["primaryForeground"], s["primary"], 4.5),
        ("codeFg on bg", s["codeForeground"], s["background"], 3.0),
        ("codeFg on card", s["codeForeground"], s["card"], 3.0),
        ("link on bg", s["link"], s["background"], 3.0),
        ("link on card", s["link"], s["card"], 3.0),
        ("success on card", s["success"], s["card"], 3.0),
        ("warning on card", s["warning"], s["card"], 3.0),
        ("error on card", s["error"], s["card"], 3.0),
        ("comment on bg", sy["comment"], s["background"], 3.0),
        ("comment on card", sy["comment"], s["card"], 3.0),
    ]
    for name, fg, bg, thresh in checks:
        r = cr(fg, bg)
        ok = r >= thresh
        all_ok = all_ok and ok
        print(f"  {name:22s}: {r:5.2f}:1 (>= {thresh}) -> {'PASS' if ok else 'FAIL'}")

    for surface, cfg in tj.get("wallpapers", {}).items():
        ap = os.path.join(ROOT, cfg["src"])
        assert os.path.isfile(ap), f"Missing wallpaper asset: {ap}"
        asz = os.path.getsize(ap)
        ext = os.path.splitext(ap)[1].lower()
        if ext == ".svg":
            ET.parse(ap)
            ok = asz <= 512 * 1024
            all_ok = all_ok and ok
            print(f"  [{surface}] SVG OK | {asz / 1024:.1f} KiB | under_512KiB: {ok}")
        else:
            im = Image.open(ap)
            ok = asz <= 4 * 1024 * 1024
            all_ok = all_ok and ok
            print(
                f"  [{surface}] {im.format} {im.size} | animated={getattr(im, 'is_animated', False)} "
                f"frames={getattr(im, 'n_frames', 1)} | {asz / (1024 * 1024):.2f} MiB | under_4MiB: {ok}"
            )

print("\nALL VALIDATIONS PASSED:", all_ok)
sys.exit(0 if all_ok else 1)
