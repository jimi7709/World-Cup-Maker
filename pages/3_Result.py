import streamlit as st
import repo
import db
import utils

st.set_page_config(page_title="게임 결과", page_icon="🏆")

# Get game_id from query params (prioritized for sharing) or session
game_id = st.query_params.get("game_id", None)
if not game_id:
    game_id = st.session_state.get("current_game_id")

if not game_id:
    st.error("게임 ID가 없습니다.")
    if st.button("홈으로 가기"):
        st.switch_page("Home.py")
    st.stop()

with db.get_db() as session:
    game = repo.get_game(session, game_id)
    if not game or game.status != 'FINISHED':
        st.error("게임을 찾을 수 없거나 종료되지 않았습니다.")
        st.stop()

    winner = session.query(repo.Item).get(game.winner_id)
    wc = repo.get_worldcup(session, game.worldcup_id)

    st.balloons()
    st.title(f"🏆 우승: {winner.name}!")
    
    col1, col2 = st.columns([3, 2])
    with col1:
        if winner.image_path:
            st.image(utils.get_image_path(winner.image_path), use_container_width=True)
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
                <span style="font-size: 4rem; font-weight: bold; color: #333;">
                    {winner.name}
                </span>
            </div>
            """, unsafe_allow_html=True)
    with col2:
        st.subheader(winner.name)
        if winner.description:
            st.write(winner.description)
        
        st.divider()
        st.success("당신의 이상형 선택을 축하합니다!")

        st.divider()

        # --- Sharing ---
        # --- Sharing ---
        st.subheader("결과 공유")
        
        # Get IP
        ip_address = utils.get_local_ip()
        base_url = f"http://{ip_address}:8501"
        
        # Use 'Result' instead of 'pages/3_Result.py' to avoid redirect stripping params
        share_url = f"{base_url}/Result?game_id={game_id}"
        st.text_input("공유 URL", value=share_url)

        # Add pure JS copy button
        import streamlit.components.v1 as components
        
        js_code = f"""
        <script>
        function copyToClipboard() {{
            var content = "{share_url}";
            
            // Try modern API first (likely fails on HTTP)
            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(content).then(function() {{
                    alert("주소가 복사되었습니다!");
                }}, function(err) {{
                    fallbackCopy(content);
                }});
            }} else {{
                fallbackCopy(content);
            }}
            
            function fallbackCopy(text) {{
                var textArea = document.createElement("textarea");
                textArea.value = text;
                
                // Avoid scrolling to bottom
                textArea.style.top = "0";
                textArea.style.left = "0";
                textArea.style.position = "fixed";
                
                document.body.appendChild(textArea);
                textArea.focus();
                textArea.select();
                
                try {{
                    var successful = document.execCommand('copy');
                    var msg = successful ? '주소가 복사되었습니다!' : '복사에 실패했습니다. 수동으로 복사해주세요.';
                    alert(msg);
                }} catch (err) {{
                    alert('복사에 실패했습니다. 수동으로 복사해주세요.');
                }}
                
                document.body.removeChild(textArea);
            }}
        }}
        </script>
        <button onclick="copyToClipboard()" style="
            background-color: #f0f2f6; 
            border: 1px solid #ccc; 
            border-radius: 5px; 
            padding: 5px 10px; 
            cursor: pointer;
            font-size: 1rem;
            margin-top: 5px;
        ">
            📋 주소 복사하기
        </button>
        """
        components.html(js_code, height=50)

        if st.button("다시하기"):
            # reset state
            st.query_params.clear()
            if "current_game_id" in st.session_state:
                del st.session_state["current_game_id"]
            st.switch_page("pages/2_Start_Game.py")
            
        st.divider()

        # --- Comments ---
        st.subheader("댓글")
        
        with st.form("comment_form"):
            nick = st.text_input("닉네임", value="익명", max_chars=20)
            content = st.text_input("댓글 내용", max_chars=200)
            submit_comment = st.form_submit_button("댓글 남기기")
            
            if submit_comment:
                if not content.strip():
                    st.error("댓글 내용을 입력해주세요.")
                else:
                    # Basic sanitation handled by Streamlit text input (strips HTML unless markdown allowed, here safe)
                    # Repo handles DB insert
                    repo.add_comment(session, game_id, wc.id, winner.id, nick, content)
                    st.success("댓글이 저장되었습니다!")
                    st.rerun()

        # List Comments
        comments = repo.get_comments(session, wc.id, limit=20)
        for c in comments:
            # Show winner name in comment? Requirement: "nickname / comment"
            # Maybe show who they picked if displaying all comments for worldcup
            w_item = session.query(repo.Item).get(c.winner_id)
            w_name = w_item.name if w_item else "?"
            st.markdown(f"**{c.nickname}** (picked {w_name}): {c.content} <span style='color:grey; font-size:0.8em'>{c.created_at.strftime('%Y-%m-%d %H:%M')}</span>", unsafe_allow_html=True)
