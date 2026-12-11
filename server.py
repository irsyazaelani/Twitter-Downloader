#!/usr/bin/env python3
"""
ZaeCore X / Twitter Engine (Python / Flask) — Vercel & Local Ready
Multi-strategy resolver:
  1. FxTwitter public API (super fast & reliable on Vercel/Cloud IPs for videos, GIFs, & multi-photos)
  2. yt-dlp fallback
"""

import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlparse

import requests
from flask import Flask, jsonify, request, send_from_directory, Response, abort

try:
    import yt_dlp
    HAS_YTDLP = True
except ImportError:
    HAS_YTDLP = False

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/129.0.0.0 Safari/537.36"
)


def extract_tweet_parts(url: str):
    """Extract (username, status_id) from x.com or twitter.com URLs."""
    m = re.search(r"(?:x\.com|twitter\.com|fxtwitter\.com|vxtwitter\.com)/([^/]+)/status/(\d+)", url)
    if not m:
        m2 = re.search(r"(?:x\.com|twitter\.com)/i/status/(\d+)", url)
        if m2:
            return "i", m2.group(1)
        return None, None
    return m.group(1), m.group(2)


def is_valid_twitter_url(url: str) -> bool:
    if not url:
        return False
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https"):
            return False
        host = (parsed.netloc or "").lower()
        return any(d in host for d in ("x.com", "twitter.com", "fxtwitter.com", "vxtwitter.com"))
    except Exception:
        return False


def fetch_via_fxtwitter(url: str) -> dict:
    user, status_id = extract_tweet_parts(url)
    if not status_id:
        raise RuntimeError("Format link X / Twitter tidak dikenali. Gunakan link status post.")

    api_url = f"https://api.fxtwitter.com/{user}/status/{status_id}"
    resp = requests.get(
        api_url,
        headers={"User-Agent": "ZaeLabsMediaSuite/2.4", "Accept": "application/json"},
        timeout=15,
    )
    resp.raise_for_status()
    payload = resp.json()
    tweet = payload.get("tweet")
    if not tweet:
        raise RuntimeError(payload.get("message") or "Postingan X tidak ditemukan atau akun terkunci.")

    author = tweet.get("author") or {}
    media = tweet.get("media") or {}
    videos = media.get("videos") or []
    photos = media.get("photos") or []

    qualities = []
    slides = []
    preview_video = ""
    cover = ""

    # Collect video / GIF variants
    for v_idx, v in enumerate(videos, start=1):
        thumb = v.get("thumbnail_url") or ""
        if not cover and thumb:
            cover = thumb
        if not preview_video and v.get("url"):
            preview_video = v.get("url")

        variants = v.get("variants") or []
        mp4s = [var for var in variants if (var.get("content_type") or "") == "video/mp4" and var.get("url")]
        mp4s.sort(key=lambda x: x.get("bitrate") or 0, reverse=True)

        if mp4s:
            seen_br = set()
            for var in mp4s:
                br = var.get("bitrate") or 0
                if br in seen_br:
                    continue
                seen_br.add(br)
                # Try reading resolution from URL (e.g. /vid/avc1/1280x720/...)
                rm = re.search(r"/(\d{3,4})x(\d{3,4})/", var.get("url") or "")
                res_label = f"{rm.group(2)}p" if rm else (f"{int(br/1000)}kbps" if br else "MP4")
                prefix = f"Video {v_idx} • " if len(videos) > 1 else ""
                qualities.append({
                    "id": f"vid_{v_idx}_{br}",
                    "label": f"{prefix}{res_label} (MP4)",
                    "badge": "HD MP4" if (rm and int(rm.group(2)) >= 720) else "MP4",
                    "type": "video",
                    "ext": "mp4",
                    "url": var.get("url"),
                })
        elif v.get("url"):
            is_gif = (v.get("type") or "").lower() == "gif"
            qualities.append({
                "id": f"vid_{v_idx}",
                "label": "GIF Video (MP4)" if is_gif else f"Video {v_idx} (MP4)",
                "badge": "GIF" if is_gif else "MP4",
                "type": "video",
                "ext": "mp4",
                "url": v.get("url"),
            })

    # Collect photos
    for p_idx, p in enumerate(photos, start=1):
        p_url = p.get("url") or ""
        if not p_url:
            continue
        if not cover:
            cover = p_url
        slides.append({
            "index": p_idx,
            "url": p_url,
            "thumb": p_url,
            "ext": "jpg",
        })
        qualities.append({
            "id": f"photo_{p_idx}",
            "label": f"Photo {p_idx} (Original)" if len(photos) > 1 else "Original Photo (JPG)",
            "badge": "HD JPG",
            "type": "photo",
            "ext": "jpg",
            "url": p_url,
        })

    if not qualities:
        raise RuntimeError("Postingan ini tidak memiliki video, GIF, atau foto yang bisa diunduh.")

    media_type = "Video / GIF" if videos else ("Photo Gallery" if len(photos) > 1 else "Photo")
    return {
        "engine": "zaecore-x",
        "id": str(tweet.get("id") or status_id),
        "url": url,
        "media_type": media_type,
        "caption": tweet.get("text") or "X Post",
        "cover": cover,
        "preview_video": preview_video,
        "slides": slides,
        "creator": {
            "name": author.get("name") or "X User",
            "handle": f"@{author.get('screen_name', user)}",
            "avatar": author.get("avatar_url") or "",
        },
        "stats": {
            "views": tweet.get("views") or 0,
            "likes": tweet.get("likes") or 0,
            "reposts": tweet.get("retweets") or 0,
        },
        "qualities": qualities,
    }


