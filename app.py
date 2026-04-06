import streamlit as st

# Import từ thư mục cấu trúc (Clean Code)
from src.ui.state import init_session_state
from src.ui.components import render_sidebar
from src.ui.views import render_step1_upload, render_step2_review, render_step3_render

def main():
    # 1. Cấu hình Mặc định (Page Config)
    st.set_page_config(page_title="CLP.AI Studio", page_icon="🎬", layout="wide")
    
    st.markdown("""
    <style>
    div.stButton > button:first-child {
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)

    # 2. Cấp phát Vùng Nhớ (Session State)
    init_session_state()

    # 3. Màn Hình Tiêu Đề
    st.title("🎬 CLP.AI - Auto Video Short Editor")
    st.caption("A cinematic AI editor dashboard powered by Python. (Refactored & Clean Code)")
    
    # 4. Gắn Thanh Trượt Bên (Sidebar)
    render_sidebar()
    
    # 5. Bộ Định Tuyến Bậc Thang (Router Logic)
    if st.session_state.step == 1:
        render_step1_upload()
    elif st.session_state.step == 2:
        render_step2_review()
    elif st.session_state.step == 3:
        render_step3_render()

# Khởi chạy Ứng dụng
if __name__ == "__main__":
    main()
