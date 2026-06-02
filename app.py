import streamlit as st
import requests
import json
import pandas as pd
from pypdf import PdfReader
import io

# 1. 화면 기본 설정 및 레이아웃
st.set_page_config(page_title="실험실 AI 어시스턴트", layout="centered")
st.title("🧪 우리 실험실 전용 AI 챗봇")

# 2. 교수님의 진짜 API Key 입력
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

# 3. 왼쪽 사이드바 (다양한 포맷의 파일 업로드 및 텍스트 추출)
file_context = "" 

with st.sidebar:
    st.header("📂 실험실 파일 보관소")
    st.write("PDF 논문, Excel 데이터, TXT 파일을 올려주세요.")
    
    uploaded_files = st.file_uploader(
        "파일을 선택하거나 드래그하세요", 
        accept_multiple_files=True,
        type=['txt', 'pdf', 'xlsx', 'xls']
    )
    
    if uploaded_files:
        st.success(f"총 {len(uploaded_files)}개의 파일 업로드 완료")
        for file in uploaded_files:
            st.info(f"📄 {file.name}")
            
            try:
                # [CASE 1] 텍스트 파일 처리
                if file.name.endswith('.txt'):
                    bytes_data = file.read()
                    file_context += f"\n\n[TXT 파일명: {file.name}]\n" + bytes_data.decode("utf-8", errors="ignore")
                
                # [CASE 2] PDF 파일 처리 (논문 등)
                elif file.name.endswith('.pdf'):
                    pdf_reader = PdfReader(io.BytesIO(file.read()))
                    pdf_text = ""
                    for page in pdf_reader.pages:
                        pdf_text += page.extract_text() + "\n"
                    file_context += f"\n\n[PDF 논문 파일명: {file.name}]\n" + pdf_text
                
                # [CASE 3] Excel 파일 처리 (실험 데이터 등)
                elif file.name.endswith(('.xlsx', '.xls')):
                    # 엑셀의 모든 시트를 텍스트 형태로 변환하여 AI에게 전달
                    excel_file = pd.ExcelFile(io.BytesIO(file.read()))
                    excel_text = f"\n\n[Excel 데이터 파일명: {file.name}]\n"
                    for sheet_name in excel_file.sheet_names:
                        df = excel_file.parse(sheet_name)
                        excel_text += f"■ 시트명: {sheet_name}\n" + df.to_string() + "\n"
                    file_context += excel_text
                    
            except Exception as file_error:
                st.error(f"{file.name} 파일을 읽는 중 오류가 발생했습니다: {file_error}")

# 4. 대화 기록 보관소 세팅
if "messages" not in st.session_state:
    st.session_state.messages = []

# 5. 기존 대화 기록을 화면에 표시
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 6. 사용자 입력창 및 Gemini API 연동 처리
if prompt := st.chat_input("AI에게 파일 내용이나 질문을 던져보세요..."):
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        with st.spinner("Gemini AI가 파일 및 데이터를 분석 중..."):
            
            full_prompt = prompt
            if file_context:
                full_prompt = f"아래 제공된 실험실 파일 및 데이터를 바탕으로 질문에 정확하게 답해줘.\n\n[제공된 파일 내용]{file_context}\n\n[사용자 질문]: {prompt}"
            
            url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
            headers = {'Content-Type': 'application/json'}
            data = {
                "contents": [{
                    "parts": [{"text": str(full_prompt)}]
                }]
            }
            
            try:
                response = requests.post(url, headers=headers, data=json.dumps(data))
                response_json = response.json()
                
                answer = response_json['candidates'][0]['content']['parts'][0]['text']
                response_placeholder.markdown(answer)
                st.session_state.messages.append({"role": "assistant", "content": answer})
                
            except Exception as e:
                st.error(f"구글 서버 에러 상세 내용: {response.text}")