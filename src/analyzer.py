import json
import re
from typing import List, Dict, Any, Tuple
from pydantic import ValidationError
from google import genai

from .config import GOOGLE_API_KEY, SNAP_TOLERANCE_SEC, HighlightItem
from .utils import clean_filename, normalize_whitespace

# Khởi tạo Gemini client một lần ở đây
client = genai.Client(api_key=GOOGLE_API_KEY)

def safe_validate_highlight_item(item: Dict[str, Any]) -> Dict[str, Any]:
    try:
        # Pydantic v2
        return HighlightItem.model_validate(item).model_dump()
    except AttributeError:
        # Pydantic v1 fallback
        return HighlightItem.parse_obj(item).dict()

def safe_parse_highlights(raw_text: str) -> List[Dict[str, Any]]:
    clean = re.sub(r"```json|```", "", raw_text).strip()
    data = json.loads(clean)

    if not isinstance(data, list):
        raise ValueError("Gemini không trả về JSON list.")

    validated = []
    for item in data:
        validated.append(safe_validate_highlight_item(item))

    return validated

def ai_correct_transcript(transcript_data: Dict[str, Any]) -> Dict[str, Any]:
    print("✨ Đang gửi danh sách câu cho AI sửa chính tả...")
    
    segments = transcript_data.get("segments", [])
    if not segments:
        return transcript_data
        
    input_lines = [f"{i}|{s['text']}" for i, s in enumerate(segments)]
    input_text = "\n".join(input_lines)
    
    prompt = f"""
Mày là một chuyên gia hiệu đính tiếng Việt (Proofreader).
Dưới đây là một danh sách các câu từ Video Transcript được đánh mã ID.
Hãy tìm và sửa các lỗi chính tả, lỗi nhận diện sai từ thuật ngữ tiếng Anh, tên riêng... (Ví dụ: "cáp cút" sửa thành "CapCut", "chát gi pi ti" sửa thành "ChatGPT").

QUAN TRỌNG: Mày KHÔNG ĐƯỢC trả về toàn bộ danh sách. Mày CHỈ trả về NHỮNG CÂU SAU KHI ĐÃ SỬA LỖI theo đúng định dạng `ID|Câu đã sửa`.
Nếu một câu không có lỗi gì cần sửa, hãy BỎ QUA câu đó. Không giải thích.

INPUT:
{input_text}
"""
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        
        output_text = response.text.strip()
        
        for line in output_text.split('\n'):
            line = line.strip()
            if not line:
                continue
            
            match = re.match(r"^(\d+)\s*\|\s*(.*)$", line)
            if match:
                idx = int(match.group(1))
                new_text = match.group(2).strip()
                if 0 <= idx < len(segments):
                    segments[idx]["text"] = new_text

        formatted_script = "\n".join(
            f"{s['start']:.2f}-{s['end']:.2f}: {s['text']}"
            for s in segments
        )
        
        transcript_data["script"] = formatted_script
        transcript_data["segments"] = segments
        transcript_data["is_ai_corrected"] = True
        
        print(f"✔️ Đã sửa lỗi chính tả bằng AI (Only-Diff).")
        
    except Exception as e:
        print(f"⚠️ Cảnh báo: Lỗi khi chạy AI Proofreader: {e} -> Kệ, bỏ qua.")
        
    return transcript_data

def build_highlight_prompt(script: str, rejected_clips: List[Dict[str, Any]] = None, accepted_clips: List[Dict[str, Any]] = None, max_clips: int = 5, min_clip_len: int = 15, max_clip_len: int = 60) -> str:
    target_clips = max_clips
    if accepted_clips:
        target_clips = max(1, max_clips - len(accepted_clips))

    prompt = f"""
Mày là một chuyên gia biên tập video short-form (TikTok, Reels, Shorts), cực mạnh về retention rate.
Hãy phân tích transcript và chọn ra TỐI ĐA {target_clips} đoạn highlight MỚI có tiềm năng viral nhất.

YÊU CẦU:
1. Mỗi clip phải có hook rõ trong 3-5 giây đầu.
2. Body phải mạch lạc, không cắt vụn.
3. PAYOFF rõ ràng: kết thúc có điểm nhấn, không bị cụt.
4. Độ dài cuối cùng phải nằm trong khoảng {min_clip_len}-{max_clip_len} giây.
5. title phải là tiếng Việt KHÔNG DẤU, nối bằng dấu gạch dưới.
6. start/end phải là timestamp thật, bám sát transcript.
7. Chỉ chọn những đoạn mạnh nhất, không chọn các đoạn trùng ý nhau.
8. THÔNG TIN có giá trị thực tế: người xem học được gì, giải quyết vấn đề gì
TUYỆT ĐỐI KHÔNG CHỌN:
- Đoạn chào hỏi, giới thiệu chung chung
- Đoạn chuyển tiếp, tóm tắt lại những gì đã nói
- Đoạn thiếu context (nghe không hiểu nếu không xem từ đầu)
- Đoạn trùng ý với clip khác đã chọn

TRẢ VỀ DUY NHẤT JSON LIST HỢP LỆ, KHÔNG markdown, KHÔNG giải thích ngoài JSON.
"""

    if rejected_clips:
        prompt += "\nLƯU Ý QUAN TRỌNG VỀ ĐOẠN ĐÃ TỪ CHỐI LẦN TRƯỚC:\n"
        for i, c in enumerate(rejected_clips, 1):
            prompt += f"- Bị từ chối: {c['start']}s -> {c['end']}s | {c['title']}\n"
        prompt += "=> Cấm lặp lại y xì đúc các clip này. Bạn CÓ THỂ khai thác lại ý tưởng của đoạn bị từ chối bằng cách MỞ RỘNG / THU HẸP thời gian (start-end) để tạo thành một clip hoàn toàn mới, hoặc tốt nhất là ĐỔI TRỌNG TÂM sang đoạn khác.\n"

    if accepted_clips:
        prompt += "\nCÁC CLIP MÀ TÔI ĐÃ CHỐT DUYỆT RỒI (Không cắt đè vào mốc thời gian này nữa):\n"
        for i, c in enumerate(accepted_clips, 1):
            prompt += f"- Đã chốt duyệt: {c['start']}s -> {c['end']}s\n"

    prompt += f"""
FORMAT:
[
  {{
    "start": 12.34,
    "end": 48.90,
    "title": "mot_tieu_de_khong_dau",
    "hook_desc": "Mo ta hook cua doan nay",
    "reason": "Tai sao doan nay co kha nang viral"
  }}
]

TRANSCRIPT:
{script}
"""
    return prompt.strip()

