import os
from pydantic import BaseModel, Field

# ==========================================
# CONFIG
# ==========================================
VIDEO_INPUT = "input_videos/video_test.mp4"
OUTPUT_DIR = "output_shorts"
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "AIzaSyDFx-fcX7xPW7Es_UREPMizOqGDOR_UEsM")

MAX_CLIPS = 7
MIN_CLIP_LEN = 30
MAX_CLIP_LEN = 60

WHISPER_MODEL_NAME = "medium"  # RTX 4060 8GB Laptop chạy model medium (khứ hồi ~4GB VRAM) rất ngon.
TARGET_FPS = 30
FACE_SAMPLE_EVERY_SEC = 0.3
SNAP_TOLERANCE_SEC = 1.5

# Nếu máy báo lỗi font, đổi lại theo font đang có trong máy
SUBTITLE_FONT = "C:/Windows/Fonts/arial.ttf"
SUBTITLE_FONTSIZE = 52

# ==========================================
# SCHEMA VALIDATION
# ==========================================
class HighlightItem(BaseModel):
    start: float = Field(..., ge=0)
    end: float = Field(..., gt=0)
    title: str
    hook_desc: str
    reason: str
