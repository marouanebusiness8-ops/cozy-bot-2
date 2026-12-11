with open("/home/marouane/cozy-bot/generator.py", "r", encoding="utf-8") as f:
    text = f.read()

# Coupe à partir de def main() et réécrit proprement avec les bonnes URLs complètes
idx = text.find("def main():")
if idx != -1:
    text = text[:idx]

text = text.replace(
    'url = f"https://pollinations.ai{encoded}?width=1920&height=1080&nologo=true&seed={seed}"',
    'url = f"https://pollinations.ai{encoded}?width=1920&height=1080&nologo=true&seed={seed}"'
)
text = text.replace(
    '"https://freesound.org",',
    '"https://freesound.org",'
)

tail = '''def main():
    history = load_history()
    duration_seconds = 15 if TEST_MODE else VIDEO_DURATION_MINUTES * 60

    print("[1/5] Generating concept via LiteLLM...", flush=True)
    data = generate_content(history)
    print(f"      Theme: {data['theme']} | effect: {data.get('effect_type')}", flush=True)

    seed = random.randint(10000, 999999)
    print(f"[2/5] Downloading AI background image (seed={seed})...", flush=True)
    download_image(data["room_prompt"], seed)
    print("      Image OK", flush=True)

    print("[3/5] Fetching sounds...", flush=True)
    sounds = fetch_sounds(data.get("sound_queries", ["rain", "fireplace"]))
    print(f"      Sounds: {sounds}", flush=True)

    print("[4/5] Mixing audio...", flush=True)
    mix_audio(sounds[0], sounds[1], duration_seconds)
    print("      Audio OK", flush=True)

    print(f"[5/5] Generating video ({duration_seconds}s)...", flush=True)
    generate_video(duration_seconds, data.get("effect_type", "dust"))
    print("      Video OK", flush=True)

    with open("current_meta.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
'''

with open("/home/marouane/cozy-bot/generator.py", "w", encoding="utf-8") as f:
    f.write(text + tail)
print("generator.py réparé !")
