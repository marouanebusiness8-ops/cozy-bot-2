"""Sequences video libres (Pexels / Pixabay) pour l'ambiance cozy.

Remplace l'image IA + pluie synthetique par de vraies videos :
la pluie est vraiment dehors, les flammes bougent vraiment, etc.

Sources acceptees (au moins une cle dans .env) :
  PEXELS_API_KEY   -> https://www.pexels.com/api/   (gratuit, usage commercial OK)
  PIXABAY_API_KEY  -> https://pixabay.com/api/docs/ (gratuit)

Sans cle, on utilise les fichiers deja presents dans stock_clips/ (fallback manuel).
"""

import os
import random

import requests
from dotenv import load_dotenv

# generator.py importe ce module avant d'appeler load_dotenv() : on le fait ici
load_dotenv()

PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "").strip()
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()

CACHE_DIR = "stock_clips"
W, H, FPS = 1920, 1080, 30
MIN_CLIP, MAX_CLIP = 8, 16

# Chaque theme : nom affiche dans le titre, requetes de recherche, hashtag
THEMES = [
    ("Pink Aesthetic Luxury Fireplace", ["pink cozy room fireplace", "aesthetic luxury living room fireplace", "cozy pastel bedroom rain"], "fireplace"),
    ("Girly Cozy Rainy Apartment", ["pink bedroom rain window", "luxury aesthetic apartment night", "cozy pink room candles"], "rain"),
    ("Blush Autumn Fireplace Lounge", ["autumn cozy fireplace room", "aesthetic warm living room fire", "luxury cozy bedroom fireplace"], "fireplace"),
    ("Rose Gold Candlelight Sanctuary", ["pink aesthetic candles cozy", "luxury bedroom warm lights night", "cozy romantic fireplace room"], "candle"),
]

def enabled():
    return bool(PEXELS_API_KEY or PIXABAY_API_KEY)


def pick_theme(history_themes=None):
    """Choisit un theme different des derniers utilises."""
    used = [t.split(" | ")[0] for t in (history_themes or [])][-8:]
    dispo = [t for t in THEMES if t[0] not in used] or THEMES
    theme = random.choice(dispo)
    print(f"      Theme choisi : {theme[0]} ({len(used)} derniers exclus)", flush=True)
    return theme


def _pexels(query, per_page=20):
    try:
        r = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": PEXELS_API_KEY},
            params={"query": query, "orientation": "landscape", "per_page": per_page},
            timeout=30,
        )
    except Exception as e:
        print(f"  Pexels '{query}': {e}", flush=True)
        return []
    if r.status_code != 200:
        print(f"  Pexels '{query}': HTTP {r.status_code}", flush=True)
        return []

    out = []
    for v in r.json().get("videos", []):
        dur = v.get("duration") or 0
        if dur < MIN_CLIP:
            continue
        best = None
        for f in v.get("video_files", []):
            if f.get("file_type") != "video/mp4":
                continue
            w = f.get("width") or 0
            h = f.get("height") or 0
            if w < 1280 or w <= h:
                continue
            # on prefere du 1920 : le 4K est 3x plus lourd pour un gain invisible
            score = abs(w - W) + (5000 if w > W else 0)
            if best is None or score < best[0]:
                best = (score, f)
        if best:
            out.append({
                "id": f"pexels{v['id']}",
                "url": best[1]["link"],
                "width": best[1].get("width"),
                "height": best[1].get("height"),
                "duration": dur,
                "credit": "Pexels",
            })
    return out


def _pixabay(query, per_page=20):
    try:
        r = requests.get(
            "https://pixabay.com/api/videos/",
            params={"key": PIXABAY_API_KEY, "q": query, "video_type": "all",
                    "orientation": "horizontal", "per_page": per_page, "safesearch": "true"},
            timeout=30,
        )
    except Exception as e:
        print(f"  Pixabay '{query}': {e}", flush=True)
        return []
    if r.status_code != 200:
        print(f"  Pixabay '{query}': HTTP {r.status_code}", flush=True)
        return []

    out = []
    for v in r.json().get("hits", []):
        dur = v.get("duration") or 0
        if dur < MIN_CLIP:
            continue
        files = v.get("videos", {})
        for key in ("large", "medium"):
            f = files.get(key) or {}
            w = f.get("width") or 0
            h = f.get("height") or 0
            # large d'abord, mais on refuse le portrait (recadrage trop violent)
            if f.get("url") and w >= 1280 and w > h:
                out.append({
                    "id": f"pixabay{v['id']}",
                    "url": f["url"],
                    "width": w,
                    "height": h,
                    "duration": dur,
                    "credit": "Pixabay",
                })
                break
    return out


def search(query):
    res = []
    if PIXABAY_API_KEY:
        res += _pixabay(query)
    if not res and PEXELS_API_KEY:
        res += _pexels(query)
    random.shuffle(res[:8])
    return res


