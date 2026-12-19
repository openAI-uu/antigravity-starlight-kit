import os
import numpy as np
from PIL import Image
from scipy import ndimage

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOURCE_DIR = os.path.join(PROJECT_ROOT, "source-art")
OUT_DIR = os.path.join(PROJECT_ROOT, "desktop-launcher", "assets")
SCRATCH_DIR = os.path.join(PROJECT_ROOT, ".tmp-preview")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SCRATCH_DIR, exist_ok=True)

OPEN_PATH = os.path.join(SOURCE_DIR, "chat-base-open.jpg")
CLOSED_PATH = os.path.join(SOURCE_DIR, "chat-base-closed.jpg")


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def extract_clean_cutout(rgb_u8: np.ndarray):
    rgb = rgb_u8.astype(np.float32) / 255.0
    h, w, _ = rgb.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    sky_sample = rgb[int(h * 0.05) : int(h * 0.85), int(w * 0.02) : int(w * 0.36)]
    sky_med = np.median(sky_sample.reshape(-1, 3), axis=0)

    diff = np.linalg.norm(rgb - sky_med[None, None, :], axis=2)
    maxc = np.max(rgb, axis=2)
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

    # Tight prism optical zone (stops cleanly before her cheek hair on the right & fingers below!)
    prism_zone = (((xn - 0.580) / 0.082) ** 2 + ((yn - 0.398) / 0.118) ** 2) < 1.0
    prism_zone &= (yn < 0.476) & (xn < 0.652)

    # Tight halo optical zone
    th = np.radians(27.0)
    dxh = xn - 0.796
    dyh = yn - 0.126
    uh = dxh * np.cos(th) + dyh * np.sin(th)
    vh = -dxh * np.sin(th) + dyh * np.cos(th)
    halo_zone = ((uh / 0.132) ** 2 + (vh / 0.064) ** 2) < 1.0
    hair_crown_protect = (((xn - 0.755) / 0.095) ** 2 + ((yn - 0.220) / 0.105) ** 2) < 1.0
    halo_zone &= (~hair_crown_protect)

    # Sky candidate calibrated to remove cosmic background & dark sky halo without eating dark navy clothing
    is_bluish_dark = (maxc < 0.35) & ((rgb[..., 2] - rgb[..., 0]) > 0.028) & (lum < 0.215)
    is_sky_candidate = (diff < 0.185) | is_bluish_dark

    # Protect ONLY enclosed interior torso/skirt & face (no hard box on cuff!)
    torso_protect = (xn > 0.665) & (xn < 0.810) & (yn > 0.460) & (yn < 0.995)
    face_protect = (((xn - 0.730) / 0.068) ** 2 + ((yn - 0.340) / 0.095) ** 2) < 1.0

    flood_passable = (is_sky_candidate & (~torso_protect) & (~face_protect)) | prism_zone | halo_zone

    seeds = np.zeros((h, w), dtype=bool)
    seeds[:, : int(w * 0.48)] = flood_passable[:, : int(w * 0.48)]
    seeds[:10, :] = flood_passable[:10, :]
    seeds[:, -8:] = flood_passable[:, -8:]
    seeds[-6:, : int(w * 0.61)] = flood_passable[-6:, : int(w * 0.61)]
    seeds[-6:, int(w * 0.91) :] = flood_passable[-6:, int(w * 0.91) :]
    seeds[prism_zone | halo_zone] = True

    labeled, _ = ndimage.label(flood_passable)
    seed_labels = np.unique(labeled[seeds])
    seed_labels = seed_labels[seed_labels > 0]
    ext_bg = np.isin(labeled, seed_labels)

    # Clean dark sky gaps trapped between outer flowing hair strands on far right & under raised arm
    hair_pockets = is_bluish_dark & (lum < 0.185) & (xn > 0.84) & (yn > 0.35)
    arm_gap = is_bluish_dark & (lum < 0.175) & (xn > 0.56) & (xn < 0.64) & (yn > 0.70)
    ext_bg |= hair_pockets | arm_gap

    fg = ~ext_bg

    # Keep main connected character body & hair strands
    fg_lbl, n_cc = ndimage.label(fg)
    if n_cc > 0:
        sizes = ndimage.sum(fg, fg_lbl, range(1, n_cc + 1))
        keep = np.zeros(n_cc + 1, dtype=bool)
        for idx, sz in enumerate(sizes, start=1):
            if sz > 1200:
                keep[idx] = True
            elif sz > 55:
                ys, xs = np.where(fg_lbl == idx)
                if xs.mean() / w > 0.56 and ys.mean() / h > 0.18:
                    keep[idx] = True
        fg = keep[fg_lbl]

    # Fill tiny enclosed interior clothing/sleeve holes (< 900 px) inside character
    inv_fg = ~fg
    h_lbl, n_h = ndimage.label(inv_fg)
    if n_h > 0:
        h_sz = ndimage.sum(inv_fg, h_lbl, range(1, n_h + 1))
        for idx, sz in enumerate(h_sz, start=1):
            if sz < 650:
                ys, xs = np.where(h_lbl == idx)
                if xs.mean() / w < 0.88 and ys.mean() / h > 0.45:
                    fg[h_lbl == idx] = True

    fg_eroded = ndimage.binary_erosion(fg, iterations=1)
    fg_clean = fg_eroded | (fg & (maxc > 0.44))

    solid_alpha = ndimage.gaussian_filter(fg_clean.astype(np.float32), sigma=0.85)
    solid_alpha = np.clip((solid_alpha - 0.14) / 0.74, 0.0, 1.0)

    # Pure luminous optical alpha for prism + orbital rings + halo
    above_sky = np.maximum(rgb - (sky_med[None, None, :] * 1.12), 0.0)
    opt_strength = np.max(above_sky, axis=2)

    prism_soft = smoothstep(1.15, 0.42, ((xn - 0.580) / 0.082) ** 2 + ((yn - 0.398) / 0.118) ** 2)
    prism_soft *= smoothstep(0.490, 0.464, yn) * smoothstep(0.658, 0.642, xn)
    prism_alpha = np.clip((opt_strength - 0.08) / 0.50, 0.0, 1.0) * prism_soft

    halo_soft = smoothstep(1.15, 0.42, (uh / 0.130) ** 2 + (vh / 0.062) ** 2)
    halo_alpha = np.clip((opt_strength - 0.07) / 0.46, 0.0, 1.0) * halo_soft

    alpha = np.maximum(solid_alpha, np.maximum(prism_alpha, halo_alpha))
    alpha *= smoothstep(0.478, 0.505, xn)
    alpha *= 1.0 - smoothstep(0.75, 0.985, yn)
    alpha *= 1.0 - smoothstep(0.978, 0.999, xn)

    return np.clip(alpha, 0.0, 1.0), (prism_alpha > solid_alpha) | (halo_alpha > solid_alpha), sky_med


