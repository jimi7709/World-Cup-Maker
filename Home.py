import streamlit as st
import repo
import db
from utils import get_image_path, get_resized_image

st.set_page_config(page_title="이상형 월드컵", layout="wide")

st.title("🏆 이상형 월드컵")

# --- Introduction ---
st.markdown("""
*이상형 월드컵*에 오신 것을 환영합니다! 
나만의 토너먼트를 만들거나 기존 월드컵을 즐겨보세요.
""")

def truncate_text(text, max_length):
    if not text:
        return ""
    if len(text) > max_length:
        return text[:max_length] + "..."
    return text

# --- Worldcup List ---
st.subheader("진행 중인 월드컵")

with db.get_db() as session:
    worldcups = repo.get_worldcups(session)
    
    if not worldcups:
        st.info("생성된 월드컵이 없습니다. 사이드바에서 새로 만들어보세요!")
    else:
        # Display as grid
        cols = st.columns(3)
        for idx, wc in enumerate(worldcups):
            with cols[idx % 3]:
                # Card-like container
                with st.container(border=True):
                    # Use resize for uniform thumbnails
                    img = get_resized_image(wc.thumbnail_path, size=(300, 300))
                    st.image(img, use_container_width=True)
                    
                    # Truncate Title and Description
                    display_title = truncate_text(wc.title, 15)
                    st.markdown(f"**{display_title}**")
                    
                    if wc.description:
                        display_desc = truncate_text(wc.description, 40)
                        st.caption(display_desc)
                    else:
                        st.caption("\n\n") # spacer
                    
                    # Get item count
                    items = repo.get_items(session, wc.id)
                    st.caption(f"후보: {len(items)}명")
                    
                    if st.button("시작하기", key=f"play_{wc.id}"):
                        st.session_state["selected_worldcup_id"] = wc.id
                        
                        # FORCE RESET GAME STATE
                        # This fixes the issue where old game state persisted
                        if "current_game_id" in st.session_state:
                            del st.session_state["current_game_id"]
                        st.query_params.clear()
                        
                        st.switch_page("pages/2_Start_Game.py")
                    
                    if st.button("랭킹 보기", key=f"rank_{wc.id}"):
                        st.session_state["selected_worldcup_id"] = wc.id
                        st.switch_page("pages/4_Ranking.py")

# Sidebar Info
st.sidebar.title("소개")
st.sidebar.info("메뉴를 사용하여 새로운 월드컵을 만들거나 랭킹을 확인하세요.")