def download(clip):
    """Telecharge (ou reutilise le cache) et renvoie le chemin local."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, clip["id"] + ".mp4")
    if os.path.exists(path) and os.path.getsize(path) > 200_000:
        return path
    try:
        r = requests.get(clip["url"], stream=True, timeout=120,
                         headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            print(f"  Telechargement {clip['id']}: HTTP {r.status_code}", flush=True)
            return None
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        if os.path.getsize(tmp) < 200_000:
            os.remove(tmp)
            return None
        os.replace(tmp, path)
        size = os.path.getsize(path) // 1024 // 1024
        print(f"  Clip {clip['id']} ({clip['credit']}, {clip['duration']}s, {size} Mo)", flush=True)
        return path
    except Exception as e:
        print(f"  Telechargement {clip['id']}: {e}", flush=True)
        return None


def local_clips():
    if not os.path.isdir(CACHE_DIR):
        return []
    return [os.path.join(CACHE_DIR, f) for f in sorted(os.listdir(CACHE_DIR))
            if f.endswith(".mp4") and not f.endswith(".part")]


def collect(theme, count=1):
    """Renvoie `count` fichiers video correspondant au theme."""
    _, queries, _ = theme
    paths = []
    seen = set()
    queries = list(queries)
    random.shuffle(queries)
    for q in queries:
        if len(paths) >= count:
            break
        for clip in search(q):
            if len(paths) >= count:
                break
            if clip["id"] in seen:
                continue
            seen.add(clip["id"])
            p = download(clip)
            if p:
                paths.append(p)

    if len(paths) < count:
        pool = [p for p in local_clips() if p not in paths]
        random.shuffle(pool)
        for p in pool[: count - len(paths)]:
            paths.append(p)
            print(f"  Clip local reutilise : {p}", flush=True)

    return paths[:count]


def build_loop(clips, out="loop_clip.mp4", crf="27", max_len=14, preset="veryfast", denoise=True):
    """Assemble les clips en une boucle avec fondus enchaines."""
    if not clips:
        raise RuntimeError("Aucun clip video disponible (cle API absente et stock_clips/ vide).")

    # Le debruitage (hqdn3d) divise le debit par ~1,8 sur des images naturelles
    # sans perte visible : c'est ce qui permet 3 h dans ~3 Go.
    pre = "hqdn3d=2:1.5:2:2," if denoise else ""

    per = max(MIN_CLIP, min(max_len, _probe_duration(clips[0])))
    xfade = 1.0
    if len(clips) > 1:
        per = max(MIN_CLIP, min(per, min(_probe_duration(c) for c in clips)))

    parts, labels = [], []
    for i in range(len(clips)):
        parts.append(
            f"[{i}:v]{pre}scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},fps={FPS},setsar=1,format=yuv420p,"
            f"trim=0:{per},setpts=PTS-STARTPTS[v{i}]"
        )
        labels.append(f"[v{i}]")

    fc = ";".join(parts)
    cur = labels[0]
    if len(clips) > 1:
        offset = per - xfade
        for i in range(1, len(clips)):
            fc += f";{cur}{labels[i]}xfade=transition=fade:duration={xfade}:offset={offset:.2f}[x{i}]"
            cur = f"[x{i}]"
            offset += per - xfade

    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", c]
    cmd += ["-filter_complex", fc, "-map", cur, "-an",
            "-c:v", "libx264", "-crf", crf, "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    subprocess_run(cmd)
    total = len(clips) * per - (len(clips) - 1) * xfade
    print(f"      Boucle assemblee : {len(clips)} clips, {total:.0f}s", flush=True)
    return out


def _probe_duration(path):
    try:
        out = os.popen(
            f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{path}"'
        ).read().strip()
        return float(out)
    except Exception:
        return MAX_CLIP


def probe_bitrate_mbps(path):
    """Debit video reel du fichier, en Mbps (0 si illisible)."""
    try:
        out = os.popen(
            f'ffprobe -v error -select_streams v:0 -show_entries stream=bit_rate '
            f'-of csv=p=0 "{path}"'
        ).read().strip()
        if out and out.isdigit() and int(out) > 0:
            return int(out) / 1e6
        out = os.popen(
            f'ffprobe -v error -show_entries format=bit_rate -of csv=p=0 "{path}"'
        ).read().strip()
        return int(out) / 1e6 if out.isdigit() else 0.0
    except Exception:
        return 0.0


def subprocess_run(cmd):
    import subprocess
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        msg = (e.stderr or b"").decode("utf-8", "ignore")[-600:]
        raise RuntimeError(f"ffmpeg a echoue : {msg}") from e


def make_thumbnail(src, out="thumbnail.jpg", at=4.0):
    """Miniature 1280x720 extraite d'une vraie frame de la video."""
    try:
        subprocess_run([
            "ffmpeg", "-y", "-ss", str(at), "-i", src, "-frames:v", "1",
            "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
                   "eq=contrast=1.12:saturation=1.25:brightness=0.04,unsharp=5:5:1.0",
            "-q:v", "3", out,
        ])
        print(f"      Miniature generee depuis la video : {out}", flush=True)
        return out
    except Exception as e:
        print(f"      Miniature: echec ({e})", flush=True)
        return None
