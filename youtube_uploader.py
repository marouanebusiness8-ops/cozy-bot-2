#!/usr/bin/env python3
"""YouTube uploader for Cozy Room Ambience."""

import argparse
import json
import os
import sys
import time

from dotenv import load_dotenv
import google.auth.transport.requests
import google_auth_oauthlib.flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

load_dotenv()

CLIENT_SECRETS = "client_secrets.json"
TOKEN_FILE = "token.json"
METADATA_FILE = "last_metadata.json"
HISTORY_FILE = "history.json"
YOUTUBE_SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]
DEFAULT_PRIVACY_STATUS = os.environ.get("PRIVACY_STATUS", "public")
CATEGORY_ID = "10"


def get_authenticated_service(auth_only=False):
    from google.oauth2.credentials import Credentials

    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, YOUTUBE_SCOPE)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(google.auth.transport.requests.Request())
        else:
            flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
                CLIENT_SECRETS, YOUTUBE_SCOPE
            )
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(creds.to_json())

    if auth_only:
        print("Authentication successful. Token saved to token.json.")
        sys.exit(0)

    return build("youtube", "v3", credentials=creds)


def set_thumbnail(service, video_id, path):
    try:
        service.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(path, mimetype="image/jpeg"),
        ).execute()
        print(f"Miniature definie pour {video_id}.")
    except Exception as e:
        print(f"Miniature ignoree ({type(e).__name__}): {str(e)[:160]}")


def upload_video(video_path, title, description, tags, privacy_status):
    service = get_authenticated_service()

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": CATEGORY_ID,
        },
        "status": {
            "privacyStatus": privacy_status, "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        video_path,
        chunksize=-1,
        resumable=True,
        mimetype="video/mp4",
    )

    request = service.videos().insert(
        part="snippet,status,localizations",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Uploaded {int(status.progress_percent * 100)}%.")

    video_id = response["id"]
    print(f"Video uploaded successfully! ID: {video_id}")
    return video_id


def update_history(video_id, metadata):
    if not os.path.exists(HISTORY_FILE):
        history = {"videos": []}
    else:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)

    entry = {
        "theme": metadata.get("theme", ""),
        "room_prompt": metadata["room_prompt"],
        "sound_queries": metadata.get("sound_queries", []),
        "youtube_title": metadata["youtube_title"],
        "youtube_description": metadata["youtube_description"],
        "youtube_tags": metadata["youtube_tags"],
        "duration_seconds": metadata.get("duration_seconds", metadata.get("duration_minutes", 0) * 60),
        "youtube_video_id": video_id,
        "created_at": metadata.get("created_at", time.strftime("%Y-%m-%d %H:%M:%S")),
    }

    history["videos"].append(entry)

    if len(history["videos"]) > 50:
        history["videos"] = history["videos"][-50:]

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def cleanup_temp_files():
    # Ne supprime que les fichiers produits par CE run.
    # background.jpg et music_*.mp3 sont volontairement conserves :
    # le premier sert de secours si Pollinations tombe, les seconds evitent
    # de re-telecharger la musique a chaque passage.
    for f in ("cozy_room_ambience.mp4", "loop_clip.mp4", "ambient.mp3"):
        if os.path.exists(f):
            try:
                os.remove(f)
            except OSError:
                pass


def main():
    parser = argparse.ArgumentParser(description="YouTube uploader for Cozy Room Ambience")
    parser.add_argument("--auth", action="store_true", help="Run only OAuth authentication")
    parser.add_argument("--privacy", choices=["public", "private"], default=DEFAULT_PRIVACY_STATUS,
                        help="Video privacy status")
    args = parser.parse_args()

    if args.auth:
        get_authenticated_service(auth_only=True)

    video_files = [f for f in os.listdir(".") if f.endswith(".mp4") and "cozy" in f.lower()]
    if not video_files:
        print("No video file found to upload.")
        sys.exit(1)

    video_path = video_files[0]

    if not os.path.exists(METADATA_FILE):
        print(f"Metadata file {METADATA_FILE} not found.")
        sys.exit(1)

    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    title = metadata["youtube_title"]
    description = metadata["youtube_description"]
    tags = metadata["youtube_tags"]
    privacy = args.privacy if args.privacy else DEFAULT_PRIVACY_STATUS

    intl_tags = ["bruit de pluie pour dormir", "sonido de lluvia para dormir", "regengeräusche zum schlafen", "som de chuva para dormir", "雨の音 睡眠"]
    tags = list(dict.fromkeys((tags or []) + intl_tags))[:25]
    video_id = upload_video(video_path, title, description, tags, privacy)

    thumb = metadata.get("thumbnail") or ("thumbnail.jpg" if os.path.exists("thumbnail.jpg") else None)
    if thumb and os.path.exists(thumb):
        set_thumbnail(get_authenticated_service(), video_id, thumb)

    update_history(video_id, metadata)

    cleanup_temp_files()
    print("Temporary files cleaned up.")


if __name__ == "__main__":
    main()
