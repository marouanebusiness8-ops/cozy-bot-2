# Cozy Bot — ambiance cozy 3 h + upload YouTube automatique

Bot qui génère une vidéo d'ambiance (visuel IA + pluie/neige/braises + piano calme),
l'assemble en 3 h avec ffmpeg et la publie sur YouTube. Tourne seul sur GitHub Actions.

## Lancer

```bash
./run.sh              # production : video 3 h + upload YouTube
./run.sh --render     # production sans upload
./run.sh --test       # clip de 18 s, pas d'upload
```

Variables d'environnement utiles (`.env` en local, `env:` dans le workflow en CI) :

| Variable | Défaut | Rôle |
|---|---|---|
| `VIDEO_DURATION_MINUTES` | 180 | durée finale |
| `VIDEO_CRF` | 23 | qualité/taille (18 = très lourd, 23 = ~2,8 Go pour 3 h) |
| `PRIVACY_STATUS` | public | `public` ou `private` |
| `TEST_MODE` | false | clip de 18 s |

## GitHub Actions

- 4 passages par jour : `03:37`, `09:41`, `15:43`, `22:47` **UTC**
- Manuel : onglet **Actions** → *Cozy YouTube Auto Bot* → **Run workflow**
  (cocher `test_mode` pour un clip de 18 s sans upload)
- Secrets requis : `PIXABAY_API_KEY` (ou `PEXELS_API_KEY`), `FREESOUND_API_KEY`, `YOUTUBE_TOKEN_JSON`
  (`POLLINATIONS_API_KEY` seulement si tu utilises le mode secours IA)

## Architecture

```
generator.py          clips video libres -> boucle + fondus -> miniature -> musique -> assemblage ffmpeg
stock.py              telechargement Pexels / Pixabay + assemblage de la boucle
youtube_uploader.py   upload YouTube + miniature + history.json
run_bot.py            enchaine les deux
remotion-scene/       secours : composition CozyRoom sur image IA (si aucune cle stock)
```

## Deux modes de visuel

| Mode | Condition | Rendu |
|---|---|---|
| **Videos libres** (recommande) | `PIXABAY_API_KEY` ou `PEXELS_API_KEY` dans `.env` | 4 vrais clips 1080p, boucle de ~50 s avec fondus enchaine, miniature extraite d'une frame |
| Secours IA | aucune cle stock | image Pollinations + animation Remotion 6 s |

Les clips telecharges sont mis en cache dans `stock_clips/` (ignore par git) :
un clip deja present n'est pas re-telecharge.

Sans cle du tout, tu peux aussi deposer tes propres `.mp4` dans `stock_clips/`.

## Points de vigilance

1. **Token OAuth Google — vérifier le statut de publication.**
   Console Google Cloud → APIs & Services → OAuth consent screen.
   Si *Publishing status = Testing*, le refresh token **expire au bout de 7 jours**
   et les uploads s'arrêtent. Passer en *In production*.
2. **Quota YouTube API** : 10 000 unités/jour, un upload = 1 600 → 6 uploads/jour max.
3. **Minutes GitHub Actions** : repo privé = 2 000 min/mois gratuites.
   Un run ≈ 7-8 min grâce au cache → ~950 min/mois pour 4/jour.
4. **Espace disque local** : 3 h en crf 23 ≈ 2,8 Go + audio. Le script refuse de
   démarrer s'il manque de place (`check_disk_space`).
5. **Pollinations** : 1 image / 45 s par IP, retry automatique (50 s sur 402,
   15 s sur 503). En cas d'échec total, `background.jpg` sert de secours.

## Régénérer le token YouTube

```bash
./venv/bin/python youtube_uploader.py --auth      # ouvre le navigateur
gh secret set YOUTUBE_TOKEN_JSON < token.json
```
