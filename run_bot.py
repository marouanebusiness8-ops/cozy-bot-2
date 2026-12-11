#!/usr/bin/env python3
"""Run bot pipeline for Cozy Room Ambience."""

import os
import subprocess
import sys
import time

BOT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BOT_DIR, "bot.log")


def log(msg):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}\n"
    print(line, end="")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line)


def main():
    os.chdir(BOT_DIR)
    log("=== Starting Cozy Bot Pipeline ===")

    # Step 1: Generator
    log("Running generator.py...")
    res = subprocess.run(
        ["python3", "generator.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for line in res.stdout.splitlines():
        log(f"  [gen] {line}")

    if res.returncode != 0:
        log(f"ERROR: generator.py failed with code {res.returncode}")
        sys.exit(res.returncode)

    # Step 2: Uploader
    log("Running youtube_uploader.py...")
    res2 = subprocess.run(
        ["python3", "youtube_uploader.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for line in res2.stdout.splitlines():
        log(f"  [upload] {line}")

    if res2.returncode != 0:
        log(f"ERROR: youtube_uploader.py failed with code {res2.returncode}")
        sys.exit(res2.returncode)

    log("=== Pipeline Finished Successfully ===")


if __name__ == "__main__":
    main()
