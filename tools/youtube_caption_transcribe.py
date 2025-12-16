import logging
import os
import re
from typing import Optional, List

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript,
)

# ------------------------
# LOGGING SETUP
# ------------------------
logger = logging.getLogger(__name__)
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "app.log")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ------------------------
# HELPERS
# ------------------------
def normalize_youtube_url(url: str) -> str:
    """Converts Shorts URL → normal watch URL."""
    if "youtube.com/shorts/" in url:
        video_id = url.split("shorts/")[1].split("?")[0]
        return f"https://www.youtube.com/watch?v={video_id}"
    return url


def extract_video_id(youtube_url: str) -> Optional[str]:
    """Extracts video ID from YouTube URLs."""
    youtube_url = normalize_youtube_url(youtube_url)

    match = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", youtube_url)
    if match:
        return match.group(1)

    logger.error(f"Could not extract video ID from URL: {youtube_url}")
    return None


# ------------------------
# COOKIE LOADING (optional)
# ------------------------
def load_cookies_file() -> Optional[str]:
    """
    Loads `cookies.txt` if available.
    Needed for restricted videos.
    """
    possible_paths = [
        "www.youtube.com_cookies.txt",
        "./cookies.txt",
        "./yt_cookies.txt"
    ]

    for path in possible_paths:
        if os.path.exists(path):
            logger.info(f"Using cookies file: {path}")
            return path

    logger.info("No cookies file found. Continuing without cookies.")
    return None


# ------------------------
# MAIN FUNCTION
# ------------------------
def fetch_youtube_transcript(youtube_url: str) -> dict:
    """
    Attempts to fetch transcript using:
      1. Manually created captions → BEST
      2. Auto-generated captions
      3. First available track
    """

    youtube_url = normalize_youtube_url(youtube_url)
    video_id = extract_video_id(youtube_url)

    logger.info(f"Attempting to fetch transcript for: {youtube_url} (ID: {video_id})")

    if not video_id:
        return {
            "status": "failed",
            "result": None,
            "error": "Invalid YouTube URL",
            "video_id": None
        }

    cookies = load_cookies_file()

    try:
        # Get list of available transcripts
        if cookies:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id, cookies=cookies)
        else:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        transcript = None

        # 1️⃣ Try manually created transcript
        try:
            transcript = transcript_list.find_manually_created_transcript(["ta", "en", "hi"])
            logger.info("Found manually created transcript.")
        except:
            pass

        # 2️⃣ Try auto-generated transcript
        if not transcript:
            try:
                transcript = transcript_list.find_generated_transcript(["ta", "en", "hi"])
                logger.info("Found auto-generated transcript.")
            except:
                pass

        # 3️⃣ Fall back → first available
        if not transcript:
            try:
                transcript = next(iter(transcript_list))
                logger.info("Found fallback transcript.")
            except StopIteration:
                transcript = None

        if not transcript:
            logger.warning("No transcript available after all attempts.")
            return {
                "status": "failed",
                "result": None,
                "error": "No transcript available for this video.",
                "video_id": video_id,
            }

        # Fetch segments
        data: List[dict] = transcript.fetch()
        full_text = " ".join(x["text"] for x in data)

        logger.info(f"Transcript SUCCESS (len={len(full_text)}) for video: {video_id}")

        return {
            "status": "success",
            "result": full_text,
            "error": None,
            "video_id": video_id,
        }

    except TranscriptsDisabled:
        logger.warning(f"Transcripts disabled for video: {video_id}")
        return {
            "status": "failed",
            "result": None,
            "error": "Transcripts disabled for this video.",
            "video_id": video_id,
        }

    except NoTranscriptFound:
        logger.warning(f"No transcript found: {video_id}")
        return {
            "status": "failed",
            "result": None,
            "error": "No transcript found.",
            "video_id": video_id,
        }

    except CouldNotRetrieveTranscript:
        logger.error(f"Could not retrieve transcript (API-blocked): {video_id}")
        return {
            "status": "failed",
            "result": None,
            "error": "Could not retrieve transcript — YouTube blocked access.",
            "video_id": video_id,
        }

    except Exception as e:
        error_msg = str(e)

        if "no element found" in error_msg:
            logger.error(f"YouTube returned EMPTY transcript XML – transcript exists but API access was blocked. Video: {video_id}")
            return {
                "status": "failed",
                "result": None,
                "error": "YouTube blocked transcript access for this video (empty XML response)",
                "video_id": video_id,
            }

        logger.error(f"Unexpected error for video {video_id}: {e}")
        return {
            "status": "failed",
            "result": None,
            "error": f"Unexpected error: {e}",
            "video_id": video_id,
        }

