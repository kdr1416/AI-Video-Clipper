import streamlit as st

def init_session_state():
    """Khởi tạo tất cả các biến Global State cần thiết cho AI Pipeline"""
    if "step" not in st.session_state:
        st.session_state.step = 1
    if "video_path" not in st.session_state:
        st.session_state.video_path = ""
    if "transcript_data" not in st.session_state:
        st.session_state.transcript_data = None
    if "raw_highlights" not in st.session_state:
        st.session_state.raw_highlights = []
    if "accepted_clips" not in st.session_state:
        st.session_state.accepted_clips = []
    if "rejected_clips" not in st.session_state:
        st.session_state.rejected_clips = []
    if "is_rendered" not in st.session_state:
        st.session_state.is_rendered = False
        
    # --- Biến trạng thái chạy nền ---
    if "is_processing" not in st.session_state:
        st.session_state.is_processing = False
        
    # --- Biến Cấu hình tuỳ chỉnh Clip ---
    if "max_clips" not in st.session_state:
        st.session_state.max_clips = 5
    if "min_clip_len" not in st.session_state:
        st.session_state.min_clip_len = 15
    if "max_clip_len" not in st.session_state:
        st.session_state.max_clip_len = 60
