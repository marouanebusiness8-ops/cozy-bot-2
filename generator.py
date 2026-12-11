import json, os, random, shutil, subprocess, time
from urllib.parse import quote
import requests
from dotenv import load_dotenv

import stock

load_dotenv()
POLLINATIONS_API_KEY = os.environ.get("POLLINATIONS_API_KEY", "").strip()
FREESOUND_API_KEY = os.environ.get("FREESOUND_API_KEY", "").strip()
VIDEO_DURATION_MINUTES = int(os.environ.get("VIDEO_DURATION_MINUTES", "180"))
TEST_MODE = os.environ.get("TEST_MODE", "false").lower() == "true"
# crf 18 = ~4 Go pour 3 h, crf 23 = ~1,8 Go pour une qualite visuellement identique sur une image quasi fixe
VIDEO_CRF = os.environ.get("VIDEO_CRF", "23")
# debit mesure sur de vraies sequences video : crf 27 + debruitage ~2,8 Mbps (~3,7 Go pour 3 h)
STOCK_CRF = os.environ.get("STOCK_CRF", "27")

SCENES = [
    ("Cozy Rainy Luxury Bedroom", "architectural digest interior photography, ultra photorealistic modern luxury bedroom at night, plush king bed with linen pillows, warm amber bedside lamps glowing softly, floor to ceiling glass window overlooking rainy Tokyo skyline with bokeh city lights, moody dark aesthetic, 35mm lens, f/1.8, 8k uhd, no text", "rain"),
    ("Warm Amber Cabin Sanctuary", "architectural interior photography, ultra photorealistic cozy dark wood A-frame cabin bedroom at night, warm golden wall sconces, cashmere blankets, large panoramic window with misty rainy pine forest outside, deep shadows, cinematic lighting, 35mm photography, 8k uhd, no text", "rain"),
    ("Candlelit Penthouse Lounge", "luxury interior design photography, ultra photorealistic cozy modern lounge at night, glowing pillar candles on dark oak table, velvet armchair, rain-streaked panoramic window with blurred city lights, warm tungsten lighting, 8k uhd, no text", "embers"),
    ("Midnight Rainy Lake Villa", "architectural photography, ultra photorealistic minimalist modern bedroom overlooking a dark calm lake at night, indirect warm LED cove lighting, floor to ceiling glass window with heavy rain outside, serene cozy atmosphere, 35mm lens, 8k uhd, no text", "rain"),
    ("Snowbound Timber Cabin", "architectural interior photography, ultra photorealistic warm wooden cabin interior at night, thick snow falling outside a wide window, wool blankets, glowing cast iron stove, amber lamp light on pine walls, cozy winter atmosphere, 35mm, 8k uhd, no text", "snow"),
    ("Old Library Reading Room", "photorealistic dark academia library at night, floor to ceiling wooden bookshelves, brass reading lamp casting a warm pool of light, leather armchair, dust motes in the light beam, moody cinematic photography, 8k uhd, no text", "dust"),
    ("Lighthouse Keeper Room", "photorealistic stone lighthouse keeper room at night, circular window with stormy ocean and rain outside, warm oil lamp, wool sweater on wooden chair, weathered wood beams, dramatic moody lighting, 35mm, 8k uhd, no text", "rain"),
    ("Converted Van Rainy Night", "photorealistic cozy camper van interior at night, rain on the windows, warm string lights, small wood stove, plaid blanket, mountain forest visible through fogged glass, intimate cinematic lighting, 8k uhd, no text", "rain"),
    ("Tatami Room Rain Garden", "photorealistic traditional Japanese tatami room at night, shoji screens open onto a rainy mossy garden, warm paper lantern glow, low wooden table with tea set, soft shadows, cinematic 35mm, 8k uhd, no text", "rain"),
    ("Moroccan Riad Courtyard", "photorealistic Moroccan riad bedroom at night, carved wooden screens, brass lanterns casting patterned light, deep red and ochre fabrics, small fountain courtyard with rain, warm candlelight, 8k uhd, no text", "embers"),
    ("Treehouse Canopy Cabin", "photorealistic wooden treehouse cabin interior at night, warm lantern light, rain dripping from leaves outside large open window, hanging plants, knitted blanket on a low bed, magical cozy atmosphere, 35mm, 8k uhd, no text", "rain"),
    ("Parisian Attic Apartment", "photorealistic charming Parisian attic apartment at night, sloped ceiling with skylight showing rainy rooftops, warm bedside lamp, vintage armchair, books on the floor, soft golden light, 35mm, 8k uhd, no text", "rain"),
    ("Nordic Sauna Retreat", "photorealistic Finnish sauna interior at night, warm glowing wood, stone stove with soft embers, steam in the air, view through small window to snowy pines, intimate amber light, 8k uhd, no text", "embers"),
    ("Fireplace Study Nook", "photorealistic study at night with a stone fireplace, glowing embers and soft flames, leather wingback chair, stack of old books, warm orange light on wood panels, cozy cinematic atmosphere, 8k uhd, no text", "embers"),
    ("Icelandic Glass Cabin", "photorealistic glass-walled cabin in Iceland at night, snow falling outside, aurora hints on the horizon, warm minimal interior with sheepskin rugs, wood stove glowing, cinematic 35mm, 8k uhd, no text", "snow"),
    ("Industrial Loft Storm Night", "photorealistic industrial loft bedroom at night, tall factory windows with heavy rain, exposed brick, warm edison bulbs, dark linen bed, moody urban atmosphere, cinematic photography, 8k uhd, no text", "rain"),
    ("Greenhouse Winter Shelter", "photorealistic small glass greenhouse at night, snow on the roof, warm string lights, wicker chair and blankets among plants, condensation on the glass, soft golden glow, 8k uhd, no text", "snow"),
    ("Cliff House Storm Watch", "photorealistic modern cliff house bedroom at night, floor to ceiling window with storm waves and rain, warm interior lamps, minimal furniture, dramatic cinematic lighting, 35mm, 8k uhd, no text", "rain"),
    ("Desert Tent Starlight", "photorealistic luxury desert tent at night, warm lantern light on woven rugs and cushions, open view to starry sky and dunes, soft wind, intimate amber atmosphere, 8k uhd, no text", "dust"),
    ("Alpine Chalet Bedroom", "photorealistic alpine chalet bedroom at night, heavy snow outside wooden shutters, warm bedside lamps, carved wood walls, fur blanket, glowing fireplace, cozy cinematic 35mm, 8k uhd, no text", "snow"),
    ("Rainy Train Compartment", "photorealistic vintage train sleeper compartment at night, rain streaking the window, warm reading lamp, velvet seat, book and cup of tea, motion blur of passing lights, cinematic, 8k uhd, no text", "rain"),
    ("Chefchaouen Blue Room", "photorealistic traditional Moroccan blue room at night, brass lantern warm light, carved wooden bed, rain outside a small window, woven textiles, serene moody atmosphere, 8k uhd, no text", "rain"),
    ("Forest A-Frame Fireplace", "photorealistic A-frame cabin interior at night, tall triangular window with rain in dark pine forest, stone fireplace glowing, sheepskin on wooden floor, warm amber lighting, 8k uhd, no text", "embers"),
    ("Cabin Porch Snowfall", "photorealistic wooden cabin porch at night, thick snowfall, warm lantern hanging from the beam, snow on the railing, forest in darkness, cozy cinematic atmosphere, 8k uhd, no text", "snow"),
]


