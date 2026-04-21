import os
import shutil
import subprocess

def download_youtube_audio(youtube_url, output_path):
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f", "bestaudio",
        "-o", output_path,
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "0",  
        "--embed-thumbnail",     
        "--add-metadata",
        "--force-overwrites",
        youtube_url,
    ]

    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        print(f"Audio downloaded to: {output_path}")
    except subprocess.CalledProcessError as e:
        print("yt-dlp failed with error:")
        print(e.stderr)
        raise

def cleanup(folder_path):
    if os.path.exists(folder_path):
        shutil.rmtree(folder_path)