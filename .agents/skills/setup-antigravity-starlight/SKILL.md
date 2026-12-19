---
name: setup-antigravity-starlight
description: >-
  Automatically configure, build, validate, and customize the Antigravity
  Starlight Kit on Windows: installs the Antigravity Starlight Girl animated
  dark theme plugin (Home/Chat animated WebP wallpapers + CSS launch preset)
  and deploys the zero-invasion borderless transparent desktop splash launcher
  shortcut. Use when the user asks to install, set up, configure, customize,
  rebuild, preview, or uninstall this kit.
---

# Antigravity Starlight Kit — Agent Auto-Configuration Skill

This skill guides an AI agent to automatically install, validate, customize, or
uninstall the **Antigravity Starlight Kit** on a Windows machine with **zero
modification to Antigravity's application binaries or `config.json`**.

## Safety & Guardrails

- **Never modify `Antigravity.exe`**, its installation folder, ASAR bundles, or
  the user's original `Desktop\Antigravity.lnk`.
- **Never read or hand-edit `~/.gemini/config/config.json`**. Always guide the
  user to apply themes via the Antigravity UI link
  `[Antigravity 星穹少女主题](customization://antigravity-starlight-theme)`.
- Keep all plugin asset limits intact (`themes/*.json <= 64 KiB`, `.svg <= 512 KiB`,
  `.webp <= 4 MiB`, no `.gif`).

## Step 1: Preflight Check

Confirm you are on Windows and check:
1. Project root contains `install.ps1`, `theme-plugin/`, and `desktop-launcher/`.
2. Windows `.NET Framework 4.x` C# compiler exists at
   `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe` (only needed if
   rebuilding `AntigravitySplashLauncher.exe`).
3. Locate `Antigravity.exe` (automatically handled by `install.ps1`, typically
   `%LOCALAPPDATA%\Programs\antigravity\Antigravity.exe`).

## Step 2: One-Click Automated Setup

Run the bundled installer from the project root (note: installing to
`%USERPROFILE%\.gemini\config\plugins\`, `%LOCALAPPDATA%\`, and Desktop requires
normal host filesystem access outside a restricted sandbox):

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Preview
```

Useful installer flags for tailored requests:
- `-Rebuild` — recompile `desktop-launcher\AntigravitySplashLauncher.exe` from C# source first.
- `-Duration 5.0` — adjust total splash playback duration in seconds (default `6.2`).
- `-SkipTheme` / `-SkipLauncher` / `-SkipShortcut` — install only selected components.
- `-TargetExe "C:\custom\path\Antigravity.exe"` — override detected Antigravity executable path.
- `-ShortcutName "Antigravity 启动"` — customize the Desktop shortcut label.

## Step 3: Validate Plugin Integrity & Contrast

If Python + Pillow are available, validate the installed theme plugin manifest,
animated WebP frames, SVG XML well-formedness, file size caps, and WCAG AA
contrast ratios:

```powershell
python .\scripts\validate_plugin.py
```

Confirm:
- `plugin.json` and both theme files (`antigravity-starlight.json` and
  `antigravity-starlight-launch.json`) parse cleanly.
- `home-antigravity.webp` and `chat-antigravity.webp` are valid animated WebP files `<= 4 MiB`.
- `home-launch-intro.svg` and `chat-column.svg` are valid XML `<= 512 KiB`.
- All 12 WCAG AA contrast checks report `PASS`.

## Step 4: Customization Recipes (When User Asks to Tweak)

1. **Change Splash Playback Speed (no recompile needed)**:
   Re-run `.\install.ps1 -Duration 4.5 -Preview` (or update the shortcut's `--duration` argument).
2. **Edit Visual Choreography / Size / Colors**:
   Edit `desktop-launcher\AntigravitySplashLauncher.cs` (pure C# 5.0 compatible
   with `.NET Framework 4.x csc.exe` — avoid C# 6+ interpolation/null-conditional
   syntax), then re-run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1 -Rebuild -Preview
   ```
3. **Adjust Chat Wallpaper Opacity or Theme Colors**:
   Edit `theme-plugin\themes\antigravity-starlight.json` (and/or
   `antigravity-starlight-launch.json`), run `.\install.ps1 -SkipLauncher`, then
   re-run `python .\scripts\validate_plugin.py`.
4. **Regenerate Character Cutouts / Animated Wallpapers from New Source Art**:
   Replace files in `source-art/` and run the corresponding script under `scripts/`.

## Step 5: Safe Uninstall

To remove everything cleanly with zero residue on the original Antigravity app:

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

Pass `-KeepTheme` to remove only the desktop splash launcher while keeping the
in-app theme plugin.

## Step 6: Handoff to User

Always finish by telling the user:
1. Open `[Antigravity 星穹少女主题](customization://antigravity-starlight-theme)`
   and click **Apply** under **Themes** (choose **Antigravity 星穹** for pure
   animated wallpapers, or **Antigravity 星穹 · 启动特效** to also play the
   in-app Home launch sequence).
2. Double-click the Desktop shortcut **`Antigravity 星穹启动`** to experience
   the borderless transparent desktop splash + launch Antigravity.
3. Remind them they can revert to `Default` anytime under
   **Settings > Appearance > Preset** or run `.\uninstall.ps1` to remove everything.
