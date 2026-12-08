#!/usr/bin/env python3
"""Competitor research for short vertical video (Instagram Reels, TikTok, YouTube Shorts, Threads).

Data sources:
  * ScrapeCreators REST API (Instagram, TikTok, YouTube, Threads): header x-api-key,
    1 credit per request. Key: SCRAPECREATORS_API_KEY. --no-sc forbids it (no credits spent).
  * YouTube Data API v3 (optional, free quota): key YOUTUBE_API_KEY, sent in the
    x-goog-api-key header. Used for YouTube when the key is present.

Keys are read from the environment or from a .env file (--env, default: .env in the
current directory or next to the repository root). Keys are never printed or written.

Subcommands (all print JSON to stdout, or to --out):
  credits                      remaining ScrapeCreators credits
  search-accounts              find accounts by keyword          (1 request per call)
  search-videos                find videos by keyword, with views (1 request per call)
  candidates                   merge search results into one list of accounts for the user to
                               approve (no requests; --yt-followers: YouTube subscribers, free)
  account-videos               videos of given accounts + median + outliers
  table                        render research.md table from account-videos JSON

Examples (Windows: python, macOS: python3):
  python competitors.py credits
  python competitors.py search-accounts --platform tiktok --query "нейросети для контента"
  python competitors.py search-videos --platform instagram --query "нейросети рилс"
  python competitors.py account-videos --platform instagram --handle oireels --handle some.other \\
      --pages 1 --out accounts.json
  python competitors.py --no-sc search-accounts --platform youtube --query "контент завод" --out s1.json
  python competitors.py candidates --in s1.json --in s2.json --out candidates.json --md candidates.md
  python competitors.py table --in accounts.json --only-outliers --out table.md

Threads (ScrapeCreators only, checked live 08.12.2026): search takes ONE word (several words return
nothing, 0 credits) and returns ~19 posts; user posts — last ~15. Posts have likes, replies and
reposts but no views, so Threads outliers are counted by likes. yt-dlp has no Threads extractor
(2026.12.06): download a Threads video by its video_url (CDN link, expires): curl -L -o x.mp4 URL.

Outlier = video with views >= median views of the account's fetched videos x --factor
(default 2), only among videos not older than --max-age-days (if given), counted only when at least --min-videos (default 10) videos have views;
otherwise the account is marked too_few and no outliers are set. One page is 10-48 videos
depending on the platform (add --pages for more), so the median is the account's recent
baseline, not a long-term one.

Analysing the best videos (frames + transcript) with yt-dlp (not installed by this script;
install: python -m pip install -U "yt-dlp[default,curl-cffi]"). Details: references/competitors.md.
  python -m yt_dlp --js-runtimes node -S "res:1080,vcodec:h264,ext:mp4:m4a" \\
      --merge-output-format mp4 -o "<slug>.%(ext)s" URL
  python -m yt_dlp --js-runtimes node --skip-download --write-subs --write-auto-subs \\
      --sub-langs "ru,ru-orig" -o "<slug>" URL        # one language per request (429 otherwise)
  ffmpeg -i <slug>.mp4 -vf "fps=1/1.5,scale=-2:540" frames/%03d.jpg
TikTok blocks RU IPs (VPN needed); Instagram Reels have no subtitles (use ASR). Without access,
write "no access" in research.md, do not invent the content.
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kpkeys import load_user_keys  # noqa: E402

SC_BASE = "https://api.scrapecreators.com"
NO_SC = False  # set by --no-sc: any ScrapeCreators request stops the script
YT_BASE = "https://www.googleapis.com/youtube/v3"
UA = "kp-video-competitors/1.0"


# ---------------------------------------------------------------- env / http

def load_env(path):
    """Fill os.environ from a .env file without overriding existing variables."""
    candidates = [path] if path else [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".env"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            with open(p, encoding="utf-8-sig") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    if k.startswith("export "):
                        k = k[7:].strip()
                    v = v.strip().strip('"').strip("'")
                    if k and v and k not in os.environ:
                        os.environ[k] = v
            return


def need(name):
    v = os.environ.get(name)
    if not v:
        sys.exit("Missing %s: set it in the environment or in .env (see references/competitors.md)." % name)
    return v


def http_get(url, headers, timeout=90):
    req = urllib.request.Request(url, headers=dict(headers, **{"User-Agent": UA}))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        # the URL is never printed: it can carry request data, headers carry the keys
        sys.exit("HTTP %s from %s: %s" % (e.code, urllib.parse.urlparse(url).path, body))
    except urllib.error.URLError as e:
        sys.exit("Network error for %s: %s" % (urllib.parse.urlparse(url).path, e.reason))


def sc(path, **params):
    if NO_SC:
        sys.exit("ScrapeCreators is off (--no-sc): %s needs it. Run without --no-sc to spend credits, "
                 "or for YouTube set YOUTUBE_API_KEY (references/setup.md)." % path)
    params = {k: v for k, v in params.items() if v not in (None, "")}
    url = SC_BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    return http_get(url, {"x-api-key": need("SCRAPECREATORS_API_KEY")})


def yt(path, **params):
    params = {k: v for k, v in params.items() if v not in (None, "")}
    url = YT_BASE + path + "?" + urllib.parse.urlencode(params)
    return http_get(url, {"x-goog-api-key": need("YOUTUBE_API_KEY")})


def have_yt_key():
    return bool(os.environ.get("YOUTUBE_API_KEY"))


# ---------------------------------------------------------------- helpers

def iso_from_unix(ts):
    try:
        return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return None


def iso_date(s):
    """'2026-11-30T00:24:26-08:00' / '2025-07-05T11:18:06.000Z' -> '2026-11-30'."""
    return s[:10] if isinstance(s, str) and re.match(r"\d{4}-\d{2}-\d{2}", s) else None


def clean_handle(h):
    h = h.strip()
    m = re.search(r"(?:tiktok|instagram|youtube|threads)\.(?:com|net)/(?:@|channel/)?([^/?#]+)", h)
    if m:
        h = m.group(1)
    return h.lstrip("@")


def parse_iso_duration(s):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return None
    h, mi, se = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + se


def emit(data, out):
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print("saved: " + out, file=sys.stderr)
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def probe_yt_key():
    """One cheap call (1 quota unit). On refusal (403 access denied, quota, bad key) the key is
    dropped for this run and YouTube goes through ScrapeCreators."""
    url = YT_BASE + "/videos?" + urllib.parse.urlencode({"part": "id", "id": "jNQXAC9IVRw"})
    req = urllib.request.Request(url, headers={"x-goog-api-key": os.environ["YOUTUBE_API_KEY"],
                                               "User-Agent": "kp-video-competitors"})
    try:
        with urllib.request.urlopen(req, timeout=30):
            return True
    except urllib.error.HTTPError as e:
        reason = ""
        try:
            err = json.loads(e.read().decode("utf-8", "replace")).get("error", {})
            reasons = [d.get("reason") for d in err.get("details", []) if d.get("reason")]
            reasons += [d.get("reason") for d in err.get("errors", []) if d.get("reason")]
            reason = "%s %s" % (",".join(r for r in reasons if r), err.get("message", ""))
        except Exception:
            pass
        print("note: YouTube Data API refused the key (HTTP %s: %s); YouTube goes through ScrapeCreators "
              "(1 credit per request). Check the key: references/setup.md" % (e.code, reason.strip()),
              file=sys.stderr)
    except urllib.error.URLError as e:
        print("note: YouTube Data API unreachable (%s); YouTube goes through ScrapeCreators" % e.reason,
              file=sys.stderr)
    os.environ.pop("YOUTUBE_API_KEY", None)
    if NO_SC:
        sys.exit("YouTube Data API key refused and ScrapeCreators is off (--no-sc): fix the key "
                 "(references/setup.md, YouTube Data API).")
    return False


def need_platform(a):
    if a.platform != "youtube":
        return
    if have_yt_key():
        probe_yt_key()
    elif NO_SC:
        sys.exit("YOUTUBE_API_KEY not set and ScrapeCreators is off (--no-sc): set the key "
                 "(references/setup.md, YouTube Data API).")
    else:
        print("note: YOUTUBE_API_KEY not set, YouTube goes through ScrapeCreators (1 credit per request)",
              file=sys.stderr)


# ---------------------------------------------------------------- search-accounts

def search_accounts(a):
    out = []
    if a.platform == "instagram":
        d = sc("/v1/instagram/search/profiles", query=a.query)
        for p in d.get("profiles", []):
            out.append({"platform": "instagram", "handle": p.get("username"), "name": p.get("full_name"),
                        "followers": p.get("follower_count"), "url": p.get("url"),
                        "bio": p.get("biography")})
    elif a.platform == "tiktok":
        d = sc("/v1/tiktok/search/users", query=a.query, trim="true")
        for u in d.get("users", []):
            out.append({"platform": "tiktok", "handle": u.get("unique_id"), "name": u.get("nickname"),
                        "followers": u.get("follower_count"),
                        "url": "https://www.tiktok.com/@%s" % u.get("unique_id")})
    elif a.platform == "youtube":
        if have_yt_key():
            s = yt("/search", part="snippet", type="channel", q=a.query, maxResults=min(a.limit, 50))
            ids = [i["id"]["channelId"] for i in s.get("items", [])]
            if ids:
                c = yt("/channels", part="snippet,statistics", id=",".join(ids))
                for i in c.get("items", []):
                    sn = i.get("snippet", {})
                    out.append({"platform": "youtube", "handle": sn.get("customUrl"), "name": sn.get("title"),
                                "channel_id": i["id"],
                                "followers": int(i["statistics"]["subscriberCount"])
                                if not i["statistics"].get("hiddenSubscriberCount") else None,
                                "url": "https://www.youtube.com/channel/" + i["id"]})
        else:
            d = sc("/v1/youtube/search", query=a.query, type="channels")
            for ch in d.get("channels", []):
                out.append({"platform": "youtube", "handle": ch.get("handle"), "name": ch.get("channelName"),
                            "channel_id": ch.get("id"), "followers": ch.get("subscriberCountInt"),
                            "url": "https://www.youtube.com/channel/%s" % ch.get("id")})
    elif a.platform == "threads":
        # /v1/threads/search/users matches usernames, not topics: take authors of posts found by keyword
        seen = set()
        for t in threads_posts(threads_search(a.query)):
            if t["account"] and t["account"] not in seen:
                seen.add(t["account"])
                out.append({"platform": "threads", "handle": t["account"], "name": t.get("name"),
                            "followers": None, "url": "https://www.threads.com/@" + t["account"]})
    emit({"query": a.query, "platform": a.platform, "accounts": out[: a.limit]}, a.out)


def threads_search(query):
    # checked 08.12.2026: trim=true drops video_versions and reply/repost counts, so no trim;
    # a query of several words (ru or en) returns nothing; an empty answer costs 0 credits
    if len(query.split()) > 1:
        print("note: Threads search finds posts by one word; a query of several words usually returns "
              "nothing (0 credits). Try one word.", file=sys.stderr)
    return sc("/v1/threads/search", query=query)


def threads_posts(d):
    """Posts of /v1/threads/search and /v1/threads/user/posts -> common video records (likes, no views)."""
    out = []
    for t in d.get("posts", []) or []:
        u = t.get("user") or {}
        tp = t.get("text_post_app_info") or {}
        vv = t.get("video_versions") or []
        if not vv:  # a video inside a carousel (media_type 8)
            vv = next((c.get("video_versions") for c in t.get("carousel_media") or [] if c.get("video_versions")), [])
        code = t.get("code")
        url = t.get("url") or ("https://www.threads.com/@%s/post/%s" % (u.get("username"), code) if code else None)
        out.append({"platform": "threads", "account": u.get("username"), "name": u.get("full_name"),
                    "url": url, "date": iso_from_unix(t.get("taken_at")), "views": None,
                    "likes": t.get("like_count"),
                    "reposts": tp.get("repost_count", t.get("repost_count")),
                    "replies": tp.get("direct_reply_count", t.get("direct_reply_count")),
                    "has_video": bool(vv),
                    "video_url": vv[0].get("url") if vv else None,
                    "title": ((t.get("caption") or {}).get("text") or "")[:200]})
    return out


# ---------------------------------------------------------------- search-videos

def search_videos(a):
    vids = []
    if a.platform == "instagram":
        d = sc("/v2/instagram/reels/search", query=a.query)
        for r in d.get("reels", []):
            o = r.get("owner") or {}
            vids.append({"platform": "instagram", "account": o.get("username"), "url": r.get("url"),
                         "date": iso_date(r.get("taken_at")), "views": r.get("video_view_count"),
                         "likes": r.get("like_count"), "duration_s": r.get("video_duration"),
                         "title": (r.get("caption") or "")[:200]})
    elif a.platform == "tiktok":
        d = sc("/v1/tiktok/search/keyword", query=a.query, sort_by=a.sort, trim="true")
        for v in d.get("search_item_list", []):
            au = v.get("author") or {}
            st = v.get("statistics") or {}
            vids.append({"platform": "tiktok", "account": au.get("unique_id"),
                         "followers": au.get("follower_count"),
                         "url": "https://www.tiktok.com/@%s/video/%s" % (au.get("unique_id"), v.get("aweme_id")),
                         "date": iso_from_unix(v.get("create_time")), "views": st.get("play_count"),
                         "likes": st.get("digg_count"),
                         "duration_s": (v.get("video") or {}).get("duration", 0) / 1000.0 or None,
                         "lang": v.get("desc_language"), "title": (v.get("desc") or "")[:200]})
    elif a.platform == "youtube":
        if have_yt_key():
            since = cutoff(a.max_age_days)
            s = yt("/search", part="snippet", type="video", videoDuration="short", q=a.query,
                   order=a.sort_yt, maxResults=min(a.limit, 50),
                   publishedAfter=since + "T00:00:00Z" if since else None)
            ids = [i["id"]["videoId"] for i in s.get("items", [])]
            vids = yt_videos_by_ids(ids)
        else:
            # sortBy=popular together with type=shorts returns nothing (checked 01.12.2026):
            # take relevance and sort by views here.
            d = sc("/v1/youtube/search", query=a.query, type="shorts")
            for s_ in d.get("shorts", []):
                vids.append({"platform": "youtube", "account": None, "url": s_.get("url"), "date": None,
                             "views": s_.get("viewCountInt"), "title": (s_.get("title") or "")[:200]})
            if a.sort_yt == "viewCount":
                vids.sort(key=lambda v: v["views"] or 0, reverse=True)
    elif a.platform == "threads":
        vids = threads_posts(threads_search(a.query))
        vids.sort(key=lambda v: v["likes"] or 0, reverse=True)
    since = cutoff(a.max_age_days)
    if since:  # other platforms have no date filter in search: drop older videos here, keep undated
        vids = [v for v in vids if not v.get("date") or v["date"] >= since]
    emit({"query": a.query, "platform": a.platform, "max_age_days": a.max_age_days,
          "videos": vids[: a.limit]}, a.out)


def yt_videos_by_ids(ids):
    out = []
    for i in range(0, len(ids), 50):
        d = yt("/videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]))
        for v in d.get("items", []):
            sn, stt = v.get("snippet", {}), v.get("statistics", {})
            out.append({"platform": "youtube", "account": sn.get("channelTitle"),
                        "channel_id": sn.get("channelId"),
                        "url": "https://www.youtube.com/shorts/" + v["id"],
                        "date": iso_date(sn.get("publishedAt")),
                        "views": int(stt["viewCount"]) if "viewCount" in stt else None,
                        "likes": int(stt["likeCount"]) if "likeCount" in stt else None,
                        "duration_s": parse_iso_duration(v.get("contentDetails", {}).get("duration")),
                        "title": (sn.get("title") or "")[:200]})
    return out


# ---------------------------------------------------------------- account-videos

def fetch_account(platform, handle, pages):
    vids = []
    if platform == "threads":
        # the last ~15 posts (checked 08.12.2026; docs say 20-30); one request, --pages ignored
        return [{k: v[k] for k in ("url", "date", "views", "likes", "reposts", "replies", "has_video",
                                   "video_url", "title")}
                for v in threads_posts(sc("/v1/threads/user/posts", handle=handle))]
    if platform == "instagram":
        cursor = None
        for _ in range(pages):
            d = sc("/v1/instagram/user/reels", handle=handle, trim="true", max_id=cursor)
            for r in d.get("items", []):
                vids.append({"url": r.get("url"), "date": iso_date(r.get("created_at")) or iso_from_unix(r.get("taken_at")),
                             "views": r.get("play_count"), "likes": r.get("like_count"),
                             "title": ((r.get("caption") or {}).get("text") or "")[:200] if isinstance(r.get("caption"), dict) else ""})
            cursor = d.get("max_id")
            if not cursor:
                break
    elif platform == "tiktok":
        cursor = None
        for _ in range(pages):
            d = sc("/v3/tiktok/profile/videos", handle=handle, trim="true", max_cursor=cursor)
            for v in d.get("aweme_list", []):
                st = v.get("statistics") or {}
                vids.append({"url": "https://www.tiktok.com/@%s/video/%s" % (handle, v.get("aweme_id")),
                             "date": iso_from_unix(v.get("create_time")), "views": st.get("play_count"),
                             "likes": st.get("digg_count"), "title": (v.get("desc") or "")[:200]})
            cursor = d.get("max_cursor")
            if not cursor or not d.get("has_more", True):
                break
    elif platform == "youtube":
        if have_yt_key():
            vids = yt_account(handle, pages)
        else:
            token = None
            for _ in range(pages):
                key = "channelId" if handle.startswith("UC") else "handle"
                d = sc("/v1/youtube/channel/shorts", **{key: handle, "continuationToken": token})
                for s_ in d.get("shorts", []):
                    vids.append({"url": s_.get("url"), "date": iso_date(s_.get("publishDate")),
                                 "views": s_.get("viewCountInt"), "likes": s_.get("likeCountInt"),
                                 "title": (s_.get("title") or "")[:200]})
                token = d.get("continuationToken")
                if not token:
                    break
    return vids


NAMES = {}  # handle -> display name, filled where the platform returns it


def yt_account(handle, pages):
    """Uploads playlist of a channel -> videos.list; keeps videos of up to 180 s (Shorts)."""
    if handle.startswith("UC"):
        c = yt("/channels", part="contentDetails,snippet", id=handle)
    else:
        c = yt("/channels", part="contentDetails,snippet", forHandle="@" + handle.lstrip("@"))
    items = c.get("items") or []
    if not items:
        return []
    sn = items[0].get("snippet", {})
    NAMES[handle] = " ".join(x for x in (sn.get("title"), sn.get("customUrl")) if x)
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token = [], None
    for _ in range(pages):
        p = yt("/playlistItems", part="contentDetails", playlistId=uploads, maxResults=50, pageToken=token)
        ids += [i["contentDetails"]["videoId"] for i in p.get("items", [])]
        token = p.get("nextPageToken")
        if not token:
            break
    vids = [v for v in yt_videos_by_ids(ids) if v["duration_s"] is not None and v["duration_s"] <= 180]
    return [{k: v[k] for k in ("url", "date", "views", "likes", "title")} for v in vids]


def cutoff(days):
    """ISO date (YYYY-MM-DD) `days` ago, or None."""
    return (dt.date.today() - dt.timedelta(days=days)).isoformat() if days else None


def analyse(vids, factor, min_videos, metric="views", since=None):
    """Median over all fetched videos (the account's recent baseline); outliers only among videos
    published on or after `since` (videos without a date are not outliers when `since` is set)."""
    views = [v[metric] for v in vids if isinstance(v.get(metric), (int, float))]
    med = statistics.median(views) if views else None
    enough = len(views) >= min_videos
    for v in vids:
        x = v.get(metric)
        fresh = not since or (v.get("date") or "") >= since
        if med and enough and fresh and isinstance(x, (int, float)):
            v["ratio"] = round(x / med, 2)
            v["outlier"] = x >= med * factor
        else:
            v["ratio"], v["outlier"] = None, False
    return med, enough


def account_videos(a):
    accounts = []
    for h in a.handle:
        h = clean_handle(h)
        vids = fetch_account(a.platform, h, a.pages)
        metric = "likes" if a.platform == "threads" else "views"
        med, enough = analyse(vids, a.factor, a.min_videos, metric, cutoff(a.max_age_days))
        accounts.append({"platform": a.platform, "handle": h, "name": NAMES.get(h), "videos_fetched": len(vids),
                         "metric": metric, "median_views": med, "factor": a.factor, "too_few": not enough,
                         "outliers_since": cutoff(a.max_age_days),
                         "outliers": sum(1 for v in vids if v["outlier"]),
                         "videos": sorted(vids, key=lambda v: -(v.get(metric) or 0))})
    emit({"fetched_at": dt.date.today().isoformat(), "accounts": accounts}, a.out)


# ---------------------------------------------------------------- table

def fmt(n):
    return "нет данных" if n is None else "{:,}".format(int(n)).replace(",", " ")


def table(a):
    with open(a.input, encoding="utf-8") as f:
        data = json.load(f)
    rows = ["| Аккаунт | Ссылка | Дата | Просмотры (Threads — лайки) | Медиана аккаунта | Кратность |",
            "|---|---|---|---|---|---|"]
    for acc in data["accounts"]:
        for v in acc["videos"]:
            if a.only_outliers and not v.get("outlier"):
                continue
            ratio = "x%.1f" % v["ratio"] if v.get("ratio") else "нет данных"
            metric = acc.get("metric", "views")
            rows.append("| %s (%s) | %s | %s | %s | %s | %s |" % (
                acc.get("name") or acc["handle"], acc["platform"], v.get("url") or "", v.get("date") or "нет данных",
                fmt(v.get(metric)) + (" лайков" if metric == "likes" and v.get(metric) is not None else ""),
                "мало данных" if acc.get("too_few") else fmt(acc.get("median_views")), ratio))
    text = "\n".join(rows) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("saved: " + a.out, file=sys.stderr)
    else:
        sys.stdout.buffer.write(text.encode("utf-8"))


def candidates(a):
    """No requests: accounts from search-accounts and authors of videos from search-videos, merged."""
    acc = {}

    def key(platform, handle, channel_id):
        return (platform, (channel_id or handle or "").lower())

    def get(platform, handle, channel_id, name=None, url=None):
        k = key(platform, handle, channel_id)
        if not k[1]:
            return None
        if k not in acc:
            acc[k] = {"platform": platform, "handle": handle, "channel_id": channel_id, "name": name,
                      "url": url, "followers": None, "queries": [], "videos_in_search": 0,
                      "top_views": None, "top_likes": None, "top_video": None, "top_title": None}
        r = acc[k]
        for f, v in (("handle", handle), ("name", name), ("url", url), ("channel_id", channel_id)):
            if v and not r.get(f):
                r[f] = v
        return r

    for path in a.inputs:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        q, plat = d.get("query"), d.get("platform")
        for x in d.get("accounts", []):
            r = get(plat, x.get("handle"), x.get("channel_id"), x.get("name"), x.get("url"))
            if not r:
                continue
            if x.get("followers") is not None:
                r["followers"] = max(r["followers"] or 0, x["followers"])
            if q and q not in r["queries"]:
                r["queries"].append(q)
        for v in d.get("videos", []):
            ch = v.get("channel_id")
            handle = None if ch else v.get("account")
            url = ("https://www.youtube.com/channel/" + ch) if ch else None
            if plat == "tiktok" and handle:
                url = "https://www.tiktok.com/@" + handle
            elif plat == "instagram" and handle:
                url = "https://www.instagram.com/" + handle
            elif plat == "threads" and handle:
                url = "https://www.threads.com/@" + handle
            r = get(plat, handle, ch, v.get("account") if ch else v.get("name"), url)
            if not r:
                continue
            if v.get("followers") is not None:
                r["followers"] = max(r["followers"] or 0, v["followers"])
            if q and q not in r["queries"]:
                r["queries"].append(q)
            r["videos_in_search"] += 1
            metric = "likes" if plat == "threads" else "views"
            best = r["top_likes"] if metric == "likes" else r["top_views"]
            if isinstance(v.get(metric), (int, float)) and (best is None or v[metric] > best):
                r["top_" + metric] = v[metric]
                r["top_video"], r["top_title"] = v.get("url"), (v.get("title") or "")[:80]
    if a.yt_followers:
        if not have_yt_key():
            sys.exit("--yt-followers needs YOUTUBE_API_KEY (references/setup.md)")
        ids = [r["channel_id"] for r in acc.values()
               if r["platform"] == "youtube" and r["channel_id"] and r["followers"] is None]
        for i in range(0, len(ids), 50):
            c = yt("/channels", part="snippet,statistics", id=",".join(ids[i:i + 50]))
            for it in c.get("items", []):
                r = acc.get(("youtube", it["id"].lower()))
                if not r:
                    continue
                st, sn = it.get("statistics", {}), it.get("snippet", {})
                if not st.get("hiddenSubscriberCount") and "subscriberCount" in st:
                    r["followers"] = int(st["subscriberCount"])
                r["handle"] = r["handle"] or sn.get("customUrl")
                r["name"] = r["name"] or sn.get("title")
    rows = sorted(acc.values(), key=lambda r: (len(r["queries"]), r["videos_in_search"],
                                               r["top_views"] or r["top_likes"] or 0, r["followers"] or 0),
                  reverse=True)
    for i, r in enumerate(rows, 1):
        r["n"] = i
        r["fetch_as"] = r["channel_id"] if r["platform"] == "youtube" and r["channel_id"] else r["handle"]
    emit({"made_at": dt.date.today().isoformat(), "status": "draft", "accounts": rows}, a.out)
    if a.md:
        lines = ["| № | Площадка | Аккаунт | Подписчики | Найден по запросам | Роликов в выдаче | "
                 "Лучший ролик в выдаче | Ссылка |", "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            if r["top_views"] is not None:
                best = fmt(r["top_views"]) + " просм."
            elif r["top_likes"] is not None:
                best = fmt(r["top_likes"]) + " лайков"
            else:
                best = "—"
            if r["top_title"]:
                best += " — " + r["top_title"].replace("|", "/").replace("\n", " ")
            name = r["name"] or r["handle"] or r["channel_id"]
            if r["handle"] and r["name"] and r["handle"] != r["name"]:
                name = "%s (%s)" % (r["name"], r["handle"])
            lines.append("| %d | %s | %s | %s | %s | %d | %s | %s |" % (
                r["n"], r["platform"], name.replace("|", "/"),
                fmt(r["followers"]) if r["followers"] is not None else "нет данных",
                "; ".join(r["queries"]).replace("|", "/"), r["videos_in_search"], best, r["url"] or ""))
        with open(a.md, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("saved: " + a.md, file=sys.stderr)


def credits(a):
    d = sc("/v1/account/credit-balance")
    emit({"credits_remaining": d.get("creditCount")}, a.out)


# ---------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 epilog="Details and examples: see the module docstring (head of this file) "
                                        "and references/competitors.md.")
    ap.add_argument("--env", help="path to .env with SCRAPECREATORS_API_KEY / YOUTUBE_API_KEY")
    ap.add_argument("--no-sc", action="store_true",
                    help="never call ScrapeCreators (no credits): YouTube via YOUTUBE_API_KEY only")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--out", help="write result to this file instead of stdout")

    p = sub.add_parser("credits", help="ScrapeCreators credit balance (does not spend credits)")
    common(p)
    p.set_defaults(fn=credits)

    plat = ["instagram", "tiktok", "youtube", "threads"]
    p = sub.add_parser("search-accounts", help="find accounts by keyword")
    p.add_argument("--platform", required=True, choices=plat)
    p.add_argument("--query", required=True)
    p.add_argument("--limit", type=int, default=20)
    common(p)
    p.set_defaults(fn=search_accounts)

    p = sub.add_parser("search-videos", help="find videos by keyword, with views and date")
    p.add_argument("--platform", required=True, choices=plat)
    p.add_argument("--query", required=True)
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--sort", default="most-liked", choices=["relevance", "most-liked", "date-posted"],
                   help="TikTok sort (default most-liked)")
    p.add_argument("--sort-yt", default="viewCount", choices=["relevance", "viewCount", "date"],
                   help="YouTube sort (default viewCount)")
    p.add_argument("--max-age-days", type=int, help="only videos not older than N days (user's choice)")
    common(p)
    p.set_defaults(fn=search_videos)

    p = sub.add_parser("account-videos", help="videos of accounts, median views, outliers")
    p.add_argument("--platform", required=True, choices=plat)
    p.add_argument("--handle", required=True, action="append",
                   help="handle, profile URL; YouTube: @handle or channel id UC...; repeatable")
    p.add_argument("--pages", type=int, default=1, help="pages per account (1 request each)")
    p.add_argument("--factor", type=float, default=2.0, help="outlier = views >= median x factor")
    p.add_argument("--min-videos", type=int, default=10,
                   help="fewer videos with views -> no outliers, account marked too_few")
    p.add_argument("--max-age-days", type=int,
                   help="outliers only among videos not older than N days; the median still uses all fetched")
    common(p)
    p.set_defaults(fn=account_videos)

    p = sub.add_parser("candidates", help="merge search results into one list of accounts to approve")
    p.add_argument("--in", dest="inputs", required=True, action="append",
                   help="JSON from search-accounts or search-videos; repeatable")
    p.add_argument("--md", help="also write a markdown table for the user")
    p.add_argument("--yt-followers", action="store_true",
                   help="fill missing YouTube subscribers via YouTube Data API (1 quota unit per 50 channels)")
    common(p)
    p.set_defaults(fn=candidates)

    p = sub.add_parser("table", help="render a markdown table for research.md")
    p.add_argument("--in", dest="input", required=True, help="JSON from account-videos")
    p.add_argument("--only-outliers", action="store_true")
    common(p)
    p.set_defaults(fn=table)

    a = ap.parse_args()
    global NO_SC
    NO_SC = a.no_sc
    load_env(a.env)
    load_user_keys()  # keys entered on the settings page (kpkeys.py)
    if a.cmd in ("search-accounts", "search-videos", "account-videos"):
        need_platform(a)
    elif a.cmd == "candidates" and a.yt_followers and have_yt_key():
        probe_yt_key()
    a.fn(a)


if __name__ == "__main__":
    main()
