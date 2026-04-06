import streamlit as st

def render_sidebar():
    """Vẽ Sidebar hiển thị Bảng điều khiển, Tool setting và Nút Reset"""
    with st.sidebar:
        st.subheader("🎛️ Bảng Điều Khiển")
        
        st.markdown("---")
        if st.button("🚨 HỦY / BẮT ĐẦU DỰ ÁN MỚI", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
            
        st.markdown("---")
        st.subheader("⚙️ Cấu hình Nội Dung (AI & MoviePy)")
        
        is_locked = st.session_state.get("is_processing", False)
        
        st.session_state.max_clips = st.slider(
            "Số lượng Clip tối đa sinh ra", 
            min_value=1, max_value=20, 
            value=st.session_state.get("max_clips", 5),
            disabled=is_locked
        )
        
        col1, col2 = st.columns(2)
        with col1:
            st.session_state.min_clip_len = st.number_input(
                "Độ dài MIN (s)", 
                min_value=5, max_value=60, 
                value=st.session_state.get("min_clip_len", 15),
                disabled=is_locked
            )
        with col2:
            st.session_state.max_clip_len = st.number_input(
                "Độ dài MAX (s)", 
                min_value=15, max_value=120, 
                value=st.session_state.get("max_clip_len", 60),
                disabled=is_locked
            )
            
        # Ràng buộc Logic trượt
        if st.session_state.min_clip_len >= st.session_state.max_clip_len:
            st.warning("⚠️ Min không được lớn hơn Max!")
        
        st.markdown("---")
        st.markdown("💡 **Tip ngắt khẩn cấp:**")
        st.info("Khi AI hoặc MoviePy đang chạy (Khóa màn hình), việc bấm nút Hủy có thể bị kẹt chờ. Để rút điện ngay tức thời, hãy bấm nút **[Stop]** màu đỏ ở góc trên cùng bên phải trình duyệt!")
