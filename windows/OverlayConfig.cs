using System;
using System.IO;

namespace AlbionOverlay
{
    public static class OverlayConfig
    {
        public const string DefaultBaseUrl = "http://127.0.0.1:8765";
        public const int OcrTimeoutMs = 22000;
        public const int PostTimeoutMs = 2500;
        public const int AdviceTimeoutMs = 6500;
        public const int LogMaxBytes = 512 * 1024;

        public static string WorkDir()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "albion-overlay");
        }

        public static string LogPath(string workDir)
        {
            return Path.Combine(workDir, "overlay.log");
        }

        public static void Log(string workDir, string source, Exception ex)
        {
            try
            {
                string path = LogPath(workDir);
                string line = "[" + DateTime.UtcNow.ToString("o") + "] [" + source + "] " + ex + Environment.NewLine;
                File.AppendAllText(path, line);
                try
                {
                    FileInfo fi = new FileInfo(path);
                    if (fi.Exists && fi.Length > LogMaxBytes)
                    {
                        string prev = path + ".1";
                        if (File.Exists(prev)) File.Delete(prev);
                        File.Move(path, prev);
                    }
                }
                catch { }
            }
            catch { }
        }
    }
}
