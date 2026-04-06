import os
import json
import cv2
import numpy as np
from typing import List, Dict, Any
import static_ffmpeg
static_ffmpeg.add_paths()

from moviepy import VideoFileClip, TextClip, CompositeVideoClip
import moviepy.video.fx as vfx

from .config import OUTPUT_DIR, TARGET_FPS, FACE_SAMPLE_EVERY_SEC, SUBTITLE_FONT, SUBTITLE_FONTSIZE
from .utils import choose_video_codec, clean_filename

FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

def detect_face_center(frame_rgb: np.ndarray) -> float | None:
    gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)

    faces = FACE_CASCADE.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60)
    )

    if len(faces) == 0:
        return None

    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return float(x + w / 2)


def estimate_clip_subject_center(clip: VideoFileClip, fallback_center: float) -> float:
    centers = []
    t = 0.0

    while t < clip.duration:
        try:
            frame = clip.get_frame(t)
            center = detect_face_center(frame)
            if center is not None:
                centers.append(center)
        except Exception:
            pass

        t += FACE_SAMPLE_EVERY_SEC

    if centers:
        return float(np.median(centers))

    return fallback_center


def get_segments_for_range(
    segments: List[Dict[str, Any]],
    clip_start: float,
    clip_end: float
) -> List[Dict[str, Any]]:
    selected = []

    for s in segments:
        if s["end"] <= clip_start or s["start"] >= clip_end:
            continue

        rel_start = max(0.0, s["start"] - clip_start)
        rel_end = min(clip_end - clip_start, s["end"] - clip_start)

        if rel_end <= rel_start:
            continue

        selected.append({
            "start": round(rel_start, 2),
            "end": round(rel_end, 2),
            "text": s["text"]
        })

    return selected


def build_subtitle_clips(local_segments, video_w, video_h):
    subtitle_clips = []

    for s in local_segments:
        if not s["text"]:
            continue

        txt_clip = (
            TextClip(
                text=s["text"],
                font_size=SUBTITLE_FONTSIZE,
                color="white",
                font=SUBTITLE_FONT,
                stroke_color="black",
                stroke_width=3,
                method="caption",
                size=(int(video_w * 0.9), None),
                text_align="center"
            )
            .with_start(s["start"])
            .with_end(s["end"])
            .with_position(("center", int(video_h * 0.78)))
        )

        subtitle_clips.append(txt_clip)

    return subtitle_clips


def process_and_cut(
    video_input_path: str,
    highlights: List[Dict[str, Any]],
    transcript_segments: List[Dict[str, Any]]
):
    print(f"🎬 Bước 4-5: Render {len(highlights)} clip dọc với subtitle + auto reframe...")

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    codec = choose_video_codec()
    print(f"📦 Codec đang dùng: {codec}")

    video = VideoFileClip(video_input_path)
    original_w, original_h = video.size

    target_w = int(original_h * 9 / 16)
    if target_w % 2 != 0:
        target_w -= 1

    render_report = []

    for i, item in enumerate(highlights, start=1):
        start = float(item["start"])
        end = float(item["end"])
        clean_title = clean_filename(item["title"])
        file_name = f"clip_{i}_{clean_title}_{int(start)}s.mp4"
        output_path = os.path.join(OUTPUT_DIR, file_name)

        print(f"\n--- Đang xuất: {file_name} ({start}s -> {end}s) ---")

        # Đảm bảo start/end không vượt quá duration thật của video
        start = max(0.0, min(start, video.duration - 0.5))
        end = max(start + 1.0, min(end, video.duration))

        short_clip = None
        vertical_clip = None
        final_clip = None
        subtitle_clips = []

        try:
            short_clip = video.subclipped(start, end)

            x_center = estimate_clip_subject_center(short_clip, fallback_center=original_w / 2)
            half_w = target_w / 2
            x_center = max(half_w, min(original_w - half_w, x_center))

            from moviepy.video.fx import Crop

            vertical_clip = short_clip.with_effects([
                vfx.Crop(
                    x_center=x_center,
                    width=target_w,
                    height=original_h
                )
            ])

            # --- TẠM TẮT TÍNH NĂNG SUBTITLE ---
            # local_segments = get_segments_for_range(transcript_segments, start, end)
            # subtitle_clips = build_subtitle_clips(local_segments, target_w, original_h)
            # final_clip = CompositeVideoClip(
            #     [vertical_clip, *subtitle_clips],
            #     size=(target_w, original_h)
            # )
            
            # Xuất thẳng file Crop ra làm file cuối để máy kết xuất nhẹ hơn 1 nửa:
            final_clip = vertical_clip

            ffmpeg_params = ["-pix_fmt", "yuv420p"]
            if codec == "h264_nvenc":
                ffmpeg_params.extend(["-preset", "p4"])

            final_clip.write_videofile(
                output_path,
                codec=codec,
                audio_codec="aac",
                fps=TARGET_FPS,
                threads=4,
                ffmpeg_params=ffmpeg_params,
                logger=None
            )

            render_report.append({
                "file": file_name,
                "start": start,
                "end": end,
                "title": item["title"],
                "hook_desc": item["hook_desc"],
                "reason": item["reason"]
            })

            print(f"✅ Đã xong: {output_path}")

        except Exception as e:
            print(f"❌ Lỗi clip {i}: {e}")

        finally:
            for sub in subtitle_clips:
                try:
                    sub.close()
                except Exception:
                    pass

            for clip_obj in [final_clip, vertical_clip, short_clip]:
                try:
                    if clip_obj is not None:
                        clip_obj.close()
                except Exception:
                    pass

    try:
        with open(os.path.join(OUTPUT_DIR, "highlights_refined.json"), "w", encoding="utf-8") as f:
            json.dump(render_report, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Không lưu được highlights_refined.json: {e}")

    video.close()
