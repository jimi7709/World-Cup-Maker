import streamlit as st
import repo
import db
import utils

st.set_page_config(page_title="설정", page_icon="⚙️", layout="wide")

st.title("⚙️ 설정")

# 1. Select Worldcup
with db.get_db() as session:
    worldcups = repo.get_worldcups(session)
    wc_options = {wc.id: wc.title for wc in worldcups}
    
    selected_wc_id = st.selectbox(
        "수정할 월드컵 선택", 
        options=wc_options.keys(), 
        format_func=lambda x: wc_options[x]
    )
    
    if not selected_wc_id:
        st.info("월드컵이 없습니다.")
        st.stop()
        
    # Load items
    items = repo.get_items(session, selected_wc_id)
    
    if not items:
        # st.warning("이 월드컵에 후보가 없습니다.") # Don't stop, allow editing title/thumbnail even if empty
        pass

    # --- 1.1 Edit Worldcup Info (Thumbnail) ---
    st.divider()
    st.subheader("월드컵 정보 수정")
    
    # Get current WC object
    wc = repo.get_worldcup(session, selected_wc_id)
    
    col_thumb_1, col_thumb_2 = st.columns([1, 2])
    
    with col_thumb_1:
        if wc.thumbnail_path:
            st.image(utils.get_resized_image(wc.thumbnail_path, size=(300, 300)), caption="현재 썸네일", width=150)
        else:
            st.info("썸네일 없음")
            
    with col_thumb_2:
        new_thumbnail = st.file_uploader("새 썸네일 업로드", type=["png", "jpg", "jpeg", "gif", "webp"])
        if st.button("썸네일 변경 저장"):
            if new_thumbnail:
                # Save file
                saved_path = utils.save_uploaded_file(new_thumbnail)
                # Update DB
                repo.update_worldcup_thumbnail(session, selected_wc_id, saved_path)
                st.success("썸네일이 변경되었습니다!")
                st.rerun()
            else:
                st.error("이미지를 선택해주세요.")

    st.divider()

    # 2. Controls (Pagination & Save)
    col_ctrl_1, col_ctrl_2 = st.columns([1, 4])
    
    with col_ctrl_1:
        items_per_page = st.selectbox("페이지당 항목 수", [10, 20, 50], index=0)
    
    # Save Button at Top Right context
    with col_ctrl_2:
        # We place Save button here.
        # Logic: We need to capture inputs. 
        # Streamlit forms handle batch submission well.
        pass

    # Pagination Logic
    total_items = len(items)
    total_pages = (total_items - 1) // items_per_page + 1
    
    if "settings_page_num" not in st.session_state:
        st.session_state.settings_page_num = 1
        
    # Reset page if out of bounds (e.g. changed item count or wc)
    if st.session_state.settings_page_num > total_pages:
         st.session_state.settings_page_num = 1

    # Page Navigator
    c_prev, c_page, c_next = st.columns([1, 2, 1])
    with c_prev:
        if st.button("이전") and st.session_state.settings_page_num > 1:
            st.session_state.settings_page_num -= 1
            st.rerun()
    with c_page:
        st.write(f"페이지 {st.session_state.settings_page_num} / {total_pages}")
    with c_next:
        if st.button("다음") and st.session_state.settings_page_num < total_pages:
            st.session_state.settings_page_num += 1
            st.rerun()

    # Slice items
    start_idx = (st.session_state.settings_page_num - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_items = items[start_idx:end_idx]

    # Form
    with st.form("settings_edit_form"):
        col_header_1, col_header_2 = st.columns([1, 3])
        col_header_1.write("**이미지**")
        col_header_2.write("**이름**")
        
        # We need to track changes. Dictionary key = item.id
        edited_names = {}
        
        for item in page_items:
            c1, c2 = st.columns([1, 3])
            with c1:
                st.image(utils.get_image_path(item.image_path), width=100)
            with c2:
                # Key must be unique per item
                new_name = st.text_input("이름", value=item.name, key=f"input_{item.id}", label_visibility="collapsed")
                edited_names[item.id] = new_name
        
        st.divider()
        
        # Save Button (Top right requested, but form submit is usually bottom. 
        # We can put a submit button here which acts as the main save)
        submitted = st.form_submit_button("변경사항 저장", type="primary")
        
        if submitted:
            count = 0
            for iid, name in edited_names.items():
                # We could check if changed, or just update all
                repo.update_item(session, iid, name)
                count += 1
            
            st.success(f"{count}개의 항목이 수정되었습니다!")
            st.rerun()

    st.divider()
    
    # 3. Delete Worldcup Zone
    st.subheader("⚠️ 위험 구역")
    with st.expander("월드컵 삭제하기"):
        st.warning("이 월드컵을 삭제하면 관련된 모든 게임 기록, 댓글, 후보 데이터가 영구적으로 삭제됩니다. 이 작업은 되돌릴 수 없습니다.")
        if st.button("월드컵 삭제", type="primary"): # Using primary (red usually secondary or specific type, but primary is fine, maybe use help)
             repo.delete_worldcup(session, selected_wc_id)
             st.success("월드컵이 삭제되었습니다.")
             st.rerun()
