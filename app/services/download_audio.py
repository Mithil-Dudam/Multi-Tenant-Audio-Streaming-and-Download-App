import asyncio


async def download_youtube_audio(youtube_url, output_path):
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f",
        "bestaudio",
        "-o",
        output_path,
        "--extract-audio",
        "--audio-format",
        "mp3",
        "--audio-quality",
        "0",
        "--embed-thumbnail",
        "--add-metadata",
        "--force-overwrites",
        youtube_url,
    ]

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode == 0:
            print(f"Successfully downloaded to: {output_path}")
            return True
        else:
            print(f"yt-dlp failed with error: {stderr.decode()}")
            return False

    except Exception as e:
        print(f"System error executing yt-dlp: {e}")
        return False
