import streamlit as st
import repo
import db
import utils

st.set_page_config(page_title="랭킹", page_icon="📊", layout="wide")

wc_id = st.session_state.get("selected_worldcup_id")
if not wc_id:
    # Try to find from first available or ask user to select from Home
    st.warning("홈 페이지에서 월드컵을 선택해주세요.")
    if st.button("홈으로 가기"):
        st.switch_page("Home.py")
    st.stop()

with db.get_db() as session:
    wc = repo.get_worldcup(session, wc_id)
    if not wc:
        st.error("Worldcup not found.")
        st.stop()
        
    st.title(f"📊 랭킹: {wc.title}")
    
    # Get Ranking Data
    ranking_data, total_games = repo.get_ranking(session, wc_id)
    
    st.metric("총 플레이 횟수 (완료됨)", total_games)
    
    if not ranking_data:
        st.info("아직 플레이 기록이 없습니다.")
    else:
        # Display as table
        
        # Helper for progress bar
        def get_bar_html(percentage, color="#FF4B4B"):
            return f"""
            <div style="
                background-color: #f0f0f0;
                border-radius: 5px;
                width: 100%;
                height: 10px;
                margin-top: 5px;
            ">
                <div style="
                    background-color: {color};
                    width: {percentage}%;
                    height: 100%;
                    border-radius: 5px;
                "></div>
            </div>
            """

        # Header
        h1, h2, h3, h4, h5 = st.columns([1, 1, 3, 2, 2])
        h1.write("**순위**")
        h2.write("**이미지**")
        h3.write("**이름**")
        h4.write("**우승 비율** (우승/전체게임)")
        h5.write("**승률** (승리/대결)")
        
        st.divider()
        
        for idx, row in enumerate(ranking_data):
            c1, c2, c3, c4, c5 = st.columns([1, 1, 3, 2, 2])
            
            c1.markdown(f"### {idx+1}")
            with c2:
                st.image(utils.get_image_path(row['image_path']), width=80)
            c3.markdown(f"**{row['name']}**")
            
            # Win Ratio: This item won final / Total Games
            # Color: Orange (#FFA500)
            with c4:
                st.write(f"{row['win_ratio']:.1f}% ({row['win_count']}/{total_games})")
                st.markdown(get_bar_html(row['win_ratio'], "#FFA500"), unsafe_allow_html=True)
            
            # Win Rate: This item won match / Total Matches involving this item
            # Color: Green (#00CC66)
            with c5:
                st.write(f"{row['win_rate']:.1f}% ({row['victory_count']}/{row['match_count']})")
                st.markdown(get_bar_html(row['win_rate'], "#00CC66"), unsafe_allow_html=True)
            
            st.divider()
