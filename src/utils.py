import re
import subprocess

def clean_filename(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "_", text)
    return text[:80] if text else "untitled"

def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

def ffmpeg_has_encoder(name: str) -> bool:
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            check=False
        )
        return name in result.stdout
    except Exception:
        return False

def choose_video_codec() -> str:
    return "h264_nvenc" if ffmpeg_has_encoder("h264_nvenc") else "libx264"