def ask_gemini_for_highlights(script: str, rejected_clips: List[Dict[str, Any]] = None, accepted_clips: List[Dict[str, Any]] = None, max_clips: int = 5, min_clip_len: int = 15, max_clip_len: int = 60) -> List[Dict[str, Any]]:
    print("🧠 Bước 2: Gemini đang chọn highlight và trả JSON chuẩn...")

    prompt = build_highlight_prompt(script, rejected_clips, accepted_clips, max_clips, min_clip_len, max_clip_len)
    last_text = None

    for attempt in range(2):
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        last_text = response.text

        try:
            return safe_parse_highlights(last_text)
        except (json.JSONDecodeError, ValidationError, ValueError) as e:
            print(f"⚠️ Parse JSON lỗi ở lần {attempt + 1}: {e}")
            prompt = (
                "JSON trước đó không hợp lệ. "
                "Hãy trả lại DUY NHẤT một JSON LIST hợp lệ, không markdown, không giải thích.\n\n"
                + prompt
            )

    raise ValueError(f"Gemini vẫn trả JSON lỗi. Raw response:\n{last_text}")

def snap_time_to_segments(
    value: float,
    segments: List[Dict[str, Any]],
    key: str,
    tolerance: float = SNAP_TOLERANCE_SEC
) -> float:
    best_value = value
    best_diff = tolerance + 1

    for s in segments:
        candidate = float(s[key])
        diff = abs(candidate - value)
        if diff <= tolerance and diff < best_diff:
            best_value = candidate
            best_diff = diff

    return round(best_value, 2)

def expand_clip(
    start: float,
    end: float,
    total_duration: float,
    min_len: int = 15,
    max_len: int = 60
) -> Tuple[float, float]:
    start = max(0.0, start)
    end = min(total_duration, end)

    if end <= start:
        end = min(total_duration, start + min_len)

    duration = end - start

    if duration < min_len:
        need = min_len - duration
        extend_left = need * 0.4
        extend_right = need * 0.6

        start = max(0.0, start - extend_left)
        end = min(total_duration, end + extend_right)

        if duration < min_len:
            if start == 0:
                end = min(total_duration, start + min_len)
            elif end == total_duration:
                start = max(0.0, end - min_len)

    duration = end - start
    if duration > max_len:
        end = min(total_duration, start + max_len)

    return round(start, 2), round(end, 2)

def overlap_ratio(a: Dict[str, Any], b: Dict[str, Any]) -> float:
    inter = max(0.0, min(a["end"], b["end"]) - max(a["start"], b["start"]))
    shorter = min(a["end"] - a["start"], b["end"] - b["start"])
    return inter / shorter if shorter > 0 else 0.0

def remove_overlaps(highlights: List[Dict[str, Any]], max_clips: int = 5) -> List[Dict[str, Any]]:
    highlights = sorted(highlights, key=lambda x: (x["start"], x["end"]))
    final = []

    for item in highlights:
        keep = True
        for chosen in final:
            if overlap_ratio(item, chosen) > 0.5:
                keep = False
                break
        if keep:
            final.append(item)

    return final[:max_clips]

def refine_highlights(
    raw_highlights: List[Dict[str, Any]],
    transcript_data: Dict[str, Any],
    min_clip_len: int = 15,
    max_clip_len: int = 60,
    max_clips: int = 5
) -> List[Dict[str, Any]]:
    print("✂️ Bước 3: Đang snap timestamp theo transcript và mở rộng clip cho đẹp...")

    segments = transcript_data["segments"]
    total_duration = transcript_data["duration"]
    refined = []

    for item in raw_highlights:
        start = max(0.0, float(item["start"]))
        end = min(total_duration, float(item["end"]))

        start = snap_time_to_segments(start, segments, "start", tolerance=1.5)
        end = snap_time_to_segments(end, segments, "end", tolerance=1.5)

        start, end = expand_clip(start, end, total_duration, min_len=min_clip_len, max_len=max_clip_len)

        start = snap_time_to_segments(start, segments, "start", tolerance=1.0)
        end = snap_time_to_segments(end, segments, "end", tolerance=1.0)

        if end <= start:
            continue

        duration = round(end - start, 2)
        if duration < 8:
            continue

        refined.append({
            "start": start,
            "end": end,
            "title": clean_filename(item["title"]),
            "hook_desc": normalize_whitespace(item["hook_desc"]),
            "reason": normalize_whitespace(item["reason"])
        })

    refined = remove_overlaps(refined, max_clips=max_clips)

    print("📌 Highlight sau refine:")
    for i, h in enumerate(refined, 1):
        print(f"   {i}. {h['start']} -> {h['end']} | {h['title']}")

    return refined
