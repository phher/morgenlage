#!/usr/bin/env python3
"""Legt eine neue Folge ab und erzeugt feed.xml neu.

Aufruf: python3 tools/publish.py folge.mp3 --date 2026-12-20 --title "..." --summary "..."
Danach: git add -A && git commit && git push (macht --push automatisch).
"""
import argparse, datetime as dt, email.utils, json, os, shutil, subprocess, sys
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP_DAYS = 30


def load(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    s = int(float(out))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def sources(date):
    p = os.path.join(ROOT, "scripts", f"{date}.md")
    if not os.path.exists(p):
        return ""
    txt = open(p, encoding="utf-8").read()
    if "\n---\n" not in txt:
        return ""
    src = txt.split("\n---\n", 1)[1].strip()
    return src if src.lower().startswith("quellen") else "Quellen: " + src


def description(cfg, e):
    parts = [e["summary"].strip(), cfg.get("ai_notice", ""), sources(e["date"]), cfg.get("disclaimer", "")]
    if cfg.get("impressum_url"):
        parts.append("Impressum: " + cfg["impressum_url"])
    return "\n\n".join(p for p in parts if p)


def build_feed(cfg, eps):
    base = cfg["base_url"].rstrip("/")
    owner = ""
    if cfg.get("owner_email"):
        owner = (f"<itunes:owner><itunes:name>{escape(cfg['author'])}</itunes:name>"
                 f"<itunes:email>{escape(cfg['owner_email'])}</itunes:email></itunes:owner>")
    items = []
    for e in sorted(eps, key=lambda e: e["date"], reverse=True):
        url = f"{base}/episodes/{e['file']}"
        items.append(f"""    <item>
      <title>{escape(e['title'])}</title>
      <description>{escape(description(cfg, e))}</description>
      <itunes:summary>{escape(description(cfg, e))}</itunes:summary>
      <enclosure url="{url}" length="{e['bytes']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{e.get("guid", "morgenlage-" + e["date"])}</guid>
      <pubDate>{e['pubdate']}</pubDate>
      <itunes:duration>{e['duration']}</itunes:duration>
      <itunes:episodeType>full</itunes:episodeType>
      <itunes:explicit>false</itunes:explicit>
    </item>""")
    now = email.utils.formatdate(usegmt=True)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(cfg['title'])}</title>
    <link>{base}/</link>
    <atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>de-de</language>
    <description>{escape(cfg['description'])}</description>
    <itunes:summary>{escape(cfg['description'])}</itunes:summary>
    <itunes:author>{escape(cfg['author'])}</itunes:author>
    {owner}
    <itunes:image href="{base}/{cfg.get('cover','cover.jpg')}"/>
    <image><url>{base}/{cfg.get('cover','cover.jpg')}</url><title>{escape(cfg['title'])}</title><link>{base}/</link></image>
    <itunes:category text="News"><itunes:category text="Daily News"/></itunes:category>
    <itunes:explicit>false</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <lastBuildDate>{now}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp3", nargs="?")
    ap.add_argument("--date")
    ap.add_argument("--title")
    ap.add_argument("--summary", default="")
    ap.add_argument("--push", action="store_true")
    a = ap.parse_args()
    cfg = load(os.path.join(ROOT, "config.json"), None)
    eps_path = os.path.join(ROOT, "episodes.json")
    eps = load(eps_path, [])
    os.makedirs(os.path.join(ROOT, "episodes"), exist_ok=True)

    if a.mp3:
        date = a.date or dt.date.today().isoformat()
        fname = f"morgenlage-{date}.mp3"
        dest = os.path.join(ROOT, "episodes", fname)
        shutil.copyfile(a.mp3, dest)
        # Veröffentlichung 05:00 Berlin; als feste Zeit in UTC (Winter +1, Sommer +2 egal für Feed-Reihenfolge)
        pub = dt.datetime.now(dt.timezone.utc)
        eps = [e for e in eps if e["date"] != date]
        eps.append({"date": date, "file": fname, "title": a.title or f"{cfg['title']} vom {date}",
                    "summary": a.summary, "bytes": os.path.getsize(dest), "duration": duration(dest),
                    "pubdate": email.utils.format_datetime(pub, usegmt=True)})

    cutoff = (dt.date.today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    for e in [e for e in eps if e["date"] < cutoff]:
        p = os.path.join(ROOT, "episodes", e["file"])
        if os.path.exists(p):
            os.remove(p)
    eps = [e for e in eps if e["date"] >= cutoff]

    json.dump(eps, open(eps_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write(build_feed(cfg, eps))
    print(f"{len(eps)} Folgen im Feed")

    if a.push:
        g = ["git", "-C", ROOT]
        subprocess.run(g + ["add", "-A"], check=True)
        msg = f"Folge {a.date or 'Feed-Update'}"
        subprocess.run(g + ["-c", "user.name=Mittelstand am Morgen Bot", "-c", "user.email=noreply@anthropic.com",
                            "commit", "-qm", msg], check=True)
        subprocess.run(g + ["-c", "push.negotiate=true", "push", "-q", "origin", "main"], check=True)
        print("gepusht")


if __name__ == "__main__":
    main()
