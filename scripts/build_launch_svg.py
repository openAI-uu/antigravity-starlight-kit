import base64
import io
import math
import os
import xml.etree.ElementTree as ET
from PIL import Image

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOME_SRC = os.path.join(PROJECT_ROOT, "source-art", "home-base.jpg")
SVG_OUT = os.path.join(PROJECT_ROOT, "theme-plugin", "assets", "home-launch-intro.svg")

# Encode crisp 1280x720 JPEG (universal SVG <image> data-URI compatibility, well under 512 KiB cap)
im = Image.open(HOME_SRC).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
buf = io.BytesIO()
im.save(buf, format="JPEG", quality=84, optimize=True, progressive=False)
b64_jpg = base64.b64encode(buf.getvalue()).decode("ascii")

# Generate radial warp streaks around ignition center (640, 290)
cx, cy = 640, 290
warp_lines = []
for i in range(16):
    ang = math.radians(i * 22.5 + (7.5 if i % 2 else 0))
    r1 = 56 if i % 2 == 0 else 84
    r2 = 290 if i % 2 == 0 else 210
    x1 = cx + r1 * math.cos(ang)
    y1 = cy + r1 * math.sin(ang)
    x2 = cx + r2 * math.cos(ang)
    y2 = cy + r2 * math.sin(ang)
    col = "#7ce8ff" if i % 3 == 0 else ("#a78bfa" if i % 3 == 1 else "#74b0ff")
    w = "2.2" if i % 2 == 0 else "1.3"
    warp_lines.append(
        f'    <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{col}" stroke-width="{w}" stroke-linecap="round" opacity="0.85"/>'
    )
warp_svg = "\n".join(warp_lines)

# Generate precision HUD tick marks around (640, 290) at r=168
hud_ticks = []
for i in range(36):
    ang = math.radians(i * 10)
    r1 = 162 if i % 3 == 0 else 166
    r2 = 175 if i % 3 == 0 else 171
    x1 = cx + r1 * math.cos(ang)
    y1 = cy + r1 * math.sin(ang)
    x2 = cx + r2 * math.cos(ang)
    y2 = cy + r2 * math.sin(ang)
    op = "0.75" if i % 3 == 0 else "0.35"
    hud_ticks.append(
        f'      <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="#7ce8ff" stroke-width="1.3" opacity="{op}"/>'
    )
hud_ticks_svg = "\n".join(hud_ticks)

# Generate rising ambient stardust particles
dust_specs = [
    (112, 520, 2.2, "#7ce8ff", "7.5s", "2.1s"),
    (218, 460, 1.8, "#a78bfa", "8.8s", "2.8s"),
    (310, 560, 2.6, "#74b0ff", "9.2s", "2.4s"),
    (465, 510, 1.7, "#e8eeff", "7.8s", "3.4s"),
    (860, 490, 2.3, "#5eead4", "8.4s", "2.2s"),
    (975, 420, 2.0, "#a78bfa", "9.6s", "3.1s"),
    (1090, 540, 2.5, "#7ce8ff", "8.1s", "2.6s"),
    (1185, 410, 1.8, "#74b0ff", "7.4s", "3.8s"),
    (165, 290, 1.9, "#5eead4", "9.0s", "4.2s"),
    (1035, 260, 2.1, "#e8eeff", "8.6s", "2.9s"),
]
dust_svg = "\n".join(
    f'    <circle cx="{x}" cy="{y}" r="{r}" fill="{col}" class="dust" '
    f'style="animation-duration:{dur};animation-delay:{dly};"/>'
    for (x, y, r, col, dur, dly) in dust_specs
)

