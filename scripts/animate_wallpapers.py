import math
import os
import numpy as np
from PIL import Image

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOURCE_DIR = os.path.join(PROJECT_ROOT, "source-art")
OUT_DIR = os.path.join(PROJECT_ROOT, "theme-plugin", "assets")
os.makedirs(OUT_DIR, exist_ok=True)

HOME_SRC = os.path.join(SOURCE_DIR, "home-base.jpg")
CHAT_SRC = os.path.join(SOURCE_DIR, "chat-base-open.jpg")
LOGO_SRC = os.path.join(SOURCE_DIR, "prism-icon-source.jpg")

BG_COLOR = np.array([11.0, 14.0, 26.0], dtype=np.float32)  # #0b0e1a


def bilinear_sample(img: np.ndarray, map_x: np.ndarray, map_y: np.ndarray) -> np.ndarray:
    """Fast vectorized bilinear sampling for HxWx3 float32 image."""
    h, w, _ = img.shape
    x = np.clip(map_x, 0.0, w - 1.001)
    y = np.clip(map_y, 0.0, h - 1.001)

    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = x0 + 1
    y1 = y0 + 1

    fx = (x - x0)[..., None]
    fy = (y - y0)[..., None]

    Ia = img[y0, x0]
    Ib = img[y0, x1]
    Ic = img[y1, x0]
    Id = img[y1, x1]

    return (
        Ia * (1.0 - fx) * (1.0 - fy)
        + Ib * fx * (1.0 - fy)
        + Ic * (1.0 - fx) * fy
        + Id * fx * fy
    )


def add_glow_dot(canvas: np.ndarray, cx: float, cy: float, radius: float, color: np.ndarray, intensity: float):
    """Add soft radial glowing orb using local ROI for speed."""
    if intensity <= 0.005 or radius <= 0.2:
        return
    h, w, _ = canvas.shape
    r_box = int(math.ceil(radius * 3.5))
    x0 = max(0, int(cx) - r_box)
    x1 = min(w, int(cx) + r_box + 1)
    y0 = max(0, int(cy) - r_box)
    y1 = min(h, int(cy) + r_box + 1)
    if x0 >= x1 or y0 >= y1:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1]
    d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (radius * radius)
    # Soft outer halo + crisp bright inner core
    glow = np.exp(-d2 * 0.55) * 0.45 + np.exp(-d2 * 3.2) * 0.85
    canvas[y0:y1, x0:x1] += glow[..., None] * color[None, None, :] * intensity


def add_four_point_star(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    arm_len: float,
    color: np.ndarray,
    intensity: float,
    angle_rad: float = 0.0,
):
    """Add crisp anime-style 4-point cross-star sparkle."""
    if intensity <= 0.01 or arm_len <= 1.0:
        return
    h, w, _ = canvas.shape
    r_box = int(math.ceil(arm_len * 1.6))
    x0 = max(0, int(cx) - r_box)
    x1 = min(w, int(cx) + r_box + 1)
    y0 = max(0, int(cy) - r_box)
    y1 = min(h, int(cy) + r_box + 1)
    if x0 >= x1 or y0 >= y1:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = xx - cx
    dy = yy - cy
    if angle_rad != 0.0:
        ca, sa = math.cos(angle_rad), math.sin(angle_rad)
        rx = dx * ca - dy * sa
        ry = dx * sa + dy * ca
    else:
        rx, ry = dx, dy

    # Crisp thin spikes along rx and ry + soft core
    thick = max(0.85, arm_len * 0.075)
    spike_h = np.exp(-(ry * ry) / (2.0 * thick * thick)) * np.exp(-np.abs(rx) / (arm_len * 0.48))
    spike_v = np.exp(-(rx * rx) / (2.0 * thick * thick)) * np.exp(-np.abs(ry) / (arm_len * 0.48))
    core = np.exp(-(rx * rx + ry * ry) / (2.0 * (arm_len * 0.16) ** 2))
    halo = np.exp(-(rx * rx + ry * ry) / (2.0 * (arm_len * 0.45) ** 2)) * 0.28

    shape = np.clip(spike_h + spike_v + core * 0.95 + halo, 0.0, 1.8)
    # Center tends toward white, edges toward color
    white = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    core_w = np.clip(core, 0.0, 1.0)[..., None]
    col = color[None, None, :] * (1.0 - 0.65 * core_w) + white[None, None, :] * (0.65 * core_w)
    canvas[y0:y1, x0:x1] += shape[..., None] * col * intensity