def pick_scene():
    """Choisit un decor different des derniers utilises (lu dans history.json)."""
    used = []
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r", encoding="utf-8") as f:
                hist = json.load(f).get("videos", [])
            used = [v.get("theme", "").split(" | ")[0] for v in hist][-8:]
        except Exception:
            used = []
    dispo = [i for i, s in enumerate(SCENES) if s[0] not in used]
    if not dispo:
        dispo = list(range(len(SCENES)))
    idx = random.choice(dispo)
    print(f"      Decor choisi : {SCENES[idx][0]} (inutilise sur les {len(used)} derniers)", flush=True)
    return idx


def make_thumbnail(src="remotion-scene/public/room.jpg", out="thumbnail.jpg"):
    """Miniature YouTube 1280x720 : c'est ce qui fait le taux de clic."""
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", src,
             "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
                    "eq=contrast=1.12:saturation=1.25:brightness=0.04,unsharp=5:5:1.0",
             "-q:v", "3", out],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )
        print(f"      Miniature generee : {out}", flush=True)
        return out
    except Exception as e:
        print(f"      Miniature: echec ({e})", flush=True)
        return None

def generate_photorealistic_room(prompt, out_img="remotion-scene/public/room.jpg"):
    os.makedirs(os.path.dirname(out_img), exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0"}
    if POLLINATIONS_API_KEY:
        headers["Authorization"] = f"Bearer {POLLINATIONS_API_KEY}"
    seed = random.randint(1, 999999)
    for model in ["flux", "turbo", "zimage"]:
        for attempt in (1, 2):
            try:
                print(f"Generation image IA photorealiste ({model}, essai {attempt}/2)...", flush=True)
                url = (
                    f"https://image.pollinations.ai/prompt/{quote(prompt, safe='')}"
                    f"?model={model}&width=1920&height=1080&nologo=true&seed={seed}"
                )
                r = requests.get(url, headers=headers, timeout=180)
                ctype = r.headers.get("content-type", "")
                if r.status_code == 200 and ctype.startswith("image/") and len(r.content) > 60000:
                    with open(out_img, "wb") as f:
                        f.write(r.content)
                    shutil.copy(out_img, "background.jpg")
                    print(f"SUCCES Image IA 1080p generee avec {model} ({len(r.content)//1024} Ko) !", flush=True)
                    return
                # 402 = quota gratuit (1 image / 45 s par IP), 503 = service sature
                if r.status_code in (402, 503) and attempt == 1:
                    wait = 50 if r.status_code == 402 else 15
                    print(f"  {model}: HTTP {r.status_code}, nouvelle tentative dans {wait}s...", flush=True)
                    time.sleep(wait)
                    continue
                print(f"  Skip {model}: HTTP {r.status_code} {r.text[:100]}", flush=True)
                break
            except Exception as e:
                print(f"Skip {model}: {e}", flush=True)
                break
    if os.path.exists("background.jpg"):
        shutil.copy("background.jpg", out_img)
        print("Utilisation de background.jpg local en secours.", flush=True)
    else:
        raise RuntimeError("Impossible de generer ou trouver une image de fond.")

def get_calm_music():
    sounds = []
    if FREESOUND_API_KEY:
        for q in ["crackling fireplace", "gentle rain window", "cozy fire ambience"]:
            if len(sounds) >= 2:
                break
            try:
                r = requests.get(
                    "https://freesound.org/apiv2/search/text/",
                    params={"query": q, "filter": "duration:[30 TO 600]", "token": FREESOUND_API_KEY, "fields": "id,previews", "page_size": 8},
                    timeout=20
                )
                if r.status_code != 200:
                    print(f"  Freesound '{q}': HTTP {r.status_code} {r.text[:120]}", flush=True)
                    continue
                res = r.json().get("results", [])
                random.shuffle(res)
                for it in res:
                    p = it.get("previews", {}).get("preview-hq-mp3")
                    if p:
                        sr = requests.get(p, timeout=60)
                        if sr.status_code == 200 and len(sr.content) > 200000:
                            fn = f"music_{it['id']}.mp3"
                            with open(fn, "wb") as f:
                                f.write(sr.content)
                            sounds.append(fn)
                            print(f"  Musique: {fn} ({len(sr.content)//1024} Ko)", flush=True)
                            break
            except Exception as e:
                print(f"  Freesound '{q}': {e}", flush=True)
    if len(sounds) < 2 and os.path.isdir("sounds"):
        lf = [os.path.join("sounds", f) for f in os.listdir("sounds") if f.endswith(".mp3")]
        lf.sort(key=lambda x: os.path.getsize(x), reverse=True)
        for f in lf:
            if f not in sounds:
                sounds.append(f)
            if len(sounds) >= 2:
                break
    return sounds[:2]

def check_disk_space(dur, mb_per_s=None):
    """Verifie l'espace libre pour la video finale.

    `mb_per_s` : debit video mesure (Mo/s). Si None, on prend une estimation.
    Avec de vraies sequences video le debit est bien plus eleve qu'avec une
    image fixe : 0,27 Mo/s (image) contre ~0,6 Mo/s (video 1080p).
    """
    if mb_per_s is None:
        mb_per_s = 0.60 if (stock.enabled() or stock.local_clips()) else 0.27
    need_gb = dur * (mb_per_s + 0.016) / 1024
    free_gb = shutil.disk_usage(".").free / (1024 ** 3)
    print(f"      Espace disque : {free_gb:.2f} Go libres / ~{need_gb:.2f} Go necessaires", flush=True)
    if free_gb < need_gb * 1.10:
        raise RuntimeError(
            f"Espace insuffisant : {free_gb:.2f} Go libres alors qu'il faut ~{need_gb:.2f} Go "
            f"(debit mesure {mb_per_s:.2f} Mo/s). Libere du disque puis relance."
        )

def read_history_themes():
    if not os.path.exists("history.json"):
        return []
    try:
        with open("history.json", "r", encoding="utf-8") as f:
            return [v.get("theme", "") for v in json.load(f).get("videos", [])]
    except Exception:
        return []


def main():
    dur = 18 if TEST_MODE else VIDEO_DURATION_MINUTES * 60
    check_disk_space(dur)
    hist = read_history_themes()
    use_stock = stock.enabled() or bool(stock.local_clips())

    if use_stock:
        name, queries, effect = stock.pick_theme(hist)
        prompt = f"stock footage: {name}"
        print("[1/4] Telechargement de vraies sequences video...", flush=True)
        clips = stock.collect((name, queries, effect), count=1)
        if not clips:
            raise RuntimeError(
                "Aucun clip video : ajoute PEXELS_API_KEY ou PIXABAY_API_KEY dans .env, "
                "ou depose des .mp4 dans stock_clips/."
            )
        print("[2/4] Assemblage de la boucle (fondus enchaines)...", flush=True)
        stock.build_loop(clips, "loop_clip.mp4", crf=STOCK_CRF)
        # controle d'espace avec le debit REEL (une video pese 2 a 3x une image fixe)
        rate_mbps = stock.probe_bitrate_mbps("loop_clip.mp4")
        if rate_mbps > 0:
            check_disk_space(dur, rate_mbps / 8.0)
        stock.make_thumbnail("loop_clip.mp4")
    else:
        idx = pick_scene()
        name, prompt, effect = SCENES[idx]

        print("[1/4] Generation decor photorealiste IA...", flush=True)
        generate_photorealistic_room(prompt, "remotion-scene/public/room.jpg")
        make_thumbnail()

        print("[2/4] Rendu animation Remotion (boucle parfaite 6s)...", flush=True)
        props = json.dumps({"variant": idx, "effect": effect})
        subprocess.run(
            ["npx", "remotion", "render", "CozyRoom", "../loop_clip.mp4", f"--props={props}", f"--crf={VIDEO_CRF}"],
            cwd="remotion-scene",
            check=True
        )

    print("[3/4] Musique piano calme & mixage doux...", flush=True)
    s = get_calm_music()
    if not s:
        raise RuntimeError("Aucune musique: Freesound vide et dossier sounds/ vide.")
    if len(s) < 2:
        s = [s[0], s[0]]
    fo = max(1, dur - 3)
    fc_a = (
        f"[0:a]atrim=start=3:duration={dur},asetpts=PTS-STARTPTS,volume=0.85,lowpass=f=3800,afade=t=in:st=0:d=3,afade=t=out:st={fo}:d=3[a0];"
        f"[1:a]atrim=start=3:duration={dur},asetpts=PTS-STARTPTS,volume=0.30,lowpass=f=3200,afade=t=in:st=0:d=3,afade=t=out:st={fo}:d=3[a1];"
        f"[a0][a1]amix=inputs=2:duration=first:normalize=0[a]"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-stream_loop", "-1", "-i", s[0], "-stream_loop", "-1", "-i", s[1], "-filter_complex", fc_a, "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "128k", "-t", str(dur), "ambient.mp3"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )

    print(f"[4/4] Assemblage final ({dur // 60} min / {dur}s)...", flush=True)
    subprocess.run(
        ["ffmpeg", "-y", "-stream_loop", "-1", "-i", "loop_clip.mp4", "-i", "ambient.mp3", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-t", str(dur), "cozy_room_ambience.mp4"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    for inter in ("loop_clip.mp4", "ambient.mp3"):
        if os.path.exists(inter):
            os.remove(inter)

    ambiance = {
        "rain": "Rain", "snow": "Snowfall", "embers": "Fireplace", "dust": "Soft Lantern Light",
        "fireplace": "Fireplace", "snowfall": "Snowfall", "ocean": "Ocean Storm",
        "mist": "Mist", "candle": "Candlelight", "stars": "Starry Night",
        "lake": "Lake", "desert": "Desert", "aurora": "Aurora",
    }.get(effect, "Rain")
    tag = ambiance.lower().replace(" ", "")
    hours = max(1, round((VIDEO_DURATION_MINUTES if not TEST_MODE else 180) / 60))

    if use_stock:
        title = f"{name} 4K | Crackling Fireplace & Gentle Rain for Deep Sleep, Study & Relaxation ({hours} Hours)"
        credits = "Footage: free stock video (Pexels/Pixabay license). Music: Freesound (Creative Commons)."
    else:
        title = f"{name} 4K | {ambiance} & Calm Piano for Deep Sleep ({hours} Hours)"
        credits = "Visuals generated with AI. Music: Freesound (Creative Commons)."

    meta = {
        "theme": f"{name} | Calm Piano",
        "room_prompt": prompt,
        "effect": effect,
        "sound_queries": ["relaxing piano", "calm ambient music"],
        "duration_seconds": dur,
        "youtube_title": title,
        "youtube_description": (
            f"{hours} hours of a cozy {name.lower()} ambience with calm piano music "
            "for deep sleep, studying, reading and relaxation.\n\n"
            f"{credits}\n\n"
            f"#cozyroom #calmmusic #relaxingpiano #sleepmusic #{tag} #ambience"
        ),
        "youtube_tags": ["cozy room", "calm music", "relaxing piano", "sleep music", "4k ambience", tag],
        "thumbnail": "thumbnail.jpg" if os.path.exists("thumbnail.jpg") else None,
    }
    with open("last_metadata.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("TERMINE !", flush=True)

if __name__ == "__main__":
    main()
