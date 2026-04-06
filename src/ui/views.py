import streamlit as st
import os
import traceback
import tkinter as tk
from tkinter import filedialog

from src.transcriber import get_transcript, save_transcript_cache
from src.analyzer import ask_gemini_for_highlights, refine_highlights, ai_correct_transcript
from src.video_editor import process_and_cut

def _open_file_dialog():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    fpath = filedialog.askopenfilename(
        title="Chọn Video đầu vào",
        filetypes=[("Video Files", "*.mp4 *.mov"), ("All Files", "*.*")]
    )
    root.destroy()
    return fpath

def set_processing(state: bool):
    """Callback flag để khoá màn hình chờ render"""
    st.session_state.is_processing = state

def render_step1_upload():
    st.subheader("Bước 1: Chọn Nguồn Video")
    
    is_locked = st.session_state.get("is_processing", False)
    
    tab1, tab2 = st.tabs(["📁 Tải File Lên (Kéo Thả)", "🔗 Gõ tay Tên Đường Dẫn Local"])
    
    video_input = ""
    uploaded_file = None
    
    with tab1:
        st.info("👉 Gói gọn thao tác! Hãy bấm Browse Files hoặc Bê chuột kéo thả File Video trực tiếp vào ô mờ dưới đây:")
        uploaded_file = st.file_uploader("Hỗ trợ định dạng: MP4, MOV", type=["mp4", "mov"], disabled=is_locked)
        if uploaded_file is not None:
            os.makedirs("input_videos", exist_ok=True)
            video_input = os.path.join("input_videos", uploaded_file.name)
            with open(video_input, "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.success(f"✔️ Đã nạp băng thành công: {uploaded_file.name} (Có thể bấm Xào Nấu)")
            
    with tab2:
        st.info("Nếu file bạn quá nặng và đã nằm sẵn trong thư mục Máy tính, hãy Cấp đường dẫn (Để né lỗi treo RAM do Upload qua Web).")
        col_input, col_btn = st.columns([5, 1])
        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True) 
            if st.button("📂 Chọn File...", use_container_width=True, disabled=is_locked):
                path = _open_file_dialog()
                if path:
                    st.session_state.manual_path_cache = path
        
        with col_input:
            val = st.session_state.get("manual_path_cache", "")
            manual_input = st.text_input("Đường dẫn (Ví dụ: D:/Videos/video_test.mp4)", value=val, disabled=is_locked)
            
        if not uploaded_file and manual_input:
            video_input = manual_input
            
    st.markdown("---")
    enable_ai_correction = st.checkbox("✨ Dùng AI Rà soát & Sửa lỗi chính tả Phụ đề (Chỉ tốn thêm chút thời gian nhưng sạch tuyệt đối)", value=True, disabled=is_locked)
    
    # Callback kích hoạt Cờ
    def trigger_step1():
        st.session_state.is_processing = True

    if st.button("🚀 Bật Máy - Xào nấu bằng sức mạnh AI", type="primary", use_container_width=True, disabled=is_locked, on_click=trigger_step1):
        if not video_input:
            st.warning("⚠️ Khoan đã! Dường như bạn chưa kéo Video vào hoặc chưa gõ tên File?")
            st.session_state.is_processing = False # Reset if failed
        elif not os.path.isfile(video_input):
            st.error("❌ Lỗi: Bạn đang nhập đường dẫn của một THƯ MỤC (Folder). Vui lòng nhập đường dẫn của một FILE VIDEO cụ thể (Ví dụ: input_videos/video_test.mp4)")
            st.session_state.is_processing = False # Reset if failed
        else:
            st.session_state.video_path = video_input
            
    # Phần Backend xử lý khi cờ bật 
    if is_locked and st.session_state.step == 1 and st.session_state.get("video_path", ""):
        with st.spinner("🤖 Màn hình Khoá! Đang bật Whisper nghe đoạn mờ ảo... (Nhặt từ cache dưới 1 giây nếu đã từng chạy)"):
            t_data = get_transcript(st.session_state.video_path)
            
        if enable_ai_correction:
            if t_data.get("is_ai_corrected", False):
                st.toast("Bản chữ này đã sạch lỗi từ trước, App sẽ tự động bỏ qua chặn kiểm định để tiết kiệm cho bạn!", icon="✅")
            else:
                with st.spinner("✨ Màn hình Khoá! Đang thả AI dò tìm lỗi chính tả, phiên âm tiếng lóng trong lời nói..."):
                    t_data = ai_correct_transcript(t_data)
                    save_transcript_cache(st.session_state.video_path, t_data)
        else:
             if t_data.get("is_ai_corrected", False):
                st.toast("Bạn Không bật sửa lỗi, nhưng may quá bản chữ này vốn đã sạch sẵn từ lần chạy năm nảo năm nao!", icon="✅")
                
        st.session_state.transcript_data = t_data
        
        with st.spinner("🧠 Màn hình Khoá! Đang cầu xin Gemini đưa ra kịch bản Highlight..."):
            raw = ask_gemini_for_highlights(
                st.session_state.transcript_data["script"], 
                rejected_clips=[], 
                accepted_clips=[],
                max_clips=st.session_state.max_clips,
                min_clip_len=st.session_state.min_clip_len,
                max_clip_len=st.session_state.max_clip_len
            )
            st.session_state.raw_highlights = raw
            
        st.session_state.is_processing = False
        st.session_state.step = 2
        st.rerun()

