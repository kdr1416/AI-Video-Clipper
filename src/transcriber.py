import os
import json
import torch
import whisper
from typing import Dict, Any
from .config import WHISPER_MODEL_NAME
from .utils import normalize_whitespace, clean_filename

def _get_cache_path(path: str) -> str:
    cache_dir = "transcripts"
    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)
    try:
        file_size = os.path.getsize(path)
    except OSError:
        file_size = 0
    video_basename = os.path.basename(path)
    safe_name = clean_filename(video_basename)
    return os.path.join(cache_dir, f"{safe_name}_{file_size}_{WHISPER_MODEL_NAME}.json")

def save_transcript_cache(path: str, data: Dict[str, Any]):
    cache_file = _get_cache_path(path)
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Cảnh báo: Không thể lưu Cache transcript ({e})")

def get_transcript(path: str) -> Dict[str, Any]:
    cache_file = _get_cache_path(path)

    if os.path.exists(cache_file):
        print(f"📦 [CACHE] Mở khóa Transcript Cache: {cache_file} -> Bỏ qua Whisper!")
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)

    print("🚀 Bước 1: Whisper đang nghe video và tạo transcript có cấu trúc...")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    whisper_model = whisper.load_model(WHISPER_MODEL_NAME, device=device)

    result = whisper_model.transcribe(
        path,
        verbose=False,
        fp16=torch.cuda.is_available(),
        initial_prompt="Đây là video tiếng Việt với nội dung hữu ích, nói rõ ràng, không lặp từ.",
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
        compression_ratio_threshold=2.4
    )

    segments = []
    for s in result["segments"]:
        segments.append({
            "start": round(float(s["start"]), 2),
            "end": round(float(s["end"]), 2),
            "text": normalize_whitespace(s["text"])
        })

    formatted_script = "\n".join(
        f"{s['start']:.2f}-{s['end']:.2f}: {s['text']}"
        for s in segments
    )

    duration = segments[-1]["end"] if segments else 0.0

    del whisper_model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    result_data = {
        "script": formatted_script,
        "segments": segments,
        "language": result.get("language", "unknown"),
        "duration": duration,
        "is_ai_corrected": False
    }

    save_transcript_cache(path, result_data)
    return result_data
