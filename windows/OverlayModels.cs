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

}
