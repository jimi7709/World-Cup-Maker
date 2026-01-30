import streamlit as st
import repo
import db
from utils import get_image_path, get_resized_image

st.set_page_config(page_title="게임 시작", layout="wide")

# Check for game_id in Query Params (for resuming)
if "game_id" in st.query_params:
    st.session_state["current_game_id"] = st.query_params["game_id"]

# --- State Management ---
if "selected_worldcup_id" not in st.session_state and "current_game_id" not in st.session_state:
    st.warning("홈 페이지에서 월드컵을 선택해주세요.")
    if st.button("홈으로 가기"):
        st.switch_page("Home.py")
    st.stop()

# --- Custom CSS for Styling ---
st.markdown("""
<style>
    /* Increase button size (2x roughly) */
    /* Increase button size (Even larger now) */
    div[data-testid="stButton"] button {
        font-size: 2.0rem !important; /* increased from 1.5rem */
        padding: 1.5rem 3rem !important; /* increased padding */
        height: auto !important;
        min-height: 100px !important; /* Ensure very tall buttons */
        width: 100%;
    }
    
    /* Center VS text vertically */
    .vs-container {
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        margin-top: 50%; /* Approximate centering for square images */
    }
    
    .vs-text {
        font-size: 24rem;
        font-weight: bold;
        color: #FF4B4B; /* Streamlit Red or custom */
        margin: 0;
    }
</style>
""", unsafe_allow_html=True)

with db.get_db() as session:
    # --- PHASE 1: Game Setup (If no game active) ---
    if "current_game_id" not in st.session_state:
        wc_id = st.session_state["selected_worldcup_id"]
        wc = repo.get_worldcup(session, wc_id)
        if not wc:
            st.error("월드컵을 찾을 수 없습니다.")
            st.stop()

        st.title(f"⚽ {wc.title}")
        st.write(wc.description)

        # Get item count to determine available rounds
        items = repo.get_items(session, wc_id)
        count = len(items)
        
        # Calculate possible rounds: 2, 4, 8, 16... <= count
        possible_rounds = []
        r = 2
        while r <= count:
            possible_rounds.append(r)
            r *= 2
        possible_rounds.sort(reverse=True) # 64, 32, ...

        if not possible_rounds:
            st.error("게임에 필요한 후보가 부족합니다 (최소 2명).")
            st.stop()

        selected_round = st.selectbox("진행할 라운드 선택", possible_rounds, format_func=lambda x: "결승" if x==2 else f"{x}강")

        if st.button("게임 시작", type="primary"):
            # Create Game Session
            game_id = repo.start_game(session, wc_id, selected_round)
            st.session_state["current_game_id"] = game_id
            st.query_params["game_id"] = game_id # Persist in URL
            st.rerun()

    # --- PHASE 2: Playing Game ---
    else:
        game_id = st.session_state["current_game_id"]
        game = repo.get_game(session, game_id)
        
        # Safety Check
        if not game:
            st.error("게임 세션을 찾을 수 없습니다.")
            # clear state
            del st.session_state["current_game_id"]
            st.query_params.clear()
            st.button("돌아가기", on_click=lambda: st.switch_page("Home.py"))
            st.stop()

        if game.status == 'FINISHED':
            # Redirect to result
            st.query_params["game_id"] = game_id # Ensure param exists for result page
            st.switch_page("pages/3_Result.py")
        
        # Get Current Match
        match = repo.get_current_match(session, game_id)
        if not match:
            # Should not happen in PLAYING status unless DB is inconsistent or just finished
            # Double check status or refresh
            st.rerun()

        # Display Match
        wc = repo.get_worldcup(session, game.worldcup_id)
        
        # Calculate progress
        # Match No / Total Matches in Round ?? 
        # Actually standard display: "Round of 16 - 1/8"
        total_matches_in_round = game.current_round_users // 2
        current_match_num = match.match_seq
        
        round_name = f"{game.current_round_users}강" if game.current_round_users > 2 else "결승"
        
        st.title(f"{wc.title} - {round_name} ({current_match_num}/{total_matches_in_round})")
        
        # Layout: Left vs Right
        # Adjusted columns for better centering
        col1, col2, col3 = st.columns([1, 0.3, 1])
        
        items_map = {match.left_item_id: None, match.right_item_id: None}
        # Fetch item details (could improve repo to join, but simple query is fine)
        for iid in items_map.keys():
            items_map[iid] = session.query(repo.Item).get(iid)
        
        left = items_map[match.left_item_id]
        right = items_map[match.right_item_id]

        with col1:
            if left.image_path:
                st.image(get_resized_image(left.image_path), use_container_width=True)
            else:
                st.markdown(f"""
                <div style="
                    height: 500px; /* Approximate square size */
                    display: flex; 
                    align-items: center; 
                    justify-content: center; 
                    background-color: #f0f2f6; 
                    border-radius: 10px;
                    padding: 20px;
                    text-align: center;
                ">
                    <span style="font-size: 3rem; font-weight: bold; color: #333;">
                        {left.name}
                    </span>
                </div>
                """, unsafe_allow_html=True)

            if left.image_path:
                st.subheader(left.name)
            
            if left.description: st.write(left.description)
            if st.button("선택", key="btn_left", use_container_width=True):
                repo.process_match_result(session, game_id, match.id, left.id)
                st.rerun()

        with col2:
            st.markdown('<div class="vs-container"><p class="vs-text">VS</p></div>', unsafe_allow_html=True)

        with col3:
            if right.image_path:
                st.image(get_resized_image(right.image_path), use_container_width=True)
            else:
                st.markdown(f"""
                <div style="
                    height: 500px; 
                    display: flex; 
                    align-items: center; 
                    justify-content: center; 
                    background-color: #f0f2f6; 
                    border-radius: 10px;
                    padding: 20px;
                    text-align: center;
                ">
                    <span style="font-size: 3rem; font-weight: bold; color: #333;">
                        {right.name}
                    </span>
                </div>
                """, unsafe_allow_html=True)
                
            if right.image_path:
                st.subheader(right.name)

            if right.description: st.write(right.description)
            if st.button("선택", key="btn_right", use_container_width=True):
                repo.process_match_result(session, game_id, match.id, right.id)
                st.rerun()