def fetch_via_ytdlp(url: str) -> dict:
    if not HAS_YTDLP:
        raise RuntimeError("yt-dlp tidak tersedia.")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    formats = info.get("formats") or []
    mp4s = [f for f in formats if f.get("ext") == "mp4" and f.get("url")]
    mp4s.sort(key=lambda f: (f.get("height") or 0, f.get("tbr") or 0), reverse=True)

    qualities = []
    seen = set()
    for f in mp4s:
        h = f.get("height") or 0
        if h in seen:
            continue
        seen.add(h)
        qualities.append({
            "id": f"dlp_{h}",
            "label": f"{h}p (MP4)" if h else "HD Video (MP4)",
            "badge": "HD MP4" if h >= 720 else "MP4",
            "type": "video",
            "ext": "mp4",
            "url": f.get("url"),
        })

    if not qualities and info.get("url"):
        qualities.append({
            "id": "dlp_direct",
            "label": "Video (MP4)",
            "badge": "MP4",
            "type": "video",
            "ext": "mp4",
            "url": info.get("url"),
        })

    if not qualities:
        raise RuntimeError("Tidak ditemukan media pada link X ini.")

    return {
        "engine": "zaecore-x-dlp",
        "id": str(info.get("id") or uuid.uuid4().hex[:10]),
        "url": url,
        "media_type": "Video / GIF",
        "caption": info.get("description") or info.get("title") or "X Post",
        "cover": info.get("thumbnail") or "",
        "preview_video": qualities[0]["url"],
        "slides": [],
        "creator": {
            "name": info.get("uploader") or "X User",
            "handle": f"@{info.get('uploader_id') or 'x'}",
            "avatar": "",
        },
        "stats": {
            "views": info.get("view_count") or 0,
            "likes": info.get("like_count") or 0,
            "reposts": info.get("repost_count") or 0,
        },
        "qualities": qualities,
    }


@app.route("/")
def serve_index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({
        "ok": True,
        "engine": "ZaeCore Engine v2.4",
        "ytdlp": HAS_YTDLP,
    })


@app.route("/api/inspect", methods=["POST"])
def api_inspect():
    body = request.get_json(silent=True) or {}
    url = (body.get("url") or "").strip()
    if not is_valid_twitter_url(url):
        return jsonify({"ok": False, "error": "Paste link X / Twitter yang valid (x.com atau twitter.com)."}), 400

    fx_err = None
    try:
        return jsonify({"ok": True, "data": fetch_via_fxtwitter(url)})
    except Exception as e:
        fx_err = str(e)

    if HAS_YTDLP:
        try:
            return jsonify({"ok": True, "data": fetch_via_ytdlp(url)})
        except Exception as e2:
            return jsonify({"ok": False, "error": f"{fx_err} ({e2})"}), 502

    return jsonify({"ok": False, "error": fx_err or "Gagal mengambil media dari X / Twitter."}), 502


@app.route("/api/proxy", methods=["GET"])
def api_proxy():
    target = (request.args.get("url") or "").strip()
    if not target or not target.startswith(("http://", "https://")):
        abort(400)
    try:
        upstream = requests.get(target, headers={"User-Agent": USER_AGENT}, timeout=15)
        return Response(
            upstream.content,
            status=upstream.status_code,
            content_type=upstream.headers.get("Content-Type", "image/jpeg"),
        )
    except Exception:
        abort(502)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"ZaeLabs X / Twitter Downloader running at http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
