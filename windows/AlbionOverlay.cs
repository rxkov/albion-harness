using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Globalization;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

namespace AlbionOverlay
{
    public static class Native
    {
        public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
        [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr lParam);
        [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder sb, int max);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr hWnd, StringBuilder sb, int max);
        [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
        [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hWnd, out RECT rect);
        [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
        [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hWnd, ref POINT pt);
        [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr hWnd, int index);
        [DllImport("user32.dll")] public static extern int SetWindowLong(IntPtr hWnd, int index, int value);
        [DllImport("user32.dll")] public static extern bool SetWindowDisplayAffinity(IntPtr hWnd, uint affinity);
        [DllImport("user32.dll")] public static extern bool RegisterHotKey(IntPtr hWnd, int id, uint mods, uint vk);
        [DllImport("user32.dll")] public static extern bool UnregisterHotKey(IntPtr hWnd, int id);
        [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();

        [DllImport("user32.dll", SetLastError = true)]
        public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
        public static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);
        public const uint SWP_NOMOVE = 0x0002;
        public const uint SWP_NOSIZE = 0x0001;
        public const uint SWP_NOACTIVATE = 0x0010;
        public const uint SWP_SHOWWINDOW = 0x0040;

        [StructLayout(LayoutKind.Sequential)]
        public struct RECT { public int Left, Top, Right, Bottom; }
        [StructLayout(LayoutKind.Sequential)]
        public struct POINT { public int X, Y; }

        public const int GWL_EXSTYLE = -20;
        public const int WS_EX_TRANSPARENT = 0x20;
        public const int WS_EX_TOOLWINDOW = 0x80;
        public const int WS_EX_LAYERED = 0x80000;
        public const int WS_EX_NOACTIVATE = 0x08000000;
        public const uint WDA_EXCLUDEFROMCAPTURE = 0x00000011;
        public const uint MOD_CONTROL = 0x0002;
        public const uint MOD_SHIFT = 0x0004;
        public const uint MOD_NOREPEAT = 0x4000;
        public const int WM_HOTKEY = 0x0312;
    }

    public static class GameFind
    {
        public static IntPtr Find()
        {
            HashSet<int> pids = new HashSet<int>();
            foreach (string name in new string[] { "Albion-Online", "Albion-Online_BE", "Albion Online" })
            {
                try
                {
                    foreach (Process p in Process.GetProcessesByName(name)) pids.Add(p.Id);
                }
                catch { }
            }
            if (pids.Count == 0) return IntPtr.Zero;
            IntPtr best = IntPtr.Zero;
            int bestArea = 0;
            Native.EnumWindows(delegate(IntPtr h, IntPtr l)
            {
                if (!Native.IsWindowVisible(h)) return true;
                uint pid;
                Native.GetWindowThreadProcessId(h, out pid);
                if (!pids.Contains((int)pid)) return true;
                StringBuilder cls = new StringBuilder(256);
                Native.GetClassName(h, cls, cls.Capacity);
                if (cls.ToString() != "UnityWndClass")
                {
                    StringBuilder tb = new StringBuilder(256);
                    Native.GetWindowText(h, tb, tb.Capacity);
                    if (tb.ToString().IndexOf("Albion", StringComparison.OrdinalIgnoreCase) < 0) return true;
                }
                Native.RECT rc;
                if (!Native.GetClientRect(h, out rc)) return true;
                int w = rc.Right - rc.Left;
                int hh = rc.Bottom - rc.Top;
                if (w < 640 || hh < 480) return true;
                if (w * hh > bestArea) { bestArea = w * hh; best = h; }
                return true;
            }, IntPtr.Zero);
            return best;
        }

        public static Rectangle ClientOnScreen(IntPtr hwnd)
        {
            if (hwnd == IntPtr.Zero) return Rectangle.Empty;
            Native.RECT rc;
            if (!Native.GetClientRect(hwnd, out rc)) return Rectangle.Empty;
            Native.POINT pt = new Native.POINT();
            pt.X = 0;
            pt.Y = 0;
            if (!Native.ClientToScreen(hwnd, ref pt)) return Rectangle.Empty;
            return new Rectangle(pt.X, pt.Y, rc.Right - rc.Left, rc.Bottom - rc.Top);
        }
    }

    public class Harness
    {
        private readonly string _base;
        private readonly string _token;
        private readonly JavaScriptSerializer _ser = new JavaScriptSerializer();

        public Harness(string baseUrl, string token)
        {
            _base = (baseUrl ?? "").TrimEnd('/');
            _token = (token ?? "").Trim();
            _ser.MaxJsonLength = int.MaxValue;
            _ser.RecursionLimit = 200;
        }

        public string Base { get { return _base; } }

        public Dictionary<string, object> Post(string path, object body, int timeoutMs)
        {
            string json = _ser.Serialize(body);
            byte[] data = Encoding.UTF8.GetBytes(json);
            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(_base + path);
            req.Method = "POST";
            req.ContentType = "application/json; charset=utf-8";
            req.Timeout = timeoutMs;
            req.ReadWriteTimeout = timeoutMs;
            req.UserAgent = "AlbionOverlay/3.0";
            if (_token.Length > 0) req.Headers["X-Harness-Token"] = _token;
            using (Stream rs = req.GetRequestStream()) rs.Write(data, 0, data.Length);
            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
            using (StreamReader sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
            {
                return _ser.Deserialize<Dictionary<string, object>>(sr.ReadToEnd());
            }
        }

        public object Get(string path, int timeoutMs)
        {
            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(_base + path);
            req.Method = "GET";
            req.Timeout = timeoutMs;
            req.ReadWriteTimeout = timeoutMs;
            req.UserAgent = "AlbionOverlay/3.0";
            if (_token.Length > 0) req.Headers["X-Harness-Token"] = _token;
            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
            using (StreamReader sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
            {
                return _ser.DeserializeObject(sr.ReadToEnd());
            }
        }
    }

    public class OcrLine
    {
        public string Text = "";
        public int X, Y, W, H;
        public Rectangle Rect { get { return new Rectangle(X, Y, W, H); } }
    }

    public class Ann
    {
        public Rectangle Rect;
        public string Kind = "";
        public string Title = "";
        public string Body = "";
        public Color Color = Color.FromArgb(240, 204, 102);
    }

    public class Meta
    {
        public string Player = "";
        public string Map = "";
        public string OpenUi = "none";
        public string City = "";
        public string ItemQuery = "";
        public string ItemId = "";
        public string HoveredItem = "";
        public string Action = "check";
        public string Advice = "";
        public string Translation = "";
    }

    public class Hud
    {
        public long Gold = 0;
        public bool HasSell = false;
        public string SellCity = "";
        public long SellPrice = 0;
        public bool HasBuy = false;
        public string BuyCity = "";
        public long BuyPrice = 0;
        public bool HasFlip = false;
        public string FlipBuy = "";
        public string FlipSell = "";
        public long FlipProfit = 0;
        public double FlipRoi = 0;
        public bool HasPlayer = false;
        public string PlayerName = "";
        public long PlayerIp = 0;
        public long PlayerValue = 0;
        public bool HasDanger = false;
        public int DangerScore = 0;
        public string DangerLevel = "";
        public string DangerReason = "";
        public string Advice = "";
    }

    public class Snapshot
    {
        public string Status = "iniciando...";
        public string City = "";
        public string Item = "";
        public List<OcrLine> Lines = new List<OcrLine>();
        public List<Ann> Anns = new List<Ann>();
        public Meta Meta = new Meta();
        public Hud Hud = new Hud();
        public Rectangle Game = Rectangle.Empty;
        public Rectangle ChatRect = Rectangle.Empty;
        public string Translation = "";
    }

    public class Row
    {
        public string Text;
        public Font Font;
        public Color Color;
        public bool Wrap;
        public Row(string text, Font font, Color color, bool wrap)
        {
            Text = text; Font = font; Color = color; Wrap = wrap;
        }
    }

    public class OverlayForm : Form
    {
        private const int HotkeyToggle = 1;
        private const int HotkeyClick = 2;
        private const int HotkeyDebug = 3;
        private const int HotkeyHud = 4;
        private const int HotkeyExit = 5;
        private static readonly Color KeyColor = Color.FromArgb(1, 2, 3);
        private static readonly Color ColGold = Color.FromArgb(240, 204, 102);
        private static readonly Color ColMuted = Color.FromArgb(150, 160, 175);
        private static readonly Color ColSky = Color.FromArgb(127, 211, 255);
        private static readonly Color ColGood = Color.FromArgb(130, 220, 150);
        private static readonly Color ColWarn = Color.FromArgb(245, 150, 90);
        private static readonly Color ColPanel = Color.FromArgb(228, 10, 14, 18);

        private readonly Harness _http;
        private readonly string _workDir;
        private readonly string _ocrScript;
        private readonly int _intervalSec;
        private readonly object _sync = new object();
        private Snapshot _snap = new Snapshot();
        private readonly Font _fontTitle = new Font("Segoe UI", 9.5f, FontStyle.Bold);
        private readonly Font _fontBold = new Font("Consolas", 8.5f, FontStyle.Bold);
        private readonly Font _font = new Font("Consolas", 8.5f, FontStyle.Regular);
        private readonly Font _fontSmall = new Font("Consolas", 7.5f, FontStyle.Regular);

        private volatile bool _stop = false;
        private Thread _worker;
        private System.Windows.Forms.Timer _timer;
        private bool _visible = true;
        private bool _clickThrough = true;
        private bool _showDebug = false;
        private bool _showHud = true;
        private bool _wdaOk = false;
        private bool _hudShown = false;
        private readonly bool _preview;
        private int _analyzing = 0;
        private int _trBusy = 0;
        private int _hudBusy = 0;
        private string _lastAnalyzeHash = "";
        private DateTime _lastAnalyzeAt = DateTime.MinValue;
        private string _chatText = "";
        private string _translation = "";
        private string _translationFor = "";
        private string _hudKey = "";
        private DateTime _lastHudAt = DateTime.MinValue;
        private Dictionary<string, string> _itemCache = new Dictionary<string, string>();

        public OverlayForm(Harness http, string workDir, int intervalSec, bool preview)
        {
            _http = http;
            _workDir = workDir;
            _preview = preview;
            _ocrScript = Path.Combine(workDir, "ocr_json.ps1");
            _intervalSec = Math.Max(2, intervalSec);
            SetStyle(ControlStyles.OptimizedDoubleBuffer | ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint, true);
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            TopMost = true;
            StartPosition = FormStartPosition.Manual;
            BackColor = KeyColor;
            TransparencyKey = KeyColor;
            Text = "Albion Harness Overlay";
            Bounds = new Rectangle(0, 0, 640, 360);
            Load += OnLoad;
            FormClosed += delegate
            {
                _stop = true;
                try { _timer.Stop(); } catch { }
                for (int i = 1; i <= 5; i++) { try { Native.UnregisterHotKey(Handle, i); } catch { } }
            };
        }

        protected override bool ShowWithoutActivation
        {
            get { return true; }
        }

        protected override CreateParams CreateParams
        {
            get
            {
                CreateParams cp = base.CreateParams;
                cp.ExStyle |= Native.WS_EX_LAYERED | Native.WS_EX_TRANSPARENT | Native.WS_EX_TOOLWINDOW | Native.WS_EX_NOACTIVATE;
                return cp;
            }
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            try { _wdaOk = Native.SetWindowDisplayAffinity(Handle, Native.WDA_EXCLUDEFROMCAPTURE); } catch { _wdaOk = false; }
        }

        private void OnLoad(object sender, EventArgs e)
        {
            RegisterHotkey(HotkeyToggle, Keys.O);
            RegisterHotkey(HotkeyClick, Keys.T);
            RegisterHotkey(HotkeyDebug, Keys.B);
            RegisterHotkey(HotkeyHud, Keys.H);
            RegisterHotkey(HotkeyExit, Keys.X);
            _timer = new System.Windows.Forms.Timer();
            _timer.Interval = 300;
            _timer.Tick += delegate { SyncWindow(); };
            _timer.Start();
            SyncWindow();
            _worker = new Thread(WorkerLoop);
            _worker.IsBackground = true;
            _worker.Start();
        }

        private void RegisterHotkey(int id, Keys key)
        {
            try
            {
                Native.RegisterHotKey(Handle, id, Native.MOD_CONTROL | Native.MOD_SHIFT | Native.MOD_NOREPEAT, (uint)key);
            }
            catch { }
        }

        protected override void WndProc(ref Message m)
        {
            if (m.Msg == Native.WM_HOTKEY)
            {
                int id = m.WParam.ToInt32();
                if (id == HotkeyToggle)
                {
                    _visible = !_visible;
                    SyncWindow();
                }
                else if (id == HotkeyClick)
                {
                    _clickThrough = !_clickThrough;
                    ApplyExStyle();
                }
                else if (id == HotkeyDebug)
                {
                    _showDebug = !_showDebug;
                    Invalidate();
                }
                else if (id == HotkeyHud)
                {
                    _showHud = !_showHud;
                    Invalidate();
                }
                else if (id == HotkeyExit)
                {
                    Close();
                }
                m.Result = IntPtr.Zero;
                return;
            }
            base.WndProc(ref m);
        }

        private void ApplyExStyle()
        {
            if (!IsHandleCreated) return;
            int ex = Native.GetWindowLong(Handle, Native.GWL_EXSTYLE);
            ex |= Native.WS_EX_LAYERED | Native.WS_EX_TOOLWINDOW;
            if (_clickThrough) ex |= Native.WS_EX_TRANSPARENT | Native.WS_EX_NOACTIVATE;
            else ex &= ~(Native.WS_EX_TRANSPARENT | Native.WS_EX_NOACTIVATE);
            Native.SetWindowLong(Handle, Native.GWL_EXSTYLE, ex);
        }

        private void ForceTopMost()
        {
            try
            {
                Native.SetWindowPos(
                    Handle, Native.HWND_TOPMOST, 0, 0, 0, 0,
                    Native.SWP_NOMOVE | Native.SWP_NOSIZE | Native.SWP_NOACTIVATE | Native.SWP_SHOWWINDOW);
            }
            catch { }
        }

        private void SyncWindow()
        {
            IntPtr hwnd = GameFind.Find();
            Rectangle rc = GameFind.ClientOnScreen(hwnd);
            bool hasGame = hwnd != IntPtr.Zero && rc.Width >= 200 && rc.Height >= 200;
            if (!hasGame)
            {
                lock (_sync) { _snap.Game = Rectangle.Empty; }
                if (Visible) Hide();
                return;
            }
            if (Bounds != rc) Bounds = rc;
            if (_visible)
            {
                if (!Visible) Show();
                ForceTopMost();
            }
            else if (Visible)
            {
                Hide();
            }
        }

        private void InvalidateSafe()
        {
            try
            {
                if (IsHandleCreated && !IsDisposed) BeginInvoke(new MethodInvoker(delegate { Invalidate(); }));
            }
            catch { }
        }

        private void WorkerLoop()
        {
            while (!_stop)
            {
                try { WorkerOnce(); }
                catch (Exception ex) { SetStatus("erro: " + Short(ex.Message, 80)); }
                for (int i = 0; i < _intervalSec * 10 && !_stop; i++) Thread.Sleep(100);
            }
        }

        private void WorkerOnce()
        {
            IntPtr hwnd = GameFind.Find();
            Rectangle rc = GameFind.ClientOnScreen(hwnd);
            if (hwnd == IntPtr.Zero || rc.Width < 200 || rc.Height < 200)
            {
                SetStatus("aguardando Albion Online...");
                PushState();
                return;
            }
            string png = Path.Combine(_workDir, "cap.png");
            string json = Path.Combine(_workDir, "ocr.json");
            try { if (File.Exists(json)) File.Delete(json); } catch { }
            CaptureToPng(rc, png);
            string err;
            List<OcrLine> lines = RunOcr(png, json, out err);
            if (lines == null)
            {
                SetStatus("OCR falhou: " + Short(err, 70));
                PushState();
                return;
            }
            string text = JoinText(lines);
            string city = DetectCity(lines);
            lock (_sync)
            {
                _snap.Lines = lines;
                _snap.Game = rc;
                if (city.Length > 0) _snap.City = city;
                _snap.Status = "OCR " + lines.Count + " linhas · " + DateTime.Now.ToString("HH:mm:ss") + (_wdaOk ? "" : " · captura sem filtro");
            }
            UpdateChat(lines, rc);
            MaybeAnalyze(lines, text, city, rc);
            InvalidateSafe();
            PushState();
            if (_preview) { try { SavePreview(); } catch { } }
        }

        private void SetStatus(string status)
        {
            lock (_sync) { _snap.Status = status; }
            InvalidateSafe();
        }

        private static void CaptureToPng(Rectangle rc, string path)
        {
            using (Bitmap bmp = new Bitmap(rc.Width, rc.Height, PixelFormat.Format24bppRgb))
            using (Graphics g = Graphics.FromImage(bmp))
            {
                g.CopyFromScreen(rc.Left, rc.Top, 0, 0, new Size(rc.Width, rc.Height), CopyPixelOperation.SourceCopy);
                bmp.Save(path, ImageFormat.Png);
            }
        }

        private List<OcrLine> RunOcr(string png, string json, out string error)
        {
            error = "";
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo();
                psi.FileName = "powershell.exe";
                psi.Arguments = "-NoProfile -ExecutionPolicy Bypass -File \"" + _ocrScript + "\" -Image \"" + png + "\" -Out \"" + json + "\"";
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                psi.RedirectStandardOutput = true;
                psi.RedirectStandardError = true;
                using (Process p = Process.Start(psi))
                {
                    if (!p.WaitForExit(30000))
                    {
                        try { p.Kill(); } catch { }
                        error = "timeout OCR";
                        return null;
                    }
                    if (!File.Exists(json))
                    {
                        error = Short(p.StandardError.ReadToEnd(), 120);
                        if (error.Length == 0) error = "sem saida OCR";
                        return null;
                    }
                }
                string raw = File.ReadAllText(json, Encoding.UTF8);
                JavaScriptSerializer ser = new JavaScriptSerializer();
                ser.MaxJsonLength = int.MaxValue;
                Dictionary<string, object> doc = ser.Deserialize<Dictionary<string, object>>(raw);
                List<OcrLine> lines = new List<OcrLine>();
                object[] arr = A(doc, "lines");
                if (arr != null)
                {
                    foreach (object o in arr)
                    {
                        Dictionary<string, object> d = o as Dictionary<string, object>;
                        if (d == null) continue;
                        OcrLine l = new OcrLine();
                        l.Text = S(d, "text");
                        l.X = (int)L(d, "x");
                        l.Y = (int)L(d, "y");
                        l.W = (int)L(d, "w");
                        l.H = (int)L(d, "h");
                        if (l.Text.Trim().Length > 0) lines.Add(l);
                    }
                }
                return lines;
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return null;
            }
        }

        private void UpdateChat(List<OcrLine> lines, Rectangle rc)
        {
            int W = rc.Width;
            int H = rc.Height;
            List<OcrLine> chat = new List<OcrLine>();
            foreach (OcrLine l in lines)
            {
                string t = l.Text;
                bool ts = Regex.IsMatch(t, @"\[\d{1,2}:\d{2}\]");
                bool chan = Regex.IsMatch(t, @"\b(Global|Party|Guild|Local|Alliance|Faction|Recruit|Whisper|Say|System)\b", RegexOptions.IgnoreCase);
                bool msg = t.IndexOf(':') >= 0 && l.X < W * 0.45 && l.Y > H * 0.45;
                if ((ts || chan || msg) && l.X < W * 0.55 && l.Y > H * 0.30) chat.Add(l);
            }
            Rectangle r = Rectangle.Empty;
            string chatText = "";
            if (chat.Count >= 2)
            {
                int x1 = int.MaxValue, y1 = int.MaxValue, x2 = 0, y2 = 0;
                foreach (OcrLine l in chat)
                {
                    if (l.X < x1) x1 = l.X;
                    if (l.Y < y1) y1 = l.Y;
                    if (l.X + l.W > x2) x2 = l.X + l.W;
                    if (l.Y + l.H > y2) y2 = l.Y + l.H;
                }
                r = new Rectangle(x1 - 10, y1 - 10, (x2 - x1) + 20, (y2 - y1) + 20);
                if (r.X < 0) r.X = 0;
                if (r.Y < 0) r.Y = 0;
                if (r.Right > W) r.Width = W - r.X;
                if (r.Bottom > H) r.Height = H - r.Y;
                if (r.Width < 120 || r.Height < 30) r = Rectangle.Empty;
                int start = Math.Max(0, chat.Count - 4);
                StringBuilder sb = new StringBuilder();
                for (int i = start; i < chat.Count; i++)
                {
                    if (sb.Length > 0) sb.Append("\n");
                    sb.Append(chat[i].Text);
                }
                chatText = sb.ToString();
            }
            bool newChat = false;
            lock (_sync)
            {
                if (_chatText != chatText)
                {
                    _chatText = chatText;
                    if (_translationFor != chatText) _translation = "";
                    newChat = true;
                }
                _snap.ChatRect = r;
                _snap.Translation = _translation;
                BuildAnnsLocked();
            }
            if (newChat && chatText.Length > 0 && r != Rectangle.Empty)
            {
                MaybeTranslate(chatText);
            }
        }

        private void BuildAnnsLocked()
        {
            List<Ann> anns = new List<Ann>();
            if (_snap.ChatRect != Rectangle.Empty && _translation.Length > 0 && _chatText.Length > 0)
            {
                Ann a = new Ann();
                a.Rect = _snap.ChatRect;
                a.Kind = "chat";
                a.Title = "CHAT";
                a.Body = "TR: " + Short(_translation.Replace("\r", " ").Replace("\n", " "), 120);
                a.Color = ColSky;
                anns.Add(a);
            }
            _snap.Anns = anns;
            _snap.Translation = _translation;
        }

        private void MaybeTranslate(string chatText)
        {
            if (chatText.Length == 0) return;
            if (Interlocked.CompareExchange(ref _trBusy, 1, 0) != 0) return;
            ThreadPool.QueueUserWorkItem(delegate
            {
                try
                {
                    Dictionary<string, object> body = new Dictionary<string, object>();
                    string src = chatText.Length > 600 ? chatText.Substring(chatText.Length - 600) : chatText;
                    body["text"] = src;
                    body["direction"] = "to_pt";
                    Dictionary<string, object> resp = _http.Post("/api/translate", body, 15000);
                    string tr = S(resp, "translation").Trim();
                    if (tr.Length > 0 && Normalize(tr) != Normalize(src))
                    {
                        lock (_sync)
                        {
                            _translation = tr;
                            _translationFor = chatText;
                            BuildAnnsLocked();
                            _snap.Status = "tradução ok · " + DateTime.Now.ToString("HH:mm:ss");
                        }
                        InvalidateSafe();
                        PushState();
                    }
                    else
                    {
                        lock (_sync) { _translationFor = chatText; }
                    }
                }
                catch (Exception ex)
                {
                    lock (_sync) { _translationFor = chatText; _snap.Status = "tradutor offline · " + Short(ex.Message, 40); }
                    InvalidateSafe();
                }
                finally { Interlocked.Exchange(ref _trBusy, 0); }
            });
        }

        private void MaybeAnalyze(List<OcrLine> lines, string text, string city, Rectangle rc)
        {
            if (text.Length == 0) return;
            string hash = text.Length + ":" + (text.Length > 140 ? text.Substring(0, 140) : text);
            DateTime now = DateTime.UtcNow;
            bool changed = hash != _lastAnalyzeHash;
            bool due = (now - _lastAnalyzeAt).TotalSeconds >= 15.0;
            bool changedDue = changed && (now - _lastAnalyzeAt).TotalSeconds >= 2.0;
            if (!(changedDue || due)) return;
            if (Interlocked.CompareExchange(ref _analyzing, 1, 0) != 0) return;
            _lastAnalyzeHash = hash;
            _lastAnalyzeAt = now;
            List<OcrLine> linesCopy = new List<OcrLine>(lines);
            string cityCopy = city;
            string textCopy = text.Length > 12000 ? text.Substring(0, 12000) : text;
            ThreadPool.QueueUserWorkItem(delegate
            {
                try
                {
                    Dictionary<string, object> body = new Dictionary<string, object>();
                    body["text"] = textCopy;
                    List<Dictionary<string, object>> lineList = new List<Dictionary<string, object>>();
                    foreach (OcrLine l in linesCopy)
                    {
                        Dictionary<string, object> d = new Dictionary<string, object>();
                        d["text"] = l.Text; d["x"] = l.X; d["y"] = l.Y; d["w"] = l.W; d["h"] = l.H;
                        lineList.Add(d);
                    }
                    body["lines"] = lineList;
                    Dictionary<string, object> img = new Dictionary<string, object>();
                    img["w"] = rc.Width; img["h"] = rc.Height;
                    body["image"] = img;
                    body["city"] = cityCopy;
                    Dictionary<string, object> resp = _http.Post("/api/ocr-analyze", body, 120000);
                    ApplyAnalyze(resp, linesCopy);
                }
                catch (Exception ex)
                {
                    lock (_sync) { _snap.Status = "IA offline · " + DateTime.Now.ToString("HH:mm:ss") + " · " + Short(ex.Message, 50); }
                    InvalidateSafe();
                    PushState();
                }
                finally { Interlocked.Exchange(ref _analyzing, 0); }
            });
        }

        private void ApplyAnalyze(Dictionary<string, object> resp, List<OcrLine> lines)
        {
            object metaObj = null;
            if (resp != null && resp.ContainsKey("meta")) metaObj = resp["meta"];
            else if (resp != null && resp.ContainsKey("result")) metaObj = resp["result"];
            Dictionary<string, object> md = metaObj as Dictionary<string, object>;
            if (md == null) md = new Dictionary<string, object>();
            Meta m = new Meta();
            m.Player = S(md, "player");
            m.Map = S(md, "map");
            m.OpenUi = S(md, "open_ui");
            if (m.OpenUi.Length == 0) m.OpenUi = "none";
            m.City = S(md, "city");
            m.ItemQuery = S(md, "item_query");
            m.ItemId = S(md, "item_id");
            m.HoveredItem = S(md, "hovered_item");
            m.Action = S(md, "action");
            m.Advice = S(md, "advice");
            m.Translation = S(resp, "translation");
            if (m.Translation.Length == 0) m.Translation = S(md, "translation");

            string itemId = "";
            if (Regex.IsMatch(m.ItemId, @"^T\d", RegexOptions.IgnoreCase)) itemId = m.ItemId.Trim().ToUpperInvariant();
            if (itemId.Length == 0 && m.HoveredItem.Length > 0) itemId = ResolveItem(m.HoveredItem);
            if (itemId.Length == 0 && m.ItemQuery.Length > 0) itemId = ResolveItem(m.ItemQuery);

            string city = m.City;
            string player = m.Player;
            bool newTr = false;
            lock (_sync)
            {
                _snap.Meta = m;
                _snap.Item = itemId;
                if (city.Length > 0) _snap.City = city;
                if (m.Translation.Length > 0 && _chatText.Length > 0 && Normalize(m.Translation) != Normalize(_chatText))
                {
                    if (_translation.Length == 0 || _translation == _chatText || _translationFor == _chatText)
                    {
                        _translation = m.Translation;
                        _translationFor = _chatText;
                        BuildAnnsLocked();
                        newTr = true;
                    }
                }
                _snap.Status = "IA ok · " + DateTime.Now.ToString("HH:mm:ss");
            }
            if (city.Length == 0)
            {
                lock (_sync) { city = _snap.City; }
            }
            MaybeHud(city, itemId, player, false);
            InvalidateSafe();
            PushState();
        }

        private string ResolveItem(string query)
        {
            string q = (query ?? "").Trim();
            if (q.Length == 0) return "";
            lock (_sync)
            {
                string cached;
                if (_itemCache.TryGetValue(q.ToLowerInvariant(), out cached)) return cached;
            }
            try
            {
                object obj = _http.Get("/api/items?q=" + Uri.EscapeDataString(q) + "&limit=1", 15000);
                Dictionary<string, object> d = obj as Dictionary<string, object>;
                if (d != null)
                {
                    object[] items = A(d, "items");
                    if (items != null && items.Length > 0)
                    {
                        Dictionary<string, object> it = items[0] as Dictionary<string, object>;
                        if (it != null)
                        {
                            string uid = S(it, "unique_name");
                            if (uid.Length > 0)
                            {
                                lock (_sync) { _itemCache[q.ToLowerInvariant()] = uid; }
                                return uid;
                            }
                        }
                    }
                }
            }
            catch { }
            return "";
        }

        private void MaybeHud(string city, string itemId, string player, bool force)
        {
            if (city.Length == 0 && itemId.Length == 0 && player.Length == 0) return;
            string key = city + "|" + itemId + "|" + player;
            DateTime now = DateTime.UtcNow;
            if (!force && key == _hudKey && (now - _lastHudAt).TotalSeconds < 20.0) return;
            if (Interlocked.CompareExchange(ref _hudBusy, 1, 0) != 0) return;
            _hudKey = key;
            _lastHudAt = now;
            ThreadPool.QueueUserWorkItem(delegate
            {
                try
                {
                    Dictionary<string, object> body = new Dictionary<string, object>();
                    body["city"] = city;
                    body["item"] = itemId;
                    body["player"] = player;
                    Dictionary<string, object> resp = _http.Post("/api/overlay/hud", body, 30000);
                    ApplyHud(resp);
                }
                catch { }
                finally { Interlocked.Exchange(ref _hudBusy, 0); }
            });
        }

        private void ApplyHud(Dictionary<string, object> resp)
        {
            if (resp == null) return;
            Hud h = new Hud();
            try
            {
                h.Gold = L(resp, "gold");
                h.Advice = S(resp, "advice");
                Dictionary<string, object> bs = D(resp, "best_sell");
                if (bs != null)
                {
                    h.HasSell = true;
                    h.SellCity = S(bs, "city");
                    h.SellPrice = L(bs, "sell_price_min");
                }
                Dictionary<string, object> bb = D(resp, "best_buy");
                if (bb != null)
                {
                    h.HasBuy = true;
                    h.BuyCity = S(bb, "city");
                    h.BuyPrice = L(bb, "buy_price_max");
                }
                object[] flips = A(resp, "flips");
                if (flips != null && flips.Length > 0)
                {
                    Dictionary<string, object> f = flips[0] as Dictionary<string, object>;
                    if (f != null)
                    {
                        h.HasFlip = true;
                        h.FlipBuy = S(f, "buy_city");
                        h.FlipSell = S(f, "sell_city");
                        h.FlipProfit = L(f, "profit");
                        h.FlipRoi = F(f, "roi_pct");
                    }
                }
                Dictionary<string, object> pl = D(resp, "player");
                if (pl != null)
                {
                    h.HasPlayer = true;
                    h.PlayerName = S(pl, "name");
                    h.PlayerIp = L(pl, "avgIp");
                    h.PlayerValue = L(pl, "totalValue");
                }
                Dictionary<string, object> dg = D(resp, "danger");
                if (dg != null)
                {
                    h.HasDanger = true;
                    h.DangerScore = (int)L(dg, "score");
                    h.DangerLevel = S(dg, "level");
                    object[] reasons = A(dg, "reasons");
                    if (reasons != null && reasons.Length > 0) h.DangerReason = Convert.ToString(reasons[0]);
                }
            }
            catch { }
            lock (_sync) { _snap.Hud = h; }
            InvalidateSafe();
            PushState();
        }

        private void PushState()
        {
            try
            {
                Dictionary<string, object> st = BuildState();
                _http.Post("/api/overlay/state", st, 8000);
            }
            catch { }
        }

        private Dictionary<string, object> BuildState()
        {
            Dictionary<string, object> st = new Dictionary<string, object>();
            List<Dictionary<string, object>> linesOut = new List<Dictionary<string, object>>();
            List<Dictionary<string, object>> annsOut = new List<Dictionary<string, object>>();
            Dictionary<string, object> metaOut = new Dictionary<string, object>();
            Dictionary<string, object> hudOut = new Dictionary<string, object>();
            lock (_sync)
            {
                st["status"] = _snap.Status;
                st["mode"] = "windows-overlay";
                st["city"] = _snap.Meta.City.Length > 0 ? _snap.Meta.City : _snap.City;
                st["item"] = _snap.Item;
                Dictionary<string, object> game = new Dictionary<string, object>();
                game["w"] = _snap.Game.Width; game["h"] = _snap.Game.Height;
                st["game"] = game;
                int n = 0;
                foreach (OcrLine l in _snap.Lines)
                {
                    if (n++ >= 300) break;
                    Dictionary<string, object> d = new Dictionary<string, object>();
                    d["text"] = l.Text; d["x"] = l.X; d["y"] = l.Y; d["w"] = l.W; d["h"] = l.H;
                    linesOut.Add(d);
                }
                foreach (Ann a in _snap.Anns)
                {
                    Dictionary<string, object> d = new Dictionary<string, object>();
                    d["kind"] = a.Kind; d["title"] = a.Title; d["body"] = a.Body;
                    Dictionary<string, object> r = new Dictionary<string, object>();
                    r["x"] = a.Rect.X; r["y"] = a.Rect.Y; r["w"] = a.Rect.Width; r["h"] = a.Rect.Height;
                    d["rect"] = r;
                    annsOut.Add(d);
                }
                metaOut["player"] = _snap.Meta.Player;
                metaOut["map"] = _snap.Meta.Map;
                metaOut["open_ui"] = _snap.Meta.OpenUi;
                metaOut["city"] = _snap.Meta.City;
                metaOut["item_query"] = _snap.Meta.ItemQuery;
                metaOut["item_id"] = _snap.Meta.ItemId;
                metaOut["hovered_item"] = _snap.Meta.HoveredItem;
                metaOut["action"] = _snap.Meta.Action;
                metaOut["advice"] = _snap.Meta.Advice;
                hudOut["gold"] = _snap.Hud.Gold;
                if (_snap.Hud.HasSell) { hudOut["sell_city"] = _snap.Hud.SellCity; hudOut["sell"] = _snap.Hud.SellPrice; }
                if (_snap.Hud.HasBuy) { hudOut["buy_city"] = _snap.Hud.BuyCity; hudOut["buy"] = _snap.Hud.BuyPrice; }
                if (_snap.Hud.HasFlip) { hudOut["flip_profit"] = _snap.Hud.FlipProfit; hudOut["flip_buy"] = _snap.Hud.FlipBuy; hudOut["flip_sell"] = _snap.Hud.FlipSell; }
                if (_snap.Hud.HasDanger) { hudOut["danger_level"] = _snap.Hud.DangerLevel; hudOut["danger_score"] = _snap.Hud.DangerScore; }
            }
            st["lines"] = linesOut;
            st["anns"] = annsOut;
            st["meta"] = metaOut;
            st["hud"] = hudOut;
            return st;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
            g.Clear(KeyColor);
            Snapshot s;
            lock (_sync) { s = _snap; }
            if (s.Game == Rectangle.Empty) return;
            DrawScene(g, s);
        }

        private void DrawScene(Graphics g, Snapshot s)
        {
            if (_showDebug)
            {
                using (Pen p = new Pen(Color.FromArgb(90, 120, 170, 255), 1))
                using (SolidBrush b = new SolidBrush(Color.FromArgb(18, 120, 170, 255)))
                {
                    foreach (OcrLine l in s.Lines)
                    {
                        if (l.W <= 0 || l.H <= 0) continue;
                        Rectangle r = l.Rect;
                        g.FillRectangle(b, r);
                        g.DrawRectangle(p, r);
                    }
                }
            }
            foreach (Ann a in s.Anns) DrawAnn(g, a);
            DrawPlayerBadge(g, s);
            DrawItemBadge(g, s);
            if (_showHud) DrawHud(g, s);
        }

        private void SavePreview()
        {
            string png = Path.Combine(_workDir, "cap.png");
            if (!File.Exists(png)) return;
            string outPath = Path.Combine(_workDir, "preview.png");
            Snapshot s;
            lock (_sync) { s = _snap; }
            using (Bitmap bmp = new Bitmap(png))
            {
                using (Graphics g = Graphics.FromImage(bmp))
                {
                    g.SmoothingMode = SmoothingMode.AntiAlias;
                    g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
                    DrawScene(g, s);
                }
                bmp.Save(outPath, ImageFormat.Png);
            }
        }

        private void DrawAnn(Graphics g, Ann a)
        {
            if (a.Rect.Width < 6 || a.Rect.Height < 6) return;
            using (Pen p = new Pen(a.Color, 2))
            using (SolidBrush bg = new SolidBrush(Color.FromArgb(40, a.Color.R, a.Color.G, a.Color.B)))
            {
                g.FillRectangle(bg, a.Rect);
                g.DrawRectangle(p, a.Rect);
                string label = (a.Title + (a.Body.Length > 0 ? ": " + a.Body : "")).Trim();
                if (label.Length == 0) return;
                int maxW = Math.Max(160, Math.Min(a.Rect.Width + 240, 760));
                SizeF sz = g.MeasureString(label, _fontBold, maxW);
                int lw = (int)Math.Ceiling(sz.Width) + 12;
                int lh = (int)Math.Ceiling(sz.Height) + 8;
                int lx = Math.Max(4, Math.Min(a.Rect.Left, Width - lw - 4));
                int ly = a.Rect.Top - lh - 4;
                if (ly < 4) ly = Math.Min(Height - lh - 4, a.Rect.Bottom + 4);
                if (ly < 4) ly = 4;
                using (SolidBrush dark = new SolidBrush(Color.FromArgb(235, 10, 14, 18)))
                {
                    g.FillRectangle(dark, lx, ly, lw, lh);
                }
                g.DrawRectangle(p, lx, ly, lw, lh);
                using (SolidBrush fg = new SolidBrush(a.Color))
                {
                    g.DrawString(label, _fontBold, fg, new RectangleF(lx + 6, ly + 4, lw - 10, lh - 6));
                }
            }
        }

        private static OcrLine FindLineWith(List<OcrLine> lines, string needle)
        {
            if (needle == null || needle.Trim().Length < 3) return null;
            string n = needle.Trim().ToLowerInvariant();
            foreach (OcrLine l in lines)
            {
                string t = l.Text.ToLowerInvariant();
                if (t.IndexOf(n, StringComparison.Ordinal) >= 0) return l;
            }
            return null;
        }

        private void DrawPlayerBadge(Graphics g, Snapshot s)
        {
            if (s.Meta.Player.Length < 2) return;
            Hud h = s.Hud;
            if (!h.HasPlayer && !h.HasDanger) return;
            OcrLine line = FindLineWith(s.Lines, s.Meta.Player);
            if (line == null) return;
            string txt = "PLAYER " + Short(s.Meta.Player, 20);
            if (h.HasPlayer)
            {
                if (h.PlayerIp > 0) txt += " · IP " + h.PlayerIp;
                if (h.PlayerValue > 0) txt += " · loot " + Fmt(h.PlayerValue);
            }
            if (h.HasDanger)
            {
                txt += " · perigo " + h.DangerLevel + " (" + h.DangerScore + ")";
            }
            Color c = ColGood;
            if (h.HasDanger && h.DangerLevel == "alto") c = ColWarn;
            else if (h.HasDanger && h.DangerLevel == "medio") c = ColGold;
            Rectangle anchor = new Rectangle(line.X, line.Y + line.H + 3, 0, 0);
            DrawBadgeAt(g, txt, c, anchor, false);
        }

        private void DrawItemBadge(Graphics g, Snapshot s)
        {
            string item = s.Item;
            if (item.Length == 0) return;
            Hud h = s.Hud;
            if (!h.HasSell && !h.HasBuy && !h.HasFlip) return;
            string txt = "ITEM " + item;
            if (h.HasSell) txt += " · ask " + h.SellPrice + " @" + h.SellCity;
            if (h.HasBuy) txt += " · bid " + h.BuyPrice + " @" + h.BuyCity;
            if (h.HasFlip) txt += " · flip " + h.FlipBuy + "→" + h.FlipSell + " +" + h.FlipProfit + " (" + h.FlipRoi.ToString("0.#", CultureInfo.InvariantCulture) + "%)";
            string query = s.Meta.HoveredItem.Length > 0 ? s.Meta.HoveredItem : s.Meta.ItemQuery;
            OcrLine line = null;
            if (query.Length > 0)
            {
                string[] words = query.Split(' ');
                StringBuilder pick = new StringBuilder();
                foreach (string w in words)
                {
                    if (w.Length >= 4) { pick.Append(w); break; }
                }
                if (pick.Length > 0) line = FindLineWith(s.Lines, pick.ToString());
            }
            if (line != null)
            {
                DrawBadgeAt(g, txt, ColGold, new Rectangle(line.X, line.Y + line.H + 3, 0, 0), false);
            }
            else
            {
                Point cursor = Cursor.Position;
                cursor.X -= Left;
                cursor.Y -= Top;
                DrawBadgeAt(g, txt, ColGold, new Rectangle(cursor.X + 18, cursor.Y + 20, 0, 0), false);
            }
        }

        private void DrawBadgeAt(Graphics g, string text, Color color, Rectangle anchor, bool wrap)
        {
            int maxW = Math.Min(Math.Max(140, Width - 16), 560);
            SizeF sz = g.MeasureString(text, _fontBold, maxW);
            int w = (int)Math.Ceiling(sz.Width) + 12;
            int hh = (int)Math.Ceiling(sz.Height) + 8;
            int x = anchor.X;
            int y = anchor.Y;
            if (x + w > Width - 4) x = Width - w - 4;
            if (x < 4) x = 4;
            if (y + hh > Height - 4) y = Height - hh - 4;
            if (y < 4) y = 4;
            using (SolidBrush dark = new SolidBrush(Color.FromArgb(235, 10, 14, 18)))
            {
                g.FillRectangle(dark, x, y, w, hh);
            }
            using (Pen p = new Pen(Color.FromArgb(220, color), 1))
            {
                g.DrawRectangle(p, x, y, w, hh);
            }
            using (SolidBrush fg = new SolidBrush(color))
            {
                g.DrawString(text, _fontBold, fg, new RectangleF(x + 6, y + 4, w - 8, hh - 6));
            }
        }

        private void DrawHud(Graphics g, Snapshot s)
        {
            List<Row> rows = new List<Row>();
            rows.Add(new Row("ALBION HARNESS", _fontTitle, ColGold, false));
            rows.Add(new Row(s.Status, _fontSmall, ColMuted, false));
            string city = s.Meta.City.Length > 0 ? s.Meta.City : s.City;
            string place = "";
            if (city.Length > 0) place += "cidade: " + city;
            if (s.Meta.Map.Length > 0) place += (place.Length > 0 ? " · " : "") + "mapa: " + s.Meta.Map;
            if (place.Length > 0) rows.Add(new Row(place, _font, ColSky, false));
            string who = "";
            if (s.Meta.OpenUi.Length > 0 && s.Meta.OpenUi != "none") who += "ui: " + s.Meta.OpenUi;
            if (s.Meta.Player.Length > 0) who += (who.Length > 0 ? " · " : "") + "player: " + s.Meta.Player;
            if (who.Length > 0) rows.Add(new Row(who, _font, ColMuted, false));
            Hud h = s.Hud;
            if (h.HasPlayer)
            {
                string pl = "visto: " + h.PlayerName;
                if (h.PlayerIp > 0) pl += " · IP " + h.PlayerIp;
                if (h.PlayerValue > 0) pl += " · loot " + Fmt(h.PlayerValue);
                rows.Add(new Row(pl, _font, ColMuted, false));
                if (h.HasDanger)
                {
                    Color dc = ColGood;
                    if (h.DangerLevel == "alto") dc = ColWarn;
                    else if (h.DangerLevel == "medio") dc = ColGold;
                    string dg = "perigo: " + h.DangerLevel + " (" + h.DangerScore + ")";
                    if (h.DangerReason.Length > 0) dg += " — " + h.DangerReason;
                    rows.Add(new Row(dg, _fontBold, dc, false));
                }
            }
            if (s.Item.Length > 0 && (h.HasSell || h.HasBuy || h.HasFlip))
            {
                rows.Add(new Row("item: " + s.Item, _fontBold, ColGold, false));
                if (h.HasSell || h.HasBuy)
                {
                    string line = "";
                    if (h.HasSell) line += "ask " + h.SellPrice + " @" + h.SellCity;
                    if (h.HasBuy) line += (line.Length > 0 ? " · " : "") + "bid " + h.BuyPrice + " @" + h.BuyCity;
                    rows.Add(new Row(line, _font, ColMuted, false));
                }
                if (h.HasFlip)
                {
                    string fl = "flip " + h.FlipBuy + "→" + h.FlipSell + " +" + Fmt(h.FlipProfit) + " (" + h.FlipRoi.ToString("0.#", CultureInfo.InvariantCulture) + "%)";
                    rows.Add(new Row(fl, _fontBold, ColGold, false));
                }
                if (h.Advice.Length > 0) rows.Add(new Row("mercado: " + h.Advice, _font, ColGood, true));
            }
            if (s.Meta.Advice.Length > 0)
            {
                rows.Add(new Row("IA: " + s.Meta.Advice, _font, ColGood, true));
            }
            rows.Add(new Row("Ctrl+Shift: O ocultar · T clique · B caixas · H hud · X sair", _fontSmall, ColMuted, false));

            int pad = 9;
            int panelW = Math.Min(340, Width - 24);
            if (panelW < 200) panelW = Math.Max(160, Width - 16);
            int padX = 12;
            int padY = 96;
            float textW = panelW - pad * 2;
            int totalH = pad * 2;
            List<SizeF> sizes = new List<SizeF>();
            foreach (Row r in rows)
            {
                string t = r.Wrap ? r.Text : Fit(g, r.Text, r.Font, textW);
                r.Text = t;
                SizeF sz = r.Wrap ? g.MeasureString(t, r.Font, (int)textW) : g.MeasureString(t, r.Font);
                sizes.Add(sz);
                totalH += (int)Math.Ceiling(sz.Height) + 2;
            }
            using (SolidBrush bg = new SolidBrush(ColPanel))
            {
                g.FillRectangle(bg, padX, padY, panelW, totalH);
            }
            using (Pen bp = new Pen(Color.FromArgb(200, 212, 168, 58), 1))
            {
                g.DrawRectangle(bp, padX, padY, panelW, totalH);
            }
            int y = padY + pad;
            for (int i = 0; i < rows.Count; i++)
            {
                Row r = rows[i];
                SizeF sz = sizes[i];
                int rh = (int)Math.Ceiling(sz.Height);
                using (SolidBrush fg = new SolidBrush(r.Color))
                {
                    if (r.Wrap)
                    {
                        g.DrawString(r.Text, r.Font, fg, new RectangleF(padX + pad, y, textW, rh + 2));
                    }
                    else
                    {
                        g.DrawString(r.Text, r.Font, fg, padX + pad, y);
                    }
                }
                y += rh + 2;
            }
        }

        private static string Fit(Graphics g, string text, Font font, float maxW)
        {
            if (text == null) return "";
            if (g.MeasureString(text, font).Width <= maxW) return text;
            string t = text;
            while (t.Length > 4 && g.MeasureString(t + "...", font).Width > maxW) t = t.Substring(0, t.Length - 1);
            return t + "...";
        }

        private static string JoinText(List<OcrLine> lines)
        {
            StringBuilder sb = new StringBuilder();
            foreach (OcrLine l in lines)
            {
                if (sb.Length > 0) sb.Append("\n");
                sb.Append(l.Text);
            }
            return sb.ToString();
        }

        private static string DetectCity(List<OcrLine> lines)
        {
            string all = JoinText(lines);
            string[] cities = new string[] { "Fort Sterling", "Bridgewatch", "Lymhurst", "Martlock", "Thetford", "Caerleon", "Brecilien", "Black Market" };
            foreach (string c in cities)
            {
                if (all.IndexOf(c, StringComparison.OrdinalIgnoreCase) >= 0) return c;
            }
            if (all.IndexOf("Fort", StringComparison.OrdinalIgnoreCase) >= 0 && all.IndexOf("Sterling", StringComparison.OrdinalIgnoreCase) >= 0) return "Fort Sterling";
            if (all.IndexOf("Black", StringComparison.OrdinalIgnoreCase) >= 0 && all.IndexOf("Market", StringComparison.OrdinalIgnoreCase) >= 0) return "Black Market";
            return "";
        }

        private static string Normalize(string s)
        {
            if (s == null) return "";
            string t = Regex.Replace(s.ToLowerInvariant(), @"\s+", " ").Trim();
            return Regex.Replace(t, @"[^\w\s]", "").Trim();
        }

        private static string Short(string s, int n)
        {
            if (s == null) return "";
            s = s.Replace("\r", " ").Replace("\n", " ").Trim();
            if (s.Length <= n) return s;
            return s.Substring(0, Math.Max(0, n - 3)) + "...";
        }

        private static string Fmt(long v)
        {
            if (v >= 1000000) return (v / 1000000.0).ToString("0.#", CultureInfo.InvariantCulture) + "M";
            if (v >= 1000) return (v / 1000.0).ToString("0.#", CultureInfo.InvariantCulture) + "k";
            return v.ToString(CultureInfo.InvariantCulture);
        }

        private static string S(Dictionary<string, object> d, string key)
        {
            if (d == null || !d.ContainsKey(key) || d[key] == null) return "";
            return Convert.ToString(d[key], CultureInfo.InvariantCulture);
        }

        private static Dictionary<string, object> D(Dictionary<string, object> d, string key)
        {
            if (d == null || !d.ContainsKey(key)) return null;
            return d[key] as Dictionary<string, object>;
        }

        private static object[] A(Dictionary<string, object> d, string key)
        {
            if (d == null || !d.ContainsKey(key)) return null;
            object v = d[key];
            object[] arr = v as object[];
            if (arr != null) return arr;
            System.Collections.ArrayList al = v as System.Collections.ArrayList;
            if (al != null) return al.ToArray();
            return null;
        }

        private static long L(Dictionary<string, object> d, string key)
        {
            if (d == null || !d.ContainsKey(key) || d[key] == null) return 0;
            try { return Convert.ToInt64(d[key], CultureInfo.InvariantCulture); } catch { return 0; }
        }

        private static double F(Dictionary<string, object> d, string key)
        {
            if (d == null || !d.ContainsKey(key) || d[key] == null) return 0;
            try { return Convert.ToDouble(d[key], CultureInfo.InvariantCulture); } catch { return 0; }
        }
    }

    public static class Program
    {
        [STAThread]
        public static int Main(string[] args)
        {
            try { Native.SetProcessDPIAware(); } catch { }
            string baseUrl = Environment.GetEnvironmentVariable("HARNESS_BASE");
            if (string.IsNullOrEmpty(baseUrl)) baseUrl = "http://192.168.15.4:8765";
            string token = Environment.GetEnvironmentVariable("HARNESS_TOKEN");
            if (token == null) token = "";
            string publicDir = Environment.GetEnvironmentVariable("PUBLIC");
            if (string.IsNullOrEmpty(publicDir)) publicDir = @"C:\Users\Public";
            string workDir = Path.Combine(publicDir, "albion-overlay");
            int interval = 3;
            bool preview = false;
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i];
                if (a == "--base" && i + 1 < args.Length) baseUrl = args[++i];
                else if (a == "--token" && i + 1 < args.Length) token = args[++i];
                else if (a == "--work" && i + 1 < args.Length) workDir = args[++i];
                else if (a == "--interval" && i + 1 < args.Length) { int.TryParse(args[++i], out interval); }
                else if (a == "--preview") preview = true;
                else if (!a.StartsWith("--") && a.StartsWith("http")) baseUrl = a;
            }
            try { Directory.CreateDirectory(workDir); } catch { }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Harness http = new Harness(baseUrl, token);
            OverlayForm form = new OverlayForm(http, workDir, interval, preview);
            Application.Run(form);
            return 0;
        }
    }
}