svg_content = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" preserveAspectRatio="xMidYMid slice">
  <defs>
    <linearGradient id="slashGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#5eead4" stop-opacity="0"/>
      <stop offset="22%" stop-color="#74b0ff" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="78%" stop-color="#a78bfa" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#5eead4" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="prismGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#e8f9ff"/>
      <stop offset="45%" stop-color="#7ce8ff"/>
      <stop offset="100%" stop-color="#a78bfa"/>
    </linearGradient>
    <radialGradient id="coreBurst" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.95"/>
      <stop offset="25%" stop-color="#7ce8ff" stop-opacity="0.72"/>
      <stop offset="60%" stop-color="#74b0ff" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#0b0e1a" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="prismAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.75"/>
      <stop offset="35%" stop-color="#5eead4" stop-opacity="0.38"/>
      <stop offset="72%" stop-color="#a78bfa" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#0b0e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bottomFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0b0e1a" stop-opacity="0"/>
      <stop offset="84%" stop-color="#0b0e1a" stop-opacity="0"/>
      <stop offset="100%" stop-color="#0b0e1a" stop-opacity="0.92"/>
    </linearGradient>
    <style>
      .bg-reveal {{
        opacity: 0;
        transform-origin: 640px 300px;
        animation: bgReveal 1.35s cubic-bezier(0.16, 1, 0.3, 1) 1.15s forwards;
      }}
      .intro-veil {{
        opacity: 1;
        animation: veilOut 0.85s cubic-bezier(0.22, 1, 0.36, 1) 1.18s forwards;
      }}
      .slash-beam {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: slashFire 0.92s cubic-bezier(0.16, 1, 0.3, 1) 0.08s forwards;
      }}
      .hud-outer {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: hudSpinOut 1.55s cubic-bezier(0.16, 1, 0.3, 1) 0.18s forwards;
      }}
      .hud-inner {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: hudSpinIn 1.45s cubic-bezier(0.16, 1, 0.3, 1) 0.24s forwards;
      }}
      .prism-trace {{
        stroke-dasharray: 460;
        stroke-dashoffset: 460;
        opacity: 0;
        transform-origin: 640px 290px;
        animation: prismDraw 1.25s cubic-bezier(0.16, 1, 0.3, 1) 0.32s forwards;
      }}
      .prism-fill {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: prismFlash 1.05s cubic-bezier(0.16, 1, 0.3, 1) 0.52s forwards;
      }}
      .shockwave-1 {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: shockExpand 1.05s cubic-bezier(0.16, 1, 0.3, 1) 1.12s forwards;
      }}
      .shockwave-2 {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: shockExpand 1.25s cubic-bezier(0.16, 1, 0.3, 1) 1.22s forwards;
      }}
      .core-flash {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: coreBang 1.05s cubic-bezier(0.16, 1, 0.3, 1) 1.10s forwards;
      }}
      .warp-burst {{
        opacity: 0;
        transform-origin: 640px 290px;
        animation: warpShoot 0.95s cubic-bezier(0.16, 1, 0.3, 1) 1.12s forwards;
      }}
      .lock-prism {{
        opacity: 0;
        transform-origin: 381px 235px;
        animation: targetLock 1.35s cubic-bezier(0.16, 1, 0.3, 1) 1.55s forwards;
      }}
      .lock-halo {{
        opacity: 0;
        transform-origin: 783px 92px;
        animation: targetLock 1.35s cubic-bezier(0.16, 1, 0.3, 1) 1.72s forwards;
      }}
      .ambient-layer {{
        opacity: 0;
        animation: ambientIn 0.9s ease-out 2.0s forwards;
      }}
      .prism-pulse {{
        transform-origin: 381px 235px;
        animation: pulseGlow 3.6s ease-in-out 2.0s infinite;
      }}
      .orbit-sat-1 {{
        offset-path: path("M 282 235 A 99 38 0 1 0 480 235 A 99 38 0 1 0 282 235");
        animation: orbitMove 4.2s linear 1.9s infinite;
      }}
      .orbit-sat-2 {{
        offset-path: path("M 463 235 A 82 32 0 1 1 299 235 A 82 32 0 1 1 463 235");
        animation: orbitMove 5.2s linear 1.9s infinite;
      }}
      .twinkle-1 {{
        transform-box: fill-box;
        transform-origin: center;
        animation: starTwinkle 3.8s ease-in-out 2.1s infinite;
      }}
      .twinkle-2 {{
        transform-box: fill-box;
        transform-origin: center;
        animation: starTwinkle 4.6s ease-in-out 3.2s infinite;
      }}
      .twinkle-3 {{
        transform-box: fill-box;
        transform-origin: center;
        animation: starTwinkle 5.1s ease-in-out 2.6s infinite;
      }}
      .dust {{
        opacity: 0;
        animation-name: dustRise;
        animation-timing-function: ease-in-out;
        animation-iteration-count: infinite;
      }}

      @keyframes bgReveal {{
        0%   {{ opacity: 0; transform: translateY(24px) scale(1.06); }}
        100% {{ opacity: 1; transform: translateY(0px) scale(1); }}
      }}
      @keyframes veilOut {{
        0%   {{ opacity: 1; }}
        100% {{ opacity: 0; }}
      }}
      @keyframes slashFire {{
        0%   {{ opacity: 0; transform: scaleX(0.02) scaleY(2.2); }}
        28%  {{ opacity: 1; transform: scaleX(1) scaleY(1); }}
        75%  {{ opacity: 0.7; transform: scaleX(1.08) scaleY(0.5); }}
        100% {{ opacity: 0; transform: scaleX(1.25) scaleY(0.1); }}
      }}
      @keyframes hudSpinOut {{
        0%   {{ opacity: 0; transform: scale(1.55) rotate(-55deg); }}
        32%  {{ opacity: 0.85; transform: scale(1) rotate(0deg); }}
        72%  {{ opacity: 0.7; transform: scale(0.92) rotate(48deg); }}
        100% {{ opacity: 0; transform: scale(1.35) rotate(95deg); }}
      }}
      @keyframes hudSpinIn {{
        0%   {{ opacity: 0; transform: scale(0.5) rotate(60deg); }}
        38%  {{ opacity: 0.8; transform: scale(1) rotate(0deg); }}
        76%  {{ opacity: 0.65; transform: scale(0.88) rotate(-42deg); }}
        100% {{ opacity: 0; transform: scale(1.4) rotate(-85deg); }}
      }}
      @keyframes prismDraw {{
        0%   {{ opacity: 0; stroke-dashoffset: 460; transform: scale(0.72); }}
        15%  {{ opacity: 1; }}
        65%  {{ opacity: 1; stroke-dashoffset: 0; transform: scale(1.04); }}
        82%  {{ opacity: 1; stroke-dashoffset: 0; transform: scale(0.84); }}
        100% {{ opacity: 0; stroke-dashoffset: 0; transform: scale(1.95); }}
      }}
      @keyframes prismFlash {{
        0%   {{ opacity: 0; transform: scale(0.75); }}
        55%  {{ opacity: 0.78; transform: scale(1); }}
        74%  {{ opacity: 0.95; transform: scale(0.84); }}
        100% {{ opacity: 0; transform: scale(2.1); }}
      }}
      @keyframes shockExpand {{
        0%   {{ opacity: 0.95; transform: scale(0.12); }}
        55%  {{ opacity: 0.45; }}
        100% {{ opacity: 0; transform: scale(3.5); }}
      }}
      @keyframes coreBang {{
        0%   {{ opacity: 0; transform: scale(0.18); }}
        18%  {{ opacity: 0.96; transform: scale(1.15); }}
        100% {{ opacity: 0; transform: scale(2.8); }}
      }}
      @keyframes warpShoot {{
        0%   {{ opacity: 0; transform: scale(0.25); }}
        20%  {{ opacity: 0.92; transform: scale(0.85); }}
        100% {{ opacity: 0; transform: scale(2.4); }}
      }}
      @keyframes targetLock {{
        0%   {{ opacity: 0; transform: scale(1.65) rotate(-25deg); }}
        28%  {{ opacity: 0.88; transform: scale(1) rotate(0deg); }}
        68%  {{ opacity: 0.68; transform: scale(1) rotate(8deg); }}
        100% {{ opacity: 0; transform: scale(1.18) rotate(18deg); }}
      }}
      @keyframes ambientIn {{
        0%   {{ opacity: 0; }}
        100% {{ opacity: 1; }}
      }}
      @keyframes pulseGlow {{
        0%, 100% {{ opacity: 0.45; transform: scale(0.92); }}
        50%      {{ opacity: 0.88; transform: scale(1.12); }}
      }}
      @keyframes orbitMove {{
        0%   {{ offset-distance: 0%; }}
        100% {{ offset-distance: 100%; }}
      }}
      @keyframes starTwinkle {{
        0%, 100% {{ opacity: 0.22; transform: scale(0.78); }}
        50%      {{ opacity: 0.95; transform: scale(1.22); }}
      }}
      @keyframes dustRise {{
        0%   {{ opacity: 0; transform: translateY(28px); }}
        25%  {{ opacity: 0.65; }}
        75%  {{ opacity: 0.5; }}
        100% {{ opacity: 0; transform: translateY(-78px); }}
      }}

      @media (prefers-reduced-motion: reduce) {{
        .bg-reveal {{ opacity: 1; animation: none; transform: none; }}
        .intro-veil, .slash-beam, .hud-outer, .hud-inner, .prism-trace,
        .prism-fill, .shockwave-1, .shockwave-2, .core-flash, .warp-burst,
        .lock-prism, .lock-halo {{ display: none; }}
        .ambient-layer {{ opacity: 0.65; animation: none; }}
        .prism-pulse, .orbit-sat-1, .orbit-sat-2, .twinkle-1, .twinkle-2, .twinkle-3, .dust {{
          animation: none;
        }}
      }}
    </style>
  </defs>

  <!-- Base deep space backdrop -->
  <rect width="1280" height="720" fill="#0b0e1a"/>

  <!-- Revealed Antigravity Starlight Girl Illustration -->
  <g class="bg-reveal">
    <image href="data:image/jpeg;base64,{b64_jpg}" x="0" y="0" width="1280" height="720" preserveAspectRatio="xMidYMid slice"/>
    <rect width="1280" height="720" fill="url(#bottomFade)"/>
  </g>

  <!-- Eternal Zero-Gravity Ambient Layer (fades in seamlessly after launch) -->
  <g class="ambient-layer">
    <!-- Prism breathing aurora bloom -->
    <circle cx="381" cy="235" r="78" fill="url(#prismAura)" class="prism-pulse"/>

    <!-- Tilted orbital satellite 1 & 2 around her hovering prism -->
    <g transform="rotate(-22 381 235)">
      <circle r="4.2" fill="#ffffff" class="orbit-sat-1"/>
      <circle r="10.5" fill="#5eead4" opacity="0.38" class="orbit-sat-1"/>
    </g>
    <g transform="rotate(19 381 235)">
      <circle r="3.4" fill="#e8eeff" class="orbit-sat-2"/>
      <circle r="9.0" fill="#a78bfa" opacity="0.38" class="orbit-sat-2"/>
    </g>

    <!-- Twinkling 4-point star flares (hairpin, collar brooch, key sky stars) -->
    <path class="twinkle-1" d="M786 151 L788.5 164.5 L802 167 L788.5 169.5 L786 183 L783.5 169.5 L770 167 L783.5 164.5 Z" fill="#e8fbff"/>
    <path class="twinkle-2" d="M680 333 L682 345 L694 347 L682 349 L680 361 L678 349 L666 347 L678 345 Z" fill="#7ce8ff"/>
    <path class="twinkle-3" d="M983 203 L985 216 L998 218 L985 220 L983 233 L981 220 L968 218 L981 216 Z" fill="#a78bfa"/>
    <path class="twinkle-1" d="M178 398 L179.8 408.2 L190 410 L179.8 411.8 L178 422 L176.2 411.8 L166 410 L176.2 408.2 Z" fill="#7ce8ff"/>
    <path class="twinkle-2" d="M381 215 L383.5 232.5 L401 235 L383.5 237.5 L381 255 L378.5 237.5 L361 235 L378.5 232.5 Z" fill="#ffffff" opacity="0.7"/>

    <!-- Zero-gravity rising stardust -->
{dust_svg}
  </g>

  <!-- Post-reveal brief HUD Lock-On brackets on Prism & Halo -->
  <g class="lock-prism" fill="none" stroke="#7ce8ff" stroke-width="1.6">
    <circle cx="381" cy="235" r="76" stroke-dasharray="18 14" opacity="0.75"/>
    <path d="M312 185 L328 185 M312 185 L312 201 M450 185 L434 185 M450 185 L450 201 M312 285 L328 285 M312 285 L312 269 M450 285 L434 285 M450 285 L450 269" stroke="#e8fbff" stroke-width="2"/>
  </g>
  <g class="lock-halo" fill="none" stroke="#a78bfa" stroke-width="1.5">
    <ellipse cx="783" cy="92" rx="126" ry="44" transform="rotate(28 783 92)" stroke-dasharray="22 12" opacity="0.8"/>
  </g>

  <!-- One-Shot Startup Ignition Sequence Overlay (0.0s -> 2.1s, dissolves completely to 0) -->
  <rect class="intro-veil" width="1280" height="720" fill="#0b0e1a"/>

  <!-- Horizontal Aurora Ignition Slash -->
  <rect class="slash-beam" x="60" y="288.5" width="1160" height="3" rx="1.5" fill="url(#slashGrad)"/>

  <!-- Counter-rotating Sci-Fi Orbital HUD Reticle -->
  <g class="hud-outer" fill="none">
    <circle cx="640" cy="290" r="196" stroke="#74b0ff" stroke-width="1.2" stroke-dasharray="60 22 12 22" opacity="0.65"/>
    <circle cx="640" cy="290" r="144" stroke="#5eead4" stroke-width="1.8" stroke-dasharray="110 40" opacity="0.85"/>
{hud_ticks_svg}
  </g>
  <g class="hud-inner" fill="none">
    <circle cx="640" cy="290" r="106" stroke="#a78bfa" stroke-width="1.6" stroke-dasharray="42 18 8 18" opacity="0.9"/>
    <ellipse cx="640" cy="290" rx="135" ry="42" transform="rotate(-24 640 290)" stroke="#7ce8ff" stroke-width="1.4" opacity="0.75"/>
    <ellipse cx="640" cy="290" rx="135" ry="42" transform="rotate(24 640 290)" stroke="#a78bfa" stroke-width="1.4" opacity="0.75"/>
  </g>

  <!-- Central Antigravity Crystalline Prism Laser Trace & Flash -->
  <polygon class="prism-fill" points="640,210 688,290 640,370 592,290" fill="url(#prismGrad)"/>
  <g class="prism-trace" fill="none" stroke="#e8fbff" stroke-width="2.6" stroke-linejoin="round">
    <polygon points="640,210 688,290 640,370 592,290"/>
    <polyline points="592,290 640,276 688,290" stroke="#7ce8ff" stroke-width="1.8"/>
    <line x1="640" y1="210" x2="640" y2="370" stroke="#ffffff" stroke-width="1.6"/>
  </g>

  <!-- Radial Warp Streaks & Dual Aurora Shockwave Burst -->
  <g class="warp-burst">
{warp_svg}
  </g>
  <circle class="shockwave-1" cx="640" cy="290" r="145" fill="none" stroke="#7ce8ff" stroke-width="5"/>
  <circle class="shockwave-2" cx="640" cy="290" r="145" fill="none" stroke="#a78bfa" stroke-width="3"/>
  <circle class="core-flash" cx="640" cy="290" r="210" fill="url(#coreBurst)"/>
</svg>
'''

with open(SVG_OUT, "w", encoding="utf-8") as f:
    f.write(svg_content)

# Validate XML well-formedness & size <= 512 KiB
ET.parse(SVG_OUT)
sz = os.path.getsize(SVG_OUT)
print(f"Built {SVG_OUT}: {sz / 1024:.1f} KiB ({sz} bytes), UNDER_512KIB: {sz <= 512 * 1024}")
