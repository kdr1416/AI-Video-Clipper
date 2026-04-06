import traceback
from src.config import VIDEO_INPUT
from src.transcriber import get_transcript
from src.analyzer import ask_gemini_for_highlights, refine_highlights
from src.video_editor import process_and_cut

def print_clip_info(idx, clip, segments):
    print(f"\n[{idx}] 🌟 {clip['title']} ({clip['start']}s -> {clip['end']}s)")
    print(f"   💡 LÝ DO: {clip['reason']}")
    print(f"   🔥 HOOK: {clip['hook_desc']}")
    
    # Render text for preview
    texts = []
    for s in segments:
        if float(s["start"]) < float(clip["end"]) and float(s["end"]) > float(clip["start"]):
            texts.append(s["text"])
    full_text = " ".join(texts)
    print(f"   📜 NỘI DUNG:\n      {full_text}")

def review_loop(transcript_data):
    accepted_clips = []
    rejected_clips = []
    
    while True:
        raw_highlights = ask_gemini_for_highlights(
            transcript_data["script"], 
            rejected_clips=rejected_clips, 
            accepted_clips=accepted_clips
        )
        
        print("\n" + "="*60)
        print("🤖 AI ĐÃ TÌM THẤY CÁC CLIP TIỀM NĂNG SAU:")
        for i, clip in enumerate(raw_highlights, 1):
            print_clip_info(i, clip, transcript_data["segments"])
            
        print("\n" + "="*60)
        print("MỜI BẠN DUYỆT (Nhập lệnh rồi nhấn Enter):")
        print("- [Enter / y] : Tuyệt vời! Duyệt tất cả list này và Render.")
        print("- [1,3]       : Chỉ lấy clip 1 và 3, kết thúc vòng duyệt.")
        print("- [r]         : Chê! Bỏ tất cả, bắt AI tìm ra một list mới.")
        print("- [r 1,3]     : Giữ lại clip 1 và 3, bắt AI chém thêm clip MỚI.")
        
        choice = input("\n👉 Lựa chọn của bạn: ").strip().lower()
        
        if choice in ['', 'y', 'yes', 'enter']:
            accepted_clips.extend(raw_highlights)
            break
            
        elif choice == 'r':
            rejected_clips.extend(raw_highlights)
            print("\n🔄 Đang gom rác và ra lệnh AI suy luận lại...")
            
        elif choice.startswith('r'):
            # e.g 'r 1,3' hay 'r1,3'
            raw_nums = choice.replace('r', '').replace(' ', '')
            nums = raw_nums.split(',') if raw_nums else []
            try:
                selected_indices = [int(n) - 1 for n in nums if n.isdigit()]
                for i, clip in enumerate(raw_highlights):
                    if i in selected_indices:
                        accepted_clips.append(clip)
                    else:
                        rejected_clips.append(clip)
                print(f"\n🔄 Đã ghim {len(selected_indices)} clip. Đang ép AI tìm thêm...")
            except Exception as e:
                print(f"⚠️ Lỗi cú pháp: {e}. Vui lòng thử lại lệnh r.")
                
        else:
            # e.g '1,3'
            nums = choice.replace(' ', '').split(',')
            try:
                selected_indices = [int(n) - 1 for n in nums if n.isdigit()]
                if not selected_indices:
                    print("⚠️ Cú pháp không hợp lệ. Coi như bạn chọn [r] tìm lại toàn bộ.")
                    rejected_clips.extend(raw_highlights)
                    continue

                for i in selected_indices:
                    accepted_clips.append(raw_highlights[i])
                break
            except Exception as e:
                print(f"⚠️  Lỗi gõ phím: {e}. Coi như chối bỏ và tìm lại.")
                rejected_clips.extend(raw_highlights)
                
    return accepted_clips

def build_pipeline():
    try:
        print(f"Bắt đầu pipeline tự động trích xuất Video: {VIDEO_INPUT}")
        
        # 1. Lên transcript
        transcript_data = get_transcript(VIDEO_INPUT)

        # 2. Suy luận bằng AI + Vòng lặp Human-in-the-loop
        final_picks_raw = review_loop(transcript_data)
        
        if not final_picks_raw:
             print("🚫 Bạn đã không duyệt clip nào. Hủy tiến trình.")
             return

        # 3. Tính toán và tinh chỉnh khung hình
        refined_highlights = refine_highlights(final_picks_raw, transcript_data)

        if not refined_highlights:
            raise ValueError("Không tìm được highlight hợp lệ sau khi refine.")

        # 4. Render
        process_and_cut(VIDEO_INPUT, refined_highlights, transcript_data["segments"])

        print("\n🎉 [SUCCESS] Pipeline đã hoàn tất thành công.")
    except Exception as e:
        print(f"\n💥 [SYSTEM ERROR] Đã xảy ra lỗi trong quá trình biên tập:")
        traceback.print_exc()

if __name__ == "__main__":
    build_pipeline()
