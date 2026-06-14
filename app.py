import streamlit as st
from PyPDF2 import PdfReader
import re
import matplotlib.pyplot as plt

try:
    import google.generativeai as genai
except Exception:
    genai = None

st.set_page_config(page_title="AI Resume Analyzer", page_icon="📄", layout="wide")

st.sidebar.title("About")
st.sidebar.info("AI Resume Analyzer with ATS score, keyword matching, charts, and Gemini feedback.")

st.title("📄 AI Resume Analyzer")

api_key = st.sidebar.text_input("Gemini API Key", type="password")

uploaded_file = st.file_uploader("Upload your resume (PDF)", type=["pdf"])
job_description = st.text_area("📌 Paste Job Description Here")

skills_list = [
    "python", "java", "c++", "machine learning", "deep learning",
    "data analysis", "sql", "html", "css", "javascript",
    "react", "nodejs", "mongodb", "excel", "power bi"
]

def extract_text(file):
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        t = page.extract_text()
        if t:
            text += t + "\n"
    return text

def extract_contact_info(text):
    email = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    phone = re.search(r'\b\d{10}\b', text)

    lines = [l.strip() for l in text.splitlines() if l.strip()]
    name = lines[0] if lines else "Not Found"

    return {
        "name": name,
        "email": email.group() if email else "Not Found",
        "phone": phone.group() if phone else "Not Found"
    }

def extract_skills(text):
    text = text.lower()
    return [s for s in skills_list if re.search(r'\b' + re.escape(s) + r'\b', text)]

def extract_keywords_from_jd(jd):
    words = re.findall(r"[a-zA-Z\+\#]{3,}", jd.lower())
    stop = {"the","and","for","with","you","your","are","from","this","that","have","will","our","job"}
    return list(set([w for w in words if w not in stop]))

if uploaded_file:
    raw_text = extract_text(uploaded_file)
    clean_text = re.sub(r"\s+", " ", raw_text.lower())

    contact = extract_contact_info(raw_text)
    found_skills = extract_skills(raw_text)
    missing_skills = [s for s in skills_list if s not in found_skills]

    resume_score = (len(found_skills) / len(skills_list)) * 100

    ats_score = 0
    matched_keywords = []

    if job_description:
        jd_keywords = extract_keywords_from_jd(job_description)
        matched_keywords = [k for k in jd_keywords if k in clean_text]

        if len(jd_keywords) > 0:
            ats_score = (len(matched_keywords) / len(jd_keywords)) * 100

    st.subheader("👤 Contact Information")
    c1, c2, c3 = st.columns(3)
    c1.info(f"Name: {contact['name']}")
    c2.info(f"Email: {contact['email']}")
    c3.info(f"Phone: {contact['phone']}")

    st.divider()

    st.subheader("📄 Extracted Text")
    st.text_area("", raw_text, height=250)

    st.divider()

    c1, c2 = st.columns(2)
    c1.metric("📊 Resume Score", f"{resume_score:.1f}%")
    c2.metric("🎯 ATS Score", f"{ats_score:.1f}%")

    st.divider()

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("🛠 Skills Found")
        for s in found_skills:
            st.success(s)

    with c2:
        st.subheader("❗ Missing Skills")
        for s in missing_skills:
            st.error(s)

    st.divider()

    st.subheader("📈 Skills Analysis")

    fig, ax = plt.subplots()
    ax.pie(
        [len(found_skills), len(missing_skills)],
        labels=["Found", "Missing"],
        autopct="%1.1f%%"
    )
    st.pyplot(fig)

    if job_description:
        st.divider()
        st.subheader("🔑 Matching JD Keywords")

        if matched_keywords:
            for k in matched_keywords[:20]:
                st.success(k)
        else:
            st.warning("No matching keywords found.")

    if api_key and job_description and genai is not None:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.5-flash")

            prompt = f"""
            Analyze this resume and compare it with the job description.

            Resume:
            {raw_text[:6000]}

            Job Description:
            {job_description[:3000]}

            Give:
            1. Strengths
            2. Weaknesses
            3. Missing skills
            4. Improvement suggestions
            """

            response = model.generate_content(prompt)

            st.divider()
            st.subheader("🤖 Gemini AI Feedback")
            st.write(response.text)

        except Exception as e:
            st.error(f"Gemini Error: {e}")
