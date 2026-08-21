import streamlit as st
import ssl
# [보안 우회] 파이썬의 엄격한 SSL 보안 검사를 강제로 우회합니다.
ssl._creat_default_https_context = ssl._create_unverified_context

import pandas as pd
import os
from PIL import Image
# [핵심] 영타 -> 한타 변환 라이브러리 불러오기
from inko import Inko
myInko = Inko()

# --- 📌 모바일 접속 시 블랙 테마(다크 모드) 강제 셋팅 ---
st.set_page_config(page_title="찬미예수 검색", layout="wide", initial_sidebar_state="collapsed")
st.markdown(
    """
    <style>
    /* 전체 배경을 블랙으로 */
    .stApp {
        background-color: #121212;
        color: #e0e0e0;
    }
    /* 검색창 및 셀렉트박스 입력칸 글자색 및 배경 조정 */
    input, select, div[data-baseweb="select"] {
        background-color: #1e1e1e !important;
        color: #FFFFFF !important;
    }
    /* 테이블 스타일 조정 */
    .stDataFrame {
        background-color: #1e1e1e;
    }
    /* 타이틀 및 헤드 색상 강조 */
    h1, h2, h3, label {
        color: #FFFFFF !important;
    }
    /* 안내 메시지 및 팁 카드 스타일 */
    div[data-testid="stNotification"] {
        background-color: #1E1E1E !important;
        border-left: 5px solid #a7c985 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)
st.title("🔍 찬미예수 검색 앱 (Black)")

# --- 1. 데이터 불러오기 ---
@st.cache_data
def load_data():
    file_path = '찬예list.xlsx'
    if not os.path.exists(file_path):
        return None
    try:
        return pd.read_excel(file_path, engine='openpyxl')
    except Exception as e:
        st.error(f"데이터 로드 실패: {e}")
        return None
df = load_data()

if df is None:
    st.error("⚠ 같은 폴더에 '찬예list.xlsx'파일이 없습니다. 엑셀 파일을 준비해 주세요.")
else:
    # --- 2. 검색창 UI ---
    st.markdown("### 🔎 검색어 입력")
    col1, col2, col3 = st.columns(3)

    with col1:
        if '구분' in df.columns:
            categories = ["전체"] + sorted([str(x).strip() for x in df['구분'].dropna().unique() if str(x).strip()])
        else:
            categories = ["전체"]
        selected_category = st.selectbox("구분 선택", categories)

    with col2:
        page_keyword = st.text_input("몇장 검색", "")
    
    with col3:
        title_first_line_keyword = st.text_input("제목_가사 첫줄 검색", "")
    
    # --- 3. 검색 로직 ---
    result_df = df.copy()

    # 드롭다운 필터링
    if selected_category != "전체" and '구분' in result_df.columns:
        result_df = result_df[result_df['구분'].astype(str).str.strip() == selected_category]

    # '장' 입력 필터링 (오류 수정: .str.contains 사용)
    if page_keyword and '장' in result_df.columns: 
        result_df = result_df[result_df['장'].astype(str).str.fullmatch(page_keyword, case=False, na=False)]
        

    # '제목_첫줄' 입력 필터링 (오류 수정: .str.contains 사용)
    if title_first_line_keyword and '제목_가사' in result_df.columns:
        title_first_line_kor = myInko.en2ko(title_first_line_keyword)
        #result_df=[result_df['제목_가사'].astype(str).str.contains(title_first_line_keyword, case=False, na=False, regex=False)]
        cond1 = result_df['제목_가사'].astype(str).str.contains(title_first_line_keyword, case=False, na=False, regex=False)
        cond2 = result_df['제목_가사'].astype(str).str.contains(title_first_line_kor, case=False, na=False, regex=False)
        result_df = result_df[cond1 | cond2]
        
    st.success(f"✅ 총 {len(result_df)}개의 결과를 찾았습니다.")
    st.info("💡 **아래 표에서 원하는 행을 터치(클릭)하시면 연결된 파일/이미지가 바로 열립니다!**")

    # --- 4. 표 출력 ---
    event = st.dataframe(
        result_df,
        use_container_width=True,
        on_select="rerun",   # 터치 시 실시간 화면 갱신
        selection_mode="single-row"  # 한 줄만 선택 가능
    )
    
    # --- 5. 클릭(터치) 시 파일 열어주기 ---
    if event.selection.rows:
        selected_row_index = event.selection.rows[0]
        selected_row_data = result_df.iloc[selected_row_index]

        target_file = None
        for val in selected_row_data.values:
            val_str = str(val).strip()
            if val_str and os.path.isfile(val_str):
                target_file = val_str
                break
                
        if target_file:
            st.markdown("---")
            st.markdown(f"### 🎚 실행된 파일: '{target_file}'")

            file_lower = target_file.lower()

            # BMP 및 이미지 파일 대응
            if file_lower.endswith(('.bmp', '.png', '.jpg', '.jpeg', '.gif')):
                try:
                    image = Image.open(target_file)
                    st.image(image, use_container_width=True)
                except Exception as img_err:
                    st.error(f"이미지를 불러오는 중 오류가 발생했습니다: {img_err}") # 오타 수정
            
            # 원본 다운로드 버튼
            with open(target_file, "rb") as f:
                st.download_button(
                    label="💾 원본 파일 스마트폰에 저장(다운로드)",
                    data=f,
                    file_name=os.path.basename(target_file),
                    use_container_width=True 
                )
        else:
            st.warning("선택하신 목록에는 연결된 실제 파일이 없습니다.")