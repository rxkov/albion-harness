using System;
using System.IO;
using System.Windows.Forms;

namespace AlbionOverlay
{
    public static class Program
    {
        [STAThread]
        public static int Main(string[] args)
        {
            try { Native.SetProcessDPIAware(); } catch { }
            string baseUrl = Environment.GetEnvironmentVariable("HARNESS_BASE");
            if (string.IsNullOrEmpty(baseUrl)) baseUrl = OverlayConfig.DefaultBaseUrl;
            string token = Environment.GetEnvironmentVariable("HARNESS_TOKEN");
            if (token == null) token = "";
            string workDir = OverlayConfig.WorkDir();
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
            Harness http = new Harness(baseUrl, token, workDir);
            OverlayForm form = new OverlayForm(http, workDir, interval, preview);
            Application.Run(form);
            return 0;
        }
    }
}
