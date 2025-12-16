import logging
import os
from tools.youtube_caption_transcribe import fetch_youtube_transcript


# -----------------------------
# Logging Configuration
# -----------------------------
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "app.log")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def normalize_youtube_url(url: str) -> str:
    """
    Converts any YouTube Shorts URL to standard watch?v= format.
    Required because YouTubeTranscriptApi cannot read Shorts URLs directly.
    """
    if "youtube.com/shorts/" in url:
        video_id = url.split("shorts/")[1].split("?")[0].split("/")[0]
        normalized = f"https://www.youtube.com/watch?v={video_id}"
        logging.info(f"Normalized Shorts URL -> {normalized}")
        return normalized

    logging.info("URL is already in watch?v= format")
    return url


def main():
    print("=== YouTube Caption Transcript Tool ===")

    youtube_url = input("Enter YouTube video URL: ").strip()
    logging.info(f"User entered URL: {youtube_url}")

    youtube_url = normalize_youtube_url(youtube_url)

    logging.info(f"Calling fetch_youtube_transcript() for URL: {youtube_url}")
    result = fetch_youtube_transcript(youtube_url)

    logging.info(f"Transcript fetch result: {result['status']} for video {result.get('video_id')}")

    print("\n--- RESULT ---")
    print("Status:", result["status"])
    print("Video ID:", result["video_id"])

    if result["status"] == "success":
        print("\nTranscript (first 500 chars):")
        print(result["result"][:500], "...")
    else:
        print("Error:", result["error"])


if __name__ == "__main__":
    main()