def smooth_ellipse_mask(xx, yy, cx, cy, rx, ry, tilt_deg=0.0):
    th = math.radians(tilt_deg)
    ca, sa = math.cos(th), math.sin(th)
    dx = xx - cx
    dy = yy - cy
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    d2 = (u / rx) ** 2 + (v / ry) ** 2
    return np.exp(-d2 * 1.45)


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -20.0, 20.0)))


def render_animated_wallpaper(
    src_path: str,
    out_path: str,
    cfg: dict,
    out_size=(1280, 720),
    num_frames=48,
    frame_duration_ms=65,
    quality=82,
    preview_sheet_path=None,
):
    im = Image.open(src_path).convert("RGB")
    if im.size != out_size:
        im = im.resize(out_size, Image.Resampling.LANCZOS)
    base = np.array(im, dtype=np.float32)
    h, w, _ = base.shape

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h

    # --- Precompute static spatial masks for localized zero-gravity motion ---
    # 1) Prism hover mask (strictly clipped above her palm/fingers!)
    px, py = cfg["prism_center"]
    prism_mask = smooth_ellipse_mask(xn, yn, px, py, cfg["prism_rx"], cfg["prism_ry"])
    prism_mask *= sigmoid((cfg["prism_bottom_clip"] - yn) * 55.0)

    # 2) Halo hover mask (strictly clipped above her hair crown!)
    hx, hy = cfg["halo_center"]
    halo_mask = smooth_ellipse_mask(
        xn, yn, hx, hy, cfg["halo_rx"], cfg["halo_ry"], cfg["halo_tilt"]
    )
    halo_mask *= sigmoid((cfg["halo_bottom_clip"] - yn) * 45.0)
    # Also exclude her face/head center explicitly
    fx, fy = cfg["face_center"]
    head_exclude = 1.0 - smooth_ellipse_mask(xn, yn, fx, fy, 0.085, 0.135)
    halo_mask *= np.clip(head_exclude, 0.0, 1.0)

    # 3) Flowing hair tips mask (zero-gravity gentle undulation)
    hair_mask = np.zeros((h, w), dtype=np.float32)
    for (mx, my, rx, ry, tilt) in cfg["hair_zones"]:
        hair_mask = np.maximum(hair_mask, smooth_ellipse_mask(xn, yn, mx, my, rx, ry, tilt))
    # Keep face rock-steady
    face_protect = 1.0 - smooth_ellipse_mask(xn, yn, fx, fy, 0.11, 0.17)
    hair_mask *= np.clip(face_protect, 0.0, 1.0)

    # 4) Subtle bottom / left atmospheric blend
    if cfg.get("bottom_fade"):
        bf = np.clip((yn - 0.89) / 0.11, 0.0, 1.0) ** 1.6
        base = base * (1.0 - bf[..., None] * 0.72) + BG_COLOR[None, None, :] * (bf[..., None] * 0.72)

    if cfg.get("left_calm_darken"):
        # Gently deepen the left reading area on Chat so text contrast is effortless
        ld = sigmoid((0.46 - xn) * 7.5) * 0.24
        base = base * (1.0 - ld[..., None]) + BG_COLOR[None, None, :] * ld[..., None]

    # 5) Deterministic rising stardust particles (seamless periodic wrap!)
    rng = np.random.default_rng(cfg["seed"])
    n_particles = cfg["n_particles"]
    particles = []
    palette = [
        np.array([120.0, 235.0, 255.0], dtype=np.float32),  # aurora cyan
        np.array([135.0, 175.0, 255.0], dtype=np.float32),  # starlight blue
        np.array([185.0, 150.0, 255.0], dtype=np.float32),  # soft violet
        np.array([225.0, 245.0, 255.0], dtype=np.float32),  # pearl white
    ]
    for _ in range(n_particles):
        x0 = rng.uniform(0.03, 0.97)
        y0 = rng.uniform(0.05, 0.95)
        # Skip particles right across her face
        if ((x0 - fx) / 0.095) ** 2 + ((y0 - fy) / 0.14) ** 2 < 1.0:
            x0 = (x0 + 0.35) % 0.94 + 0.03
        # Speed as integer/fractional wrap per cycle using lifespan wrap so loop is 100% seamless
        rise = rng.uniform(0.06, 0.16)
        phase0 = rng.uniform(0.0, 1.0)
        sway_amp = rng.uniform(4.0, 14.0)
        radius = rng.uniform(1.3, 3.6)
        bright = rng.uniform(0.32, 0.78)
        col = palette[int(rng.integers(0, len(palette)))]
        is_diamond = rng.random() < 0.25
        particles.append((x0, y0, rise, phase0, sway_amp, radius, bright, col, is_diamond))

    # Color constants
    cyan = np.array([105.0, 240.0, 248.0], dtype=np.float32)
    blue = np.array([128.0, 178.0, 255.0], dtype=np.float32)
    violet = np.array([185.0, 145.0, 255.0], dtype=np.float32)
    pearl = np.array([235.0, 248.0, 255.0], dtype=np.float32)

    frames = []
    preview_picks = []

    for k in range(num_frames):
        t = k / num_frames
        ang = 2.0 * math.pi * t

        # Localized zero-gravity displacement (inverse mapping: sample from src - disp)
        prism_dy = -5.0 * math.sin(ang)
        prism_dx = 1.4 * math.cos(ang)

        halo_dy = -3.4 * math.sin(ang - 0.85)
        halo_dx = 1.0 * math.sin(ang - 0.85)

        hair_wave_y = 3.2 * np.sin(ang + xn * 9.5 - yn * 3.0)
        hair_wave_x = 2.1 * np.cos(ang + yn * 8.0)

        dx_field = prism_mask * prism_dx + halo_mask * halo_dx + hair_mask * hair_wave_x
        dy_field = prism_mask * prism_dy + halo_mask * halo_dy + hair_mask * hair_wave_y

        frame = bilinear_sample(base, xx - dx_field, yy - dy_field)

        # --- Additive lighting canvas (composited cleanly with soft bloom) ---
        glow = np.zeros_like(frame)

        # 1) Prism breathing aura
        pcx = px * w + prism_dx
        pcy = py * h + prism_dy
        pulse = 0.5 + 0.5 * math.sin(ang)
        add_glow_dot(glow, pcx, pcy, 58.0, cyan, 0.14 + 0.16 * pulse)
        add_glow_dot(glow, pcx, pcy, 24.0, pearl, 0.10 + 0.16 * pulse)
        add_four_point_star(glow, pcx, pcy - 2.0, 22.0 + 9.0 * pulse, cyan, 0.25 + 0.22 * pulse)

        # 2) Two orbiting luminous satellites around the prism (3D tilted ellipses + comet tail!)
        for idx, orbit in enumerate(cfg["prism_orbits"]):
            orx = orbit["rx"] * w
            ory = orbit["ry"] * h
            tilt = math.radians(orbit["tilt"])
            direction = orbit["dir"]
            offset = orbit["phase"]
            col = cyan if idx == 0 else violet

            ct, st = math.cos(tilt), math.sin(tilt)
            for tail_step in range(8):
                dt_tail = tail_step * 0.014 * direction
                theta = direction * ang + offset - dt_tail
                ex = orx * math.cos(theta)
                ey = ory * math.sin(theta)
                ox = pcx + ex * ct - ey * st
                oy = pcy + ex * st + ey * ct

                # Depth modulation: brighter in front (sin(theta) > 0), dimmer behind prism
                depth = 0.55 + 0.45 * math.sin(theta)
                fade = (1.0 - tail_step / 8.0) ** 1.7
                rad = (3.4 if tail_step == 0 else 2.2) * (0.75 + 0.25 * depth)
                add_glow_dot(glow, ox, oy, rad, col if tail_step > 0 else pearl, 0.85 * fade * depth)

        # 3) Halo traveling luminous sheen
        hcx = hx * w + halo_dx
        hcy = hy * h + halo_dy
        hrx = cfg["halo_rx"] * w * 0.92
        hry = cfg["halo_ry"] * h * 0.82
        htilt = math.radians(cfg["halo_tilt"])
        hct, hst = math.cos(htilt), math.sin(htilt)
        for s_idx, phase_shift in enumerate([0.0, math.pi]):
            th = ang + phase_shift
            ex = hrx * math.cos(th)
            ey = hry * math.sin(th)
            sx = hcx + ex * hct - ey * hst
            sy = hcy + ex * hst + ey * hct
            # Only illuminate the visible upper/front arc cleanly
            if sy < cfg["halo_bottom_clip"] * h:
                add_glow_dot(glow, sx, sy, 14.0, cyan if s_idx == 0 else violet, 0.24)
                add_glow_dot(glow, sx, sy, 4.5, pearl, 0.38)

        # 4) Star hairpin & collar brooch subtle glints
        for (sxn, syn, arm, phi, col_name) in cfg["accent_stars"]:
            tw = 0.5 + 0.5 * math.sin(ang + phi)
            tw2 = tw ** 2.2
            scol = cyan if col_name == "cyan" else (violet if col_name == "violet" else blue)
            add_four_point_star(glow, sxn * w, syn * h, arm * (0.65 + 0.45 * tw2), scol, 0.15 + 0.48 * tw2)

        # 5) Background twinkling 4-point stars
        for (sxn, syn, arm, phi, freq) in cfg["bg_stars"]:
            tw = 0.5 + 0.5 * math.sin(freq * ang + phi)
            tw_sharp = tw ** 2.6
            add_four_point_star(glow, sxn * w, syn * h, arm * (0.55 + 0.55 * tw_sharp), blue, 0.10 + 0.55 * tw_sharp)

        # 6) Rising zero-gravity stardust particles (seamless lifecycle wrap)
        for (x0, y0, rise, phase0, sway_amp, radius, bright, col, is_diamond) in particles:
            life = (t + phase0) % 1.0
            # Smooth bell curve alpha: 0 at life=0 and life=1 -> zero seam!
            alpha = math.sin(math.pi * life) ** 1.35
            py_cur = (y0 - rise * (life - 0.5)) * h
            px_cur = x0 * w + sway_amp * math.sin(ang + phase0 * 2.0 * math.pi)
            if 2 <= px_cur < w - 2 and 2 <= py_cur < h - 2:
                if is_diamond:
                    add_four_point_star(glow, px_cur, py_cur, radius * 2.6, col, bright * alpha * 0.85)
                else:
                    add_glow_dot(glow, px_cur, py_cur, radius, col, bright * alpha)

        # Soft screen-like additive blend (prevents harsh clipping)
        # out = 255 - (255 - frame) * (1 - clamp(glow/255))
        glow_norm = np.clip(glow / 255.0, 0.0, 1.0)
        comp = 255.0 - (255.0 - frame) * (1.0 - glow_norm)
        comp_u8 = np.clip(comp, 0, 255).astype(np.uint8)
        pil_frame = Image.fromarray(comp_u8, mode="RGB")
        frames.append(pil_frame)

        if k in (0, num_frames // 4, num_frames // 2, (3 * num_frames) // 4):
            preview_picks.append(pil_frame)

    # Save animated WebP
    frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration_ms,
        loop=0,
        quality=quality,
        method=4,
    )
    size_bytes = os.path.getsize(out_path)
    print(f"Saved {out_path}: {size_bytes / (1024 * 1024):.2f} MiB ({size_bytes} bytes), {num_frames} frames @ {out_size}")

    if preview_sheet_path and len(preview_picks) == 4:
        pw, ph = out_size[0] // 2, out_size[1] // 2
        sheet = Image.new("RGB", (pw * 2, ph * 2))
        for idx, pf in enumerate(preview_picks):
            thumb = pf.resize((pw, ph), Image.Resampling.LANCZOS)
            sheet.paste(thumb, ((idx % 2) * pw, (idx // 2) * ph))
        sheet.save(preview_sheet_path, quality=88)
        print(f"Saved contact sheet: {preview_sheet_path}")

    return size_bytes


HOME_CFG = {
    "seed": 42,
    "prism_center": (0.298, 0.326),
    "prism_rx": 0.082,
    "prism_ry": 0.095,
    "prism_bottom_clip": 0.402,
    "prism_orbits": [
        {"rx": 0.078, "ry": 0.030, "tilt": -22.0, "dir": 1, "phase": 0.3},
        {"rx": 0.064, "ry": 0.026, "tilt": 19.0, "dir": -1, "phase": 2.1},
    ],
    "halo_center": (0.612, 0.128),
    "halo_rx": 0.095,
    "halo_ry": 0.042,
    "halo_tilt": 28.0,
    "halo_bottom_clip": 0.175,
    "face_center": (0.555, 0.315),
    "hair_zones": [
        (0.755, 0.565, 0.155, 0.255, -12.0),
        (0.435, 0.430, 0.065, 0.095, 15.0),
    ],
    "accent_stars": [
        (0.614, 0.232, 18.0, 0.4, "cyan"),
        (0.608, 0.268, 12.0, 2.3, "violet"),
        (0.531, 0.482, 16.0, 4.1, "cyan"),
        (0.642, 0.618, 12.0, 1.5, "violet"),
    ],
    "bg_stars": [
        (0.768, 0.303, 17.0, 0.2, 1),
        (0.139, 0.570, 14.0, 1.9, 1),
        (0.262, 0.275, 11.0, 3.4, 2),
        (0.869, 0.215, 13.0, 4.7, 1),
        (0.368, 0.285, 10.0, 5.2, 2),
        (0.072, 0.310, 12.0, 2.8, 1),
        (0.895, 0.490, 13.0, 0.9, 1),
        (0.195, 0.190, 11.0, 4.1, 2),
    ],
    "n_particles": 40,
    "bottom_fade": True,
    "left_calm_darken": False,
}

CHAT_CFG = {
    "seed": 108,
    "prism_center": (0.582, 0.400),
    "prism_rx": 0.075,
    "prism_ry": 0.088,
    "prism_bottom_clip": 0.478,
    "prism_orbits": [
        {"rx": 0.073, "ry": 0.027, "tilt": -20.0, "dir": 1, "phase": 0.8},
        {"rx": 0.059, "ry": 0.024, "tilt": 18.0, "dir": -1, "phase": 2.9},
    ],
    "halo_center": (0.796, 0.126),
    "halo_rx": 0.095,
    "halo_ry": 0.040,
    "halo_tilt": 27.0,
    "halo_bottom_clip": 0.172,
    "face_center": (0.735, 0.345),
    "hair_zones": [
        (0.915, 0.620, 0.110, 0.260, -10.0),
    ],
    "accent_stars": [
        (0.781, 0.228, 17.0, 0.7, "cyan"),
        (0.779, 0.270, 11.0, 2.8, "violet"),
        (0.725, 0.525, 15.0, 4.4, "cyan"),
        (0.846, 0.652, 11.0, 1.8, "violet"),
    ],
    "bg_stars": [
        (0.413, 0.382, 14.0, 0.5, 1),
        (0.139, 0.570, 13.0, 2.1, 1),
        (0.258, 0.268, 11.0, 3.9, 2),
        (0.925, 0.280, 12.0, 1.3, 1),
        (0.068, 0.365, 11.0, 4.6, 1),
        (0.325, 0.715, 12.0, 5.4, 1),
        (0.195, 0.180, 10.0, 2.9, 2),
        (0.490, 0.185, 11.0, 0.1, 1),
    ],
    "n_particles": 34,
    "bottom_fade": False,
    "left_calm_darken": True,
}

if __name__ == "__main__":
    preview_dir = os.path.join(PROJECT_ROOT, ".tmp-preview")
    os.makedirs(preview_dir, exist_ok=True)
    home_out = os.path.join(OUT_DIR, "home-antigravity.webp")
    chat_out = os.path.join(OUT_DIR, "chat-antigravity.webp")

    s1 = render_animated_wallpaper(
        HOME_SRC,
        home_out,
        HOME_CFG,
        out_size=(1280, 720),
        num_frames=48,
        frame_duration_ms=65,
        quality=82,
        preview_sheet_path=os.path.join(preview_dir, "home_preview_sheet.jpg"),
    )
    s2 = render_animated_wallpaper(
        CHAT_SRC,
        chat_out,
        CHAT_CFG,
        out_size=(1280, 720),
        num_frames=48,
        frame_duration_ms=65,
        quality=82,
        preview_sheet_path=os.path.join(preview_dir, "chat_preview_sheet.jpg"),
    )

    # Also resize plugin logo to crisp 256x256 PNG
    logo_im = Image.open(LOGO_SRC).convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
    logo_out = os.path.join(OUT_DIR, "logo.png")
    logo_im.save(logo_out, format="PNG", optimize=True)
    print(f"Saved {logo_out}: {os.path.getsize(logo_out)} bytes")