def render_step2_review():
    st.subheader("Bước 2: Máy Trạm Duyệt Clip (Interactive Review)")
    
    is_locked = st.session_state.get("is_processing", False)
    
    st.info(f"✔️ Đã chốt duyệt: {len(st.session_state.accepted_clips)} clip. | 🔄 Đang chờ xem xét thêm {len(st.session_state.raw_highlights)} clip MỚI.")
    
    selected_indices = []
    
    for i, clip in enumerate(st.session_state.raw_highlights):
        with st.expander(f"🌟 {clip['title']} ({clip['start']}s -> {clip['end']}s)", expanded=True):
            st.markdown(f"**💡 TIỀM NĂNG:** {clip['reason']}")
            st.markdown(f"**🔥 CÂU HOOK:** {clip['hook_desc']}")
            
            texts = []
            for s in st.session_state.transcript_data["segments"]:
                if float(s["start"]) < float(clip["end"]) and float(s["end"]) > float(clip["start"]):
                    texts.append(s["text"])
            st.text_area("📜 Đoạn hội thoại nguyên văn:", " ".join(texts), height=100, disabled=True, key=f"text_{i}")
            
            if st.checkbox("✅ Tôi duyệt đoạn này!", value=False, key=f"chk_{i}", disabled=is_locked):
                selected_indices.append(i)
                
    st.divider()
    
    col1, col2 = st.columns(2)
    with col1:
        def trigger_step2_ok():
            st.session_state.is_processing = True
            
        if st.button("🟢 [CHỐT HẠ] Băm tất cả đoạn đã Duyệt mang đi Render ngay!", use_container_width=True, disabled=is_locked, on_click=trigger_step2_ok):
            to_accept = [st.session_state.raw_highlights[i] for i in selected_indices]
            st.session_state.accepted_clips.extend(to_accept)
            
            if not st.session_state.accepted_clips:
                st.warning("Bạn chưa duyệt chốt cái nào ở toàn bộ các vòng duyệt cả!")
                st.session_state.is_processing = False
            else:
                st.session_state.is_processing = False
                st.session_state.step = 3
                st.rerun()
                
    with col2:
        def trigger_step2_rethink():
            st.session_state.is_processing = True
            
        if st.button("🔴 [TRASH & RETHINK] Đem các hạng mục không tích vào Sọt rác. Bắt AI tìm thêm!", use_container_width=True, disabled=is_locked, on_click=trigger_step2_rethink):
            to_accept = []
            to_reject = []
            for i, clip in enumerate(st.session_state.raw_highlights):
                if i in selected_indices:
                    to_accept.append(clip)
                else:
                    to_reject.append(clip)
            
            st.session_state.accepted_clips.extend(to_accept)
            st.session_state.rejected_clips.extend(to_reject)
            
    # Xử lý RETHINK Backend
    if is_locked and st.session_state.step == 2:
        with st.spinner("🤖 Màn hình Khóa! Đang gọi AI quét thêm kịch bản mới để bù vào..."):
            new_raw = ask_gemini_for_highlights(
                st.session_state.transcript_data["script"],
                rejected_clips=st.session_state.rejected_clips,
                accepted_clips=st.session_state.accepted_clips,
                max_clips=st.session_state.max_clips,
                min_clip_len=st.session_state.min_clip_len,
                max_clip_len=st.session_state.max_clip_len
            )
            st.session_state.raw_highlights = new_raw
        
        st.session_state.is_processing = False
        st.rerun()

def render_step3_render():
    st.subheader("Bước 3: Xưởng Xuất Film 🎬")
    
    is_locked = st.session_state.get("is_processing", False)
    
    if st.button("🔄 Bắt đầu một tiến trình Video Mới", disabled=is_locked):
        for key in st.session_state.keys():
            del st.session_state[key]
        st.rerun()
        
    st.write(f"Đang chuẩn bị lên mâm Render **{len(st.session_state.accepted_clips)} clip**...")
        
    if not st.session_state.is_rendered:
        try:
            with st.spinner("Máy ép MoviePy đang rọc màn hình... MÀN HÌNH KHÓA: Vui lòng hé qua cửa sổ CMD đen ngòm ở dưới thay vì nhìn bảng này nếu muốn thấy Tool chạy %!"):
                refined = refine_highlights(
                    st.session_state.accepted_clips, 
                    st.session_state.transcript_data,
                    min_clip_len=st.session_state.min_clip_len,
                    max_clip_len=st.session_state.max_clip_len,
                    max_clips=st.session_state.max_clips
                )
                if not refined:
                    st.error("Không tìm được highlight hợp lệ sau khi bóp dãn Timestamp.")
                else:
                    process_and_cut(st.session_state.video_path, refined, st.session_state.transcript_data["segments"])
                    st.session_state.is_rendered = True
                    st.success("🎉 TUYỆT VỜI! ĐÃ XUẤT XƯỞNG THÀNH CÔNG VÀ NẰM CỨNG TRONG OUPUT_SHORTS/ !")
                    st.rerun()
        except Exception as e:
            st.error("Lỗi Render Vỡ màn hình:")
            st.code(traceback.format_exc())
    else:
        st.success("🎉 TẤT CẢ ĐÃ NẰM XONG XUÔI Ở THƯ MỤC `output_shorts/`! HÃY MỞ THƯ MỤC LÊN ĐỂ TẬN HƯỞNG.")
        st.balloons()
