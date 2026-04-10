import streamlit as st
import pandas as pd
import yaml
import threading
import requests
import logging
from docx import Document
import os
import json
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from langchain_community.chat_models import ChatOllama
from langchain_core.messages import HumanMessage

from utils.env_loader import get_env

# -------------------------------
# CONFIG
# -------------------------------
st.set_page_config(page_title="Job Matcher", layout="wide")

logging.basicConfig(
    filename="job_match_logs.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# -------------------------------
# SAFETY CHECK
# -------------------------------
if not os.path.exists("config.yaml"):
    st.error("⚠ Please complete LinkedIn Config first")
    st.stop()

# -------------------------------
# LOAD CONFIG + RESUME
# -------------------------------
def load_config_and_resume():
    with open("config.yaml", "r") as f:
        config = yaml.safe_load(f)

    resume_path = config.get("resume_filename", "")

    if not resume_path or not os.path.exists(resume_path):
        st.error("❌ Resume not found. Upload resume in LinkedIn Config page.")
        st.stop()

    doc = Document(resume_path)
    resume_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])

    return config, resume_text


config, resume_text = load_config_and_resume()

# -------------------------------
# LOAD JOBS
# -------------------------------
@st.cache_data
def load_jobs():
    try:
        df = pd.read_csv("linkedin_jobs.csv")
    except Exception as e:
        st.error(f"❌ Failed to load jobs: {e}")
        st.stop()

    if "Status" not in df.columns:
        df["Status"] = "Not Selected"

    if "About" not in df.columns:
        df["About"] = ""

    return df


df = load_jobs()

# -------------------------------
# MATCH FUNCTION
# -------------------------------
@st.cache_data(ttl=300)
def get_match_percentage(job_description, resume_text):

    prompt = f"""
Compare resume and job description.

Return JSON:
{{ "match_percentage": number, "reason": "short explanation" }}

Job:
{job_description}

Resume:
{resume_text}
"""

    result = {}

    def call_ollama():
        try:
            chat = ChatOllama(model="mistral")
            response = chat.invoke([HumanMessage(content=prompt)])
            result["response"] = response
        except Exception as e:
            result["error"] = str(e)

    thread = threading.Thread(target=call_ollama)
    thread.start()
    thread.join(timeout=60)

    # -------------------------------
    # OLLAMA SUCCESS
    # -------------------------------
    if "response" in result:
        content = result["response"].content.strip()

        try:
            parsed = json.loads(content)
            return parsed.get("match_percentage", 0), parsed.get("reason", "")
        except:
            return 0, content

    # -------------------------------
    # HUGGINGFACE FALLBACK
    # -------------------------------
    try:
        token = get_env("TOKEN", required=True)

        response = requests.post(
            "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.1",
            headers={"Authorization": f"Bearer {token}"},
            json={"inputs": prompt},
            timeout=30
        )

        data = response.json()
        text = data[0]["generated_text"] if isinstance(data, list) else str(data)

        match = re.search(r"([0-9]{1,3})", text)
        score = int(match.group(1)) if match else 0

        return score, text

    except Exception as e:
        logging.error(f"HuggingFace failed: {e}")

    # -------------------------------
    # TF-IDF FALLBACK
    # -------------------------------
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        tfidf = vectorizer.fit_transform([resume_text, job_description])
        similarity = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]

        score = int(similarity * 100)
        return score, "Fallback similarity model used."

    except Exception as e:
        logging.error(f"TF-IDF failed: {e}")
        return 0, "All matching methods failed."

# -------------------------------
# UI
# -------------------------------
st.title("🧠 Smart Job Matcher")
st.info("Matches your resume with available jobs")

applied_indices = []

for idx, row in df.iterrows():

    job_title = row.get("Job Title", "Unknown Role")
    company = row.get("Company", "Unknown Company")
    link = row.get("Apply Link", "#")

    with st.expander(f"{job_title} at {company}"):

        job_desc = row.get("About", "")

        if not job_desc:
            st.warning("No job description available")
            continue

        match_pct, reason = get_match_percentage(job_desc, resume_text)

        st.write(f"**Match Score:** {match_pct}%")
        st.write(reason)
        st.markdown(f"[Apply Here]({link})")

        if match_pct >= 40:
            if st.button("Apply", key=f"apply_{idx}"):
                df.at[idx, "Status"] = "Applied"
                applied_indices.append(idx)
                st.success("Marked as applied")
        else:
            df.at[idx, "Status"] = "Rejected"
            st.warning("Low match score")

# -------------------------------
# SAVE RESULTS
# -------------------------------
if applied_indices:
    df.to_csv("linkedin_jobs_updated.csv", index=False)
    st.success("Results saved successfully")

