using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace AntigravitySplashLauncher
{
    internal sealed class BurstSpark
    {
        public double Angle;
        public double Speed;
        public double Size;
        public int Hue;
    }

    internal sealed class FloatDust
    {
        public double X;
        public double Y;
        public double Radius;
        public double Speed;
        public double Phase;
        public int Hue;
        public bool IsDiamond;
    }

    internal sealed class SplashCanvasHost : FrameworkElement
    {
        private readonly DrawingVisual _visual;

        public SplashCanvasHost()
        {
            _visual = new DrawingVisual();
            AddVisualChild(_visual);
            AddLogicalChild(_visual);
            IsHitTestVisible = true;
        }

        public DrawingContext RenderOpen()
        {
            return _visual.RenderOpen();
        }

        protected override int VisualChildrenCount
        {
            get { return 1; }
        }

        protected override Visual GetVisualChild(int index)
        {
            if (index != 0) throw new ArgumentOutOfRangeException("index");
            return _visual;
        }
    }

    internal sealed class SplashWindow : Window
    {
        // 100% borderless, 100% backgroundless transparent floating desktop canvas
        private const double WinW = 1140.0;
        private const double WinH = 620.0;
        private const double BaseDuration = 6.20;

        private readonly SplashCanvasHost _host;
        private readonly Stopwatch _clock;
        private readonly BitmapImage _logoArt;
        private readonly BitmapImage _charClosed;
        private readonly BitmapImage _charOpen;
        private readonly bool _previewOnly;
        private readonly string _targetExe;
        private readonly double _timeScale;
        private bool _launchedTarget;
        private bool _closing;

        private readonly List<BurstSpark> _sparks = new List<BurstSpark>();
        private readonly List<FloatDust> _dust = new List<FloatDust>();

        private static readonly Color ColAuraDark = Color.FromRgb(8, 12, 26);
        private static readonly Color ColCyan = Color.FromRgb(94, 234, 212);
        private static readonly Color ColBlue = Color.FromRgb(116, 176, 255);
        private static readonly Color ColViolet = Color.FromRgb(167, 139, 250);
        private static readonly Color ColWhite = Color.FromRgb(245, 252, 255);

        private readonly Typeface _monoFace;

        public SplashWindow(bool previewOnly, string targetExe, string baseDir, double durationSeconds)
        {
            _previewOnly = previewOnly;
            _targetExe = targetExe;
            _timeScale = (durationSeconds > 1.5 && durationSeconds < 30.0) ? (BaseDuration / durationSeconds) : 1.0;

            WindowStyle = WindowStyle.None;
            AllowsTransparency = true;
            Background = Brushes.Transparent;
            Topmost = true;
            ShowInTaskbar = false;
            ResizeMode = ResizeMode.NoResize;
            Width = WinW;
            Height = WinH;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;

            _monoFace = new Typeface(new FontFamily("Consolas"), FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal);

            _logoArt = LoadBitmap(ResolveAsset(baseDir, "logo-art.png"));
            _charClosed = LoadBitmap(ResolveAsset(baseDir, "char-closed-cutout.png"));
            _charOpen = LoadBitmap(ResolveAsset(baseDir, "char-open-cutout.png"));

            InitParticles();

            _host = new SplashCanvasHost();
            Content = _host;

            MouseLeftButtonDown += OnDismissRequested;
            KeyDown += OnKeyDown;

            _clock = new Stopwatch();
            Loaded += OnLoaded;
            Closed += OnClosed;
        }

        private static string ResolveAsset(string baseDir, string fileName)
        {
            string p1 = Path.Combine(Path.Combine(baseDir, "assets"), fileName);
            if (File.Exists(p1)) return p1;
            string p2 = Path.Combine(baseDir, fileName);
            if (File.Exists(p2)) return p2;
            return p1;
        }

        private static BitmapImage LoadBitmap(string path)
        {
            if (string.IsNullOrEmpty(path) || !File.Exists(path)) return null;
            try
            {
                BitmapImage bmp = new BitmapImage();
                bmp.BeginInit();
                bmp.CacheOption = BitmapCacheOption.OnLoad;
                bmp.UriSource = new Uri(path, UriKind.Absolute);
                bmp.EndInit();
                bmp.Freeze();
                return bmp;
            }
            catch
            {
                return null;
            }
        }

        private void InitParticles()
        {
            Random rng = new Random(20261219);
            for (int i = 0; i < 56; i++)
            {
                double ang = (Math.PI * 2.0 * i) / 56.0 + (rng.NextDouble() - 0.5) * 0.14;
                _sparks.Add(new BurstSpark
                {
                    Angle = ang,
                    Speed = 0.25 + rng.NextDouble() * 1.15,
                    Size = 1.5 + rng.NextDouble() * 3.0,
                    Hue = (Math.Cos(ang) < 0) ? 0 : ((i % 3 == 0) ? 1 : 2)
                });
            }
            for (int i = 0; i < 36; i++)
            {
                _dust.Add(new FloatDust
                {
                    X = 0.08 + rng.NextDouble() * 0.84,
                    Y = 0.10 + rng.NextDouble() * 0.80,
                    Radius = 1.3 + rng.NextDouble() * 2.4,
                    Speed = 0.025 + rng.NextDouble() * 0.04,
                    Phase = rng.NextDouble() * Math.PI * 2.0,
                    Hue = i % 3,
                    IsDiamond = (i % 3 == 0)
                });
            }
        }

        private void OnLoaded(object sender, RoutedEventArgs e)
        {
            _clock.Start();
            CompositionTarget.Rendering += OnRenderFrame;
        }

        private void OnClosed(object sender, EventArgs e)
        {
            CompositionTarget.Rendering -= OnRenderFrame;
        }

        private void OnDismissRequested(object sender, MouseButtonEventArgs e)
        {
            LaunchAntigravityIfNeeded();
            SafeClose();
        }

        private void OnKeyDown(object sender, KeyEventArgs e)
        {
            if (e.Key == Key.Escape)
            {
                LaunchAntigravityIfNeeded();
                SafeClose();
            }
        }

        private void SafeClose()
        {
            if (_closing) return;
            _closing = true;
            CompositionTarget.Rendering -= OnRenderFrame;
            Close();
        }

        private void LaunchAntigravityIfNeeded()
        {
            if (_launchedTarget || _previewOnly) return;
            _launchedTarget = true;
            try
            {
                if (!string.IsNullOrEmpty(_targetExe) && File.Exists(_targetExe))
                {
                    ProcessStartInfo psi = new ProcessStartInfo();
                    psi.FileName = _targetExe;
                    psi.WorkingDirectory = Path.GetDirectoryName(_targetExe);
                    psi.UseShellExecute = true;
                    Process.Start(psi);
                }
            }
            catch
            {
            }
        }

        private static double Clamp01(double v)
        {
            if (v < 0.0) return 0.0;
            if (v > 1.0) return 1.0;
            return v;
        }

        private static double EaseOutExpo(double x)
        {
            double c = Clamp01(x);
            return c >= 1.0 ? 1.0 : 1.0 - Math.Pow(2.0, -10.0 * c);
        }

        private static double EaseOutCubic(double x)
        {
            double c = 1.0 - Clamp01(x);
            return 1.0 - c * c * c;
        }

        private static double EaseInOutCubic(double x)
        {
            double c = Clamp01(x);
            return c < 0.5 ? 4.0 * c * c * c : 1.0 - Math.Pow(-2.0 * c + 2.0, 3.0) / 2.0;
        }

        private static Color HueColor(int idx)
        {
            if (idx == 0) return ColCyan;
            if (idx == 1) return ColBlue;
            return ColViolet;
        }

        private static Color WithAlpha(Color c, double a)
        {
            return Color.FromArgb((byte)(Clamp01(a) * 255.0), c.R, c.G, c.B);
        }

        private static void DrawStar4(DrawingContext dc, double cx, double cy, double armX, double armY, Color col, double alpha)
        {
            if (alpha <= 0.01 || (armX <= 0.8 && armY <= 0.8)) return;
            double kx = Math.Max(1.0, armX * 0.14);
            double ky = Math.Max(1.0, armY * 0.14);
            StreamGeometry geo = new StreamGeometry();
            using (StreamGeometryContext g = geo.Open())
            {
                g.BeginFigure(new Point(cx, cy - armY), true, true);
                g.LineTo(new Point(cx + kx, cy - ky), false, false);
                g.LineTo(new Point(cx + armX, cy), false, false);
                g.LineTo(new Point(cx + kx, cy + ky), false, false);
                g.LineTo(new Point(cx, cy + armY), false, false);
                g.LineTo(new Point(cx - kx, cy + ky), false, false);
                g.LineTo(new Point(cx - armX, cy), false, false);
                g.LineTo(new Point(cx - kx, cy - ky), false, false);
            }
            geo.Freeze();
            dc.DrawGeometry(new SolidColorBrush(WithAlpha(col, alpha)), null, geo);
        }

        private static void DrawGlowOrb(DrawingContext dc, double cx, double cy, double rx, double ry, Color col, double alpha)
        {
            if (alpha <= 0.01 || rx <= 0.5 || ry <= 0.5) return;
            RadialGradientBrush rg = new RadialGradientBrush();
            rg.GradientStops.Add(new GradientStop(WithAlpha(ColWhite, alpha), 0.0));
            rg.GradientStops.Add(new GradientStop(WithAlpha(col, alpha * 0.62), 0.34));
            rg.GradientStops.Add(new GradientStop(WithAlpha(col, 0.0), 1.0));
            dc.DrawEllipse(rg, null, new Point(cx, cy), rx, ry);
        }

        private static void DrawSoftAuraCushion(DrawingContext dc, double cx, double cy, double rx, double ry, Color col, double alpha)
        {
            if (alpha <= 0.005 || rx <= 1.0 || ry <= 1.0) return;
            RadialGradientBrush rg = new RadialGradientBrush();
            rg.GradientStops.Add(new GradientStop(WithAlpha(col, alpha), 0.0));
            rg.GradientStops.Add(new GradientStop(WithAlpha(col, alpha * 0.48), 0.52));
            rg.GradientStops.Add(new GradientStop(WithAlpha(col, 0.0), 1.0));
            dc.DrawEllipse(rg, null, new Point(cx, cy), rx, ry);
        }

        private static void DrawCometOrb(DrawingContext dc, double headX, double headY, double tailLen, bool movingRight, Color col, double alpha)
        {
            if (alpha <= 0.01) return;
            double dir = movingRight ? -1.0 : 1.0;
            double tailEndX = headX + dir * tailLen;

            DrawSoftAuraCushion(dc, headX, headY, 68.0, 42.0, ColAuraDark, alpha * 0.24);

            LinearGradientBrush tailBrush = new LinearGradientBrush(
                WithAlpha(ColWhite, alpha * 0.94), WithAlpha(col, 0.0),
                movingRight ? new Point(1, 0.5) : new Point(0, 0.5),
                movingRight ? new Point(0, 0.5) : new Point(1, 0.5));
            tailBrush.GradientStops.Add(new GradientStop(WithAlpha(col, alpha * 0.76), 0.24));
            tailBrush.GradientStops.Add(new GradientStop(WithAlpha(col, alpha * 0.24), 0.64));

            double minX = Math.Min(headX, tailEndX);
            double w = Math.Abs(tailEndX - headX);
            dc.DrawRoundedRectangle(tailBrush, null, new Rect(minX, headY - 11.0, w, 22.0), 11.0, 11.0);
            dc.DrawRoundedRectangle(tailBrush, null, new Rect(minX, headY - 3.0, w, 6.0), 3.0, 3.0);

            DrawGlowOrb(dc, headX, headY, 52.0, 30.0, col, alpha * 0.88);
            DrawGlowOrb(dc, headX, headY, 18.0, 18.0, ColWhite, alpha);
            DrawStar4(dc, headX, headY, 42.0, 18.0, ColWhite, alpha * 0.94);
        }

        private void OnRenderFrame(object sender, EventArgs e)
        {
            double t = _clock.Elapsed.TotalSeconds * _timeScale;

            if (t >= 2.80)
            {
                LaunchAntigravityIfNeeded();
            }
            if (t >= BaseDuration)
            {
                SafeClose();
                return;
            }

            double exitP = EaseOutCubic(Clamp01((t - 5.50) / 0.70));
            double masterAlpha = 1.0 - exitP;
            double exitLiftY = -16.0 * exitP;
            double exitScale = 1.0 + 0.025 * exitP;

            double cx = WinW * 0.5;
            double cy = WinH * 0.5;
            double dpi = VisualTreeHelper.GetDpi(this).PixelsPerDip;

            using (DrawingContext dc = _host.RenderOpen())
            {
                dc.PushOpacity(masterAlpha);

                TransformGroup exitTf = new TransformGroup();
                exitTf.Children.Add(new ScaleTransform(exitScale, exitScale, cx, cy));
                exitTf.Children.Add(new TranslateTransform(0.0, exitLiftY));
                dc.PushTransform(exitTf);

                // STAGE 3: Pure transparent cutout character on right (closed eyes -> awakened open eyes)
                if (t >= 2.85 && _charClosed != null && _charOpen != null)
                {
                    double charIn = EaseOutExpo(Clamp01((t - 2.85) / 1.10));
                    double eyeOpenP = EaseOutCubic(Clamp01((t - 4.10) / 0.36));
                    double idleFloat = Math.Sin((t - 2.85) * 1.65) * 3.5 * charIn;

                    double artW = 1040.0 * (1.04 - 0.04 * charIn);
                    double artH = artW * (720.0 / 1280.0);
                    double dx = (WinW - artW) * 0.5 + 32.0 + (1.0 - charIn) * 34.0;
                    double dy = (WinH - artH) * 0.5 + 10.0 + idleFloat;

                    DrawSoftAuraCushion(dc, dx + artW * 0.74, dy + artH * 0.46, 235.0, 245.0, ColViolet, charIn * 0.14);
                    DrawSoftAuraCushion(dc, dx + artW * 0.58, dy + artH * 0.40, 125.0, 125.0, ColCyan, charIn * (0.14 + 0.12 * eyeOpenP));

                    if (eyeOpenP < 0.999)
                    {
                        dc.PushOpacity(charIn * (1.0 - eyeOpenP * 0.85));
                        dc.DrawImage(_charClosed, new Rect(dx, dy, artW, artH));
                        dc.Pop();
                    }
                    if (eyeOpenP > 0.001)
                    {
                        dc.PushOpacity(charIn * eyeOpenP);
                        dc.DrawImage(_charOpen, new Rect(dx, dy, artW, artH));
                        dc.Pop();
                    }

                    if (t >= 4.08 && t <= 5.45)
                    {
                        double egIn = EaseOutExpo(Clamp01((t - 4.08) / 0.24));
                        double egOut = 1.0 - EaseOutCubic(Clamp01((t - 4.42) / 0.95));
                        double eg = egIn * egOut;
                        if (eg > 0.01)
                        {
                            double eyeLX = dx + artW * 0.695;
                            double eyeLY = dy + artH * 0.324;
                            double eyeRX = dx + artW * 0.747;
                            double eyeRY = dy + artH * 0.327;
                            DrawGlowOrb(dc, eyeLX, eyeLY, 24.0, 24.0, ColCyan, eg * 0.85);
                            DrawGlowOrb(dc, eyeRX, eyeRY, 24.0, 24.0, ColCyan, eg * 0.85);
                            DrawStar4(dc, eyeLX, eyeLY, 38.0 * egIn, 13.0 * egIn, ColWhite, eg * 0.95);
                            DrawStar4(dc, eyeRX, eyeRY, 38.0 * egIn, 13.0 * egIn, ColWhite, eg * 0.95);
                        }
                    }

                    double prismX = dx + artW * 0.582;
                    double prismY = dy + artH * 0.400;
                    double prismEnergy = charIn * (0.45 + 0.55 * eyeOpenP);
                    double pulse = 0.5 + 0.5 * Math.Sin(t * 2.6);

                    DrawGlowOrb(dc, prismX, prismY, 64.0, 64.0, ColCyan, prismEnergy * (0.28 + 0.24 * pulse));

                    double[] rxs = new double[] { artW * 0.074, artW * 0.060 };
                    double[] rys = new double[] { artH * 0.028, artH * 0.024 };
                    double[] tilts = new double[] { -0.35, 0.31 };
                    double[] speeds = new double[] { 2.0, -1.65 };
                    Color[] oCols = new Color[] { ColCyan, ColViolet };

                    for (int oi = 0; oi < 2; oi++)
                    {
                        double ct = Math.Cos(tilts[oi]);
                        double st = Math.Sin(tilts[oi]);
                        double dir = Math.Sign(speeds[oi]);
                        for (int k = 0; k < 8; k++)
                        {
                            double ang = t * speeds[oi] - k * 0.13 * dir;
                            double ex = rxs[oi] * Math.Cos(ang);
                            double ey = rys[oi] * Math.Sin(ang);
                            double ox = prismX + ex * ct - ey * st;
                            double oy = prismY + ex * st + ey * ct;
                            double fade = Math.Pow(1.0 - k / 8.0, 1.7);
                            double rad = (k == 0) ? 3.8 : (2.3 * fade + 0.7);
                            Color c = (k == 0) ? ColWhite : oCols[oi];
                            dc.DrawEllipse(new SolidColorBrush(WithAlpha(c, prismEnergy * fade * 0.94)), null, new Point(ox, oy), rad, rad);
                        }
                    }

                    double[,] spks = new double[,]
                    {
                        { 0.781, 0.228, 15.0, 0.4 },
                        { 0.725, 0.525, 13.0, 2.0 },
                        { 0.582, 0.400, 18.0, 0.0 },
                        { 0.915, 0.290, 11.0, 3.2 }
                    };
                    for (int si = 0; si < 4; si++)
                    {
                        double tw = Math.Pow(0.5 + 0.5 * Math.Sin(t * 2.5 + spks[si, 3]), 2.1);
                        double sx = dx + artW * spks[si, 0];
                        double sy = dy + artH * spks[si, 1];
                        double arm = spks[si, 2] * (0.55 + 0.65 * tw);
                        DrawStar4(dc, sx, sy, arm, arm, (si % 2 == 0) ? ColWhite : ColCyan, prismEnergy * (0.22 + 0.78 * tw));
                    }
                }

                // STAGE 3B: Feathered vertical aurora starlight beam divider
                if (t >= 3.35 && t <= 5.45)
                {
                    double beamX = WinW * 0.505;
                    double beamIn = EaseOutExpo(Clamp01((t - 3.35) / 0.60));
                    double beamOut = 1.0 - EaseOutCubic(Clamp01((t - 4.65) / 0.80));
                    double awakenBoost = Math.Exp(-Math.Pow((t - 4.14) / 0.22, 2.0));
                    double ba = beamIn * beamOut * (0.32 + 0.68 * awakenBoost);

                    if (ba > 0.01)
                    {
                        double halfH = 235.0 * beamIn;
                        DrawGlowOrb(dc, beamX, cy - 10.0, 22.0, halfH, ColCyan, ba * 0.65);
                        DrawGlowOrb(dc, beamX, cy - 10.0, 2.2, halfH * 0.92, ColWhite, ba * 0.95);
                        if (awakenBoost > 0.04)
                        {
                            DrawStar4(dc, beamX, cy - 25.0, 66.0 * awakenBoost, 155.0 * awakenBoost, ColWhite, awakenBoost * 0.88);
                        }
                    }
                }

                // STAGE 1: Unhurried twin comet orbs converging & colliding at center
                double collideT = 1.55;
                if (t >= 0.06 && t <= collideT + 0.10)
                {
                    double p = Clamp01((t - 0.06) / (collideT - 0.06));
                    double move = 0.45 * EaseInOutCubic(p) + 0.55 * (p * p * p);
                    double fadeIn = EaseOutCubic(Clamp01((t - 0.06) / 0.35));
                    double orbAlpha = (t <= collideT) ? fadeIn : Clamp01(1.0 - (t - collideT) / 0.10);

                    double startOffset = WinW * 0.44;
                    double curDist = startOffset * (1.0 - move);
                    double tailLen = 110.0 + 165.0 * p;

                    DrawCometOrb(dc, cx - curDist, cy, tailLen, true, ColCyan, orbAlpha);
                    DrawCometOrb(dc, cx + curDist, cy, tailLen, false, ColViolet, orbAlpha);
                }

                // STAGE 1B: Collision burst & ripples
                if (t >= 1.52 && t <= 2.90)
                {
                    double bt = Clamp01((t - 1.52) / 1.32);
                    double exp = EaseOutExpo(bt);

                    double flashA = Math.Max(0.0, 1.0 - bt * 2.0);
                    if (flashA > 0.01)
                    {
                        DrawSoftAuraCushion(dc, cx, cy, 180.0 + exp * 120.0, 120.0 + exp * 80.0, ColAuraDark, flashA * 0.25);
                        DrawGlowOrb(dc, cx, cy, 130.0 + exp * 210.0, 95.0 + exp * 150.0, ColCyan, flashA * 0.95);
                        DrawStar4(dc, cx, cy, 290.0 * (0.2 + exp), 165.0 * (0.2 + exp * 0.72), ColWhite, flashA);
                    }

                    double r1 = 20.0 + exp * 310.0;
                    dc.DrawEllipse(null, new Pen(new SolidColorBrush(WithAlpha(ColCyan, (1.0 - bt) * 0.88)), Math.Max(0.7, 3.8 * (1.0 - bt))), new Point(cx, cy), r1, r1);
                    double bt2 = Clamp01((t - 1.60) / 1.28);
                    double r2 = 16.0 + EaseOutExpo(bt2) * 355.0;
                    dc.DrawEllipse(null, new Pen(new SolidColorBrush(WithAlpha(ColViolet, (1.0 - bt2) * 0.76)), Math.Max(0.6, 2.6 * (1.0 - bt2))), new Point(cx, cy), r2, r2);

                    for (int i = 0; i < _sparks.Count; i++)
                    {
                        BurstSpark sp = _sparks[i];
                        double dist = exp * 310.0 * sp.Speed;
                        double sx = cx + Math.Cos(sp.Angle) * dist;
                        double sy = cy + Math.Sin(sp.Angle) * dist;
                        double rad = sp.Size * (1.0 - bt * 0.65);
                        dc.DrawEllipse(new SolidColorBrush(WithAlpha(HueColor(sp.Hue), (1.0 - bt) * 0.92)), null, new Point(sx, sy), rad, rad);
                    }
                }

                // STAGE 2: Center-outward reveal of transparent "Antigravity" art typography -> glide left
                if (t >= 1.62 && _logoArt != null)
                {
                    double revealP = EaseOutCubic(Clamp01((t - 1.62) / 1.38));
                    double shiftP = EaseInOutCubic(Clamp01((t - 2.95) / 1.15));

                    double logoW = 560.0 - 90.0 * shiftP;
                    double aspect = (double)_logoArt.PixelHeight / (double)_logoArt.PixelWidth;
                    double logoH = logoW * aspect;

                    double targetCenterX = WinW * 0.275;
                    double logoCenterX = cx + (targetCenterX - cx) * shiftP;
                    double logoCenterY = cy + 8.0 * shiftP + Math.Sin(t * 1.8) * 2.2 * shiftP;

                    Rect logoRect = new Rect(logoCenterX - logoW * 0.5, logoCenterY - logoH * 0.5, logoW, logoH);

                    DrawSoftAuraCushion(dc, logoCenterX, logoCenterY, logoW * 0.56 * revealP, logoH * 0.72, ColAuraDark, Clamp01(revealP * 1.2) * 0.34);
                    DrawSoftAuraCushion(dc, logoCenterX, logoCenterY, logoW * 0.50 * revealP, logoH * 0.58, ColBlue, Clamp01(revealP * 1.2) * 0.12);

                    double halfReveal = (logoW * 0.54) * revealP;
                    RectangleGeometry revealClip = new RectangleGeometry(
                        new Rect(logoCenterX - halfReveal, logoRect.Top - 24.0, halfReveal * 2.0, logoH + 48.0));

                    dc.PushClip(revealClip);
                    dc.PushOpacity(Clamp01(revealP * 1.35));
                    dc.DrawImage(_logoArt, logoRect);
                    dc.Pop();
                    dc.Pop();

                    if (revealP > 0.01 && revealP < 0.995)
                    {
                        double edgeA = Math.Sin(Math.PI * revealP) * 0.95;
                        double lx = logoCenterX - halfReveal;
                        double rx = logoCenterX + halfReveal;
                        DrawGlowOrb(dc, lx, logoCenterY, 28.0, 58.0, ColCyan, edgeA * 0.85);
                        DrawGlowOrb(dc, rx, logoCenterY, 28.0, 58.0, ColViolet, edgeA * 0.85);
                        DrawStar4(dc, lx, logoCenterY, 50.0, 28.0, ColWhite, edgeA);
                        DrawStar4(dc, rx, logoCenterY, 50.0, 28.0, ColWhite, edgeA);
                    }

                    double hudA = EaseOutCubic(Clamp01((t - 2.45) / 0.75));
                    if (hudA > 0.01)
                    {
                        string subLine = (t < 4.10) ? "ZERO-GRAVITY CORE // AWAKENING..." : "ZERO-GRAVITY STARLIGHT ENGINE // ONLINE";
                        FormattedText ftShadow = new FormattedText(
                            subLine, CultureInfo.InvariantCulture, FlowDirection.LeftToRight,
                            _monoFace, 12.0, new SolidColorBrush(WithAlpha(ColAuraDark, hudA * 0.85)), dpi);
                        FormattedText ftSub = new FormattedText(
                            subLine, CultureInfo.InvariantCulture, FlowDirection.LeftToRight,
                            _monoFace, 12.0, new SolidColorBrush(WithAlpha(ColCyan, hudA * 0.95)), dpi);
                        double tx = logoCenterX - ftSub.Width * 0.5;
                        double ty = logoRect.Bottom + 8.0;
                        dc.DrawText(ftShadow, new Point(tx + 1.0, ty + 1.2));
                        dc.DrawText(ftSub, new Point(tx, ty));
                    }
                }

                // Ambient rising zero-gravity stardust floating over desktop
                double dustMaster = EaseOutCubic(Clamp01((t - 1.55) / 1.0));
                if (dustMaster > 0.01)
                {
                    for (int i = 0; i < _dust.Count; i++)
                    {
                        FloatDust d = _dust[i];
                        double yn = (d.Y - t * d.Speed) % 1.0;
                        if (yn < 0.0) yn += 1.0;
                        double da = Math.Sin(Math.PI * yn) * dustMaster * 0.78;
                        double fx = d.X * WinW + Math.Sin(t * 1.2 + d.Phase) * 10.0;
                        double fy = yn * WinH;
                        if (d.IsDiamond)
                        {
                            DrawStar4(dc, fx, fy, d.Radius * 3.2, d.Radius * 3.2, HueColor(d.Hue), da);
                        }
                        else
                        {
                            dc.DrawEllipse(new SolidColorBrush(WithAlpha(HueColor(d.Hue), da)), null, new Point(fx, fy), d.Radius, d.Radius);
                        }
                    }
                }

                dc.Pop();
                dc.Pop();
            }
        }
    }

    internal static class Program
    {
        private static string DetectDefaultTargetExe()
        {
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string p1 = Path.Combine(localAppData, @"Programs\antigravity\Antigravity.exe");
            if (File.Exists(p1)) return p1;

            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string p2 = Path.Combine(progFiles, @"Antigravity\Antigravity.exe");
            if (File.Exists(p2)) return p2;

            return p1;
        }

        [STAThread]
        public static void Main(string[] args)
        {
            bool previewOnly = false;
            string targetExe = null;
            double durationSeconds = 6.20;

            if (args != null)
            {
                for (int i = 0; i < args.Length; i++)
                {
                    if (string.Equals(args[i], "--preview", StringComparison.OrdinalIgnoreCase))
                    {
                        previewOnly = true;
                    }
                    else if (string.Equals(args[i], "--target", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    {
                        targetExe = args[++i];
                    }
                    else if (string.Equals(args[i], "--duration", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    {
                        double parsed;
                        if (double.TryParse(args[++i], NumberStyles.Float, CultureInfo.InvariantCulture, out parsed))
                        {
                            durationSeconds = parsed;
                        }
                    }
                }
            }

            if (string.IsNullOrEmpty(targetExe))
            {
                targetExe = DetectDefaultTargetExe();
            }

            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            Application app = new Application();
            app.ShutdownMode = ShutdownMode.OnMainWindowClose;
            SplashWindow win = new SplashWindow(previewOnly, targetExe, baseDir, durationSeconds);
            app.Run(win);
        }
    }
}
