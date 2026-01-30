import streamlit as st
import repo
import db
import utils
import os

st.set_page_config(page_title="월드컵 만들기", page_icon="➕")

st.title("➕ 새 월드컵 만들기")

if "items_buffer" not in st.session_state:
    st.session_state.items_buffer = []

st.subheader("1. 월드컵 정보")
title = st.text_input("제목 (필수)")
desc = st.text_area("설명")
thumbnail = st.file_uploader("썸네일 (선택)", type=["png", "jpg", "jpeg", "gif", "webp"])

st.divider()

st.subheader("2. 후보 추가")
st.info("최소 2명의 후보를 등록해야 합니다.")

# Input Method Tabs
tab1, tab2 = st.tabs(["🖼️ 이미지 업로드", "📝 텍스트 입력"])

with tab1:
    st.info("여러 이미지를 한 번에 업로드하여 빠르게 등록하세요.")
    c_imgs = st.file_uploader("후보 이미지들", type=["png", "jpg", "jpeg", "gif", "webp"], key="c_imgs", accept_multiple_files=True)
    
    if st.button("이미지 후보 추가", key="add_imgs"):
        if not c_imgs:
            st.error("이미지를 최소 하나 이상 선택하세요.")
        else:
            count = 0
            for img in c_imgs:
                # Clean filename for default name
                default_name = os.path.splitext(img.name)[0]
                
                st.session_state.items_buffer.append({
                    "name": default_name,
                    "desc": "", 
                    "img": img # File object
                })
                count += 1
            st.success(f"{count}명의 이미지 후보가 추가되었습니다!")

with tab2:
    st.info("이미지 없이 단어, 문장 등을 후보로 등록합니다. (한 줄에 하나씩 입력)")
    text_input = st.text_area("후보 목록 입력", height=200, placeholder="예시:\n짜장면\n짬뽕\n탕수육")
    
    if st.button("텍스트 후보 추가", key="add_text"):
        lines = [line.strip() for line in text_input.split('\n') if line.strip()]
        if not lines:
            st.error("입력된 내용이 없습니다.")
        else:
            count = 0
            for line in lines:
                st.session_state.items_buffer.append({
                    "name": line,
                    "desc": "",
                    "img": None # Explicitly None for text-only
                })
                count += 1
            st.success(f"{count}명의 텍스트 후보가 추가되었습니다!")

    st.divider()
    
# Show buffered items (Global)
if st.session_state.items_buffer:
    st.write(f"**현재 등록된 후보 ({len(st.session_state.items_buffer)}명)**")
    # Display as a small grid or list
    cols = st.columns(5)
    for i, item in enumerate(st.session_state.items_buffer):
        with cols[i % 5]:
            if item["img"]:
                st.image(item["img"], caption=item["name"], width=100)
            else:
                # Text only preview
                st.markdown(f"""
                <div style="
                    width:100px; height:100px; 
                    border:1px solid #ccc; 
                    display:flex; align-items:center; justify-content:center;
                    font-size:0.8em; overflow:hidden; text-align:center;
                    background-color:#f9f9f9; padding:5px;
                ">
                    {item['name']}
                </div>
                """, unsafe_allow_html=True)

st.divider()

submit_worldcup = st.button("월드컵 생성하기", type="primary")

if submit_worldcup:
    # Prepare valid list of candidates (Buffer + Current Uploads not in buffer)
    final_items = list(st.session_state.items_buffer)
    
    # Check current c_imgs (Only if they are accessible aka defined in global scope or tab1 ran? 
    # Streamlit scripts re-run. If we are in Tab 2, c_imgs from Tab 1 might be None or empty depending on logic.
    # We should rely BUFFER for separate tabs.
    # But wait, original code merged `c_imgs` on submit.
    # Does `c_imgs` persist if I am in Tab 2?
    # `st.file_uploader` with key="c_imgs" persists in session_state? Yes.
    # But `c_imgs` variable assignment happens inside `with tab1:`.
    # If I am in Tab 2, does `with tab1:` execute?
    # In Streamlit, yes, usually layout containers run.
    # Let's assume yes. Or retrieve from st.session_state.c_imgs.
    
    # Actually, to be safe and support "Independent" creation, we should explicitly check items_buffer.
    # If the user added images via "Add to List" button, they are in buffer.
    # If users just uploaded but didn't click "Add", should we auto-add?
    # Previous logic did. But now with Tabs, it's cleaner to force "Add".
    # But I will keep the original "Check c_imgs" logic if possible, BUT using session_state key or just relying on buffer is safer.
    # Given the user wants "Independent creation", relying on Buffer is best.
    # If I typed text, I added to buffer. If I uploaded images, I added to buffer.
    # If I just selected files and hit Create... the `c_imgs` variable is local to Tab 1 if Python scoping rules apply strictly inside `with`? No, python `with` does not create scope.
    # So `c_imgs` exists.
    pass
    
    if c_imgs:
        # Get existing filenames in buffer to avoid duplicates
        existing_names = {item['img'].name for item in final_items if item['img']}
        
        for img in c_imgs:
            if img.name not in existing_names:
                default_name = os.path.splitext(img.name)[0]
                final_items.append({
                    "name": default_name,
                    "desc": "",
                    "img": img
                })

    if not title:
        st.error("제목을 입력해주세요.")
    elif len(final_items) < 2:
        st.error(f"최소 2명의 후보가 필요합니다. 현재 {len(final_items)}명입니다.")
    else:
        with db.get_db() as session:
            # 1. Save Thumbnail
            thumb_path = None
            if thumbnail:
                thumb_path = utils.save_uploaded_file(thumbnail)
            
            # 2. Create Worldcup
            wc = repo.create_worldcup(session, title, desc, thumb_path)
            
            # 3. Create Items
            for item in final_items:
                img_path = None
                if item["img"]:
                    img_path = utils.save_uploaded_file(item["img"])
                
                repo.add_item(session, wc.id, item["name"], item["desc"], img_path)
            
        st.success("월드컵이 성공적으로 생성되었습니다!")
        st.session_state.items_buffer = [] # Clear buffer
        st.switch_page("Home.py")