def save_cutout(src_path: str, alpha: np.ndarray, optical_mask: np.ndarray, sky_med: np.ndarray, dst_path: str):
    im = Image.open(src_path).convert("RGB")
    arr = np.array(im, dtype=np.float32) / 255.0
    rgb = arr.copy()

    above_sky = np.maximum(arr - sky_med[None, None, :], 0.0)
    safe_a = np.maximum(alpha, 0.12)[..., None]
    pure_glow = np.clip(above_sky / np.power(safe_a, 0.82), 0.0, 1.0)
    rgb[optical_mask] = pure_glow[optical_mask]

    edge = (~optical_mask) & (alpha > 0.02) & (alpha < 0.88)
    rgb[edge] = np.clip((arr[edge] - sky_med * (1.0 - alpha[edge, None]) * 0.82) / np.maximum(alpha[edge, None], 0.25), 0.0, 1.0)

    rgba = np.zeros((arr.shape[0], arr.shape[1], 4), dtype=np.uint8)
    rgba[..., :3] = (rgb * 255.0).astype(np.uint8)
    rgba[..., 3] = (alpha * 255.0).astype(np.uint8)
    Image.fromarray(rgba, mode="RGBA").save(dst_path, format="PNG", optimize=True)
    return rgba


open_im = np.array(Image.open(OPEN_PATH).convert("RGB"))
alpha, opt_mask, sky_med = extract_clean_cutout(open_im)

rgba_open = save_cutout(OPEN_PATH, alpha, opt_mask, sky_med, os.path.join(OUT_DIR, "char-open-cutout.png"))
rgba_closed = save_cutout(CLOSED_PATH, alpha, opt_mask, sky_med, os.path.join(OUT_DIR, "char-closed-cutout.png"))

h, w, _ = rgba_open.shape
crop = rgba_open[:, int(w * 0.46) :, :]
ch, cw, _ = crop.shape
a = crop[..., 3:4].astype(np.float32) / 255.0
fg = crop[..., :3].astype(np.float32)

bg_light = np.zeros((ch, cw, 3), dtype=np.float32)
yy = np.linspace(0, 1, ch)[:, None]
bg_light[..., 0] = 175 + 55 * yy
bg_light[..., 1] = 215 + 30 * yy
bg_light[..., 2] = 245 - 10 * yy
comp_light = np.clip(fg * a + bg_light * (1.0 - a), 0, 255).astype(np.uint8)

bg_dark = np.full((ch, cw, 3), [28, 32, 42], dtype=np.float32)
comp_dark = np.clip(fg * a + bg_dark * (1.0 - a), 0, 255).astype(np.uint8)

qa = np.concatenate([comp_light, comp_dark], axis=1)
qa_path = os.path.join(SCRATCH_DIR, "cutout_qa.jpg")
Image.fromarray(qa).save(qa_path, quality=90)
print("Saved spotless cutout QA preview")
