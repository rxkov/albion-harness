using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Web.Script.Serialization;

namespace AlbionOverlay
{
    public class Harness
    {
        private readonly string _base;
        private readonly string _token;
        private readonly string _workDir;
        private readonly JavaScriptSerializer _ser = new JavaScriptSerializer();

        public Harness(string baseUrl, string token, string workDir = "")
        {
            _base = (baseUrl ?? "").TrimEnd('/');
            _token = (token ?? "").Trim();
            _workDir = string.IsNullOrEmpty(workDir) ? OverlayConfig.WorkDir() : workDir;
            _ser.MaxJsonLength = int.MaxValue;
            _ser.RecursionLimit = 200;
        }

        public string Base { get { return _base; } }

        public Dictionary<string, object> Post(string path, object body, int timeoutMs)
        {
            try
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
            catch (Exception ex)
            {
                OverlayConfig.Log(_workDir, "http-post:" + path, ex);
                throw;
            }
        }

        public object Get(string path, int timeoutMs)
        {
            try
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
            catch (Exception ex)
            {
                OverlayConfig.Log(_workDir, "http-get:" + path, ex);
                throw;
            }
        }
    }
}
