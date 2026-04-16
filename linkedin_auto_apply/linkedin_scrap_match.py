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
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage

# -----------------------------------
# Logging setup
logging.basicConfig(
    filename="job_match_logs.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# -----------------------------------
st.set_page_config("Job Match Assistant", layout="wide")

# --- Load config and resume ---
def load_config_and_resume():
    with open("config.yaml", "r") as f:
        config = yaml.safe_load(f)
    resume_path = config["resume_filename"].replace("\\", "/")

    if not os.path.exists(resume_path):
        logging.error(f"Resume file not found: {resume_path}")
        st.error(f"❌ Resume file not found: {resume_path}")
        st.stop()

    doc = Document(resume_path)
    resume_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    logging.info("Loaded config and resume successfully.")
    return config, resume_text

config, resume_text = load_config_and_resume()

# --- Load job data ---
@st.cache_data
def load_jobs():
    file_path = "linkedin_jobs.csv" if os.path.exists("linkedin_jobs.csv") else "linkedin_scrapejobs.csv"
    try:
        df = pd.read_csv(file_path)
        logging.info(f"✅ Job data loaded from '{file_path}'.")
    except Exception as e:
        logging.error(f"❌ Failed to load job CSV: {e}")
        st.error(f"❌ Failed to load job CSV: {e}")
        st.stop()

    if 'Status' not in df.columns:
        df['Status'] = 'Not Selected'
    
    # Standardize columns internally if they exist
    if 'Description' in df.columns and 'About' not in df.columns:
        df['About'] = df['Description']
    
    if 'Company' in df.columns and 'Location' in df.columns and 'Company and Location' not in df.columns:
        df['Company and Location'] = df['Company'] + " (" + df['Location'] + ")"
        
    return df

df = load_jobs()

# --- Build job description for AI ---
def build_job_description(row):
    # Fallback to 'Description' if 'About' is missing
    desc = row.get("About", row.get("Description", ""))
    return str(desc).strip()

# --- LangChain + Ollama match scoring ---
def get_match_percentage(job_description, resume_text):
    prompt = f"""
You are an AI assistant that evaluates how well a resume matches a job description.
Only compare the job description and resume.

Give a match percentage (0-100), explain reasoning, list strengths and weaknesses.

Job Description:
{job_description}

Resume:
{resume_text}

Respond in JSON format like:
{{ "match_percentage": 80, "reason": "Your resume matches well because..." }}
"""
    result = {}
    model_name = os.getenv("ollama_model", "mistral")
    logging.info(f"🔍 Calling local Ollama ({model_name}) for match scoring...")

    def call_ollama():
        try:
            chat = ChatOllama(model=model_name)
            messages = [HumanMessage(content=prompt)]
            response = chat.invoke(messages)
            result["response"] = response
            logging.info("✅ Ollama response received.")
        except Exception as e:
            result["error"] = str(e)
            logging.error(f"❌ Ollama failed: {e}")

    thread = threading.Thread(target=call_ollama)
    thread.start()
    thread.join(timeout=300)  

    if "response" in result:
        try:
            reply_content = result["response"].content.strip()
            parsed = json.loads(reply_content)
            return parsed.get("match_percentage", 0), parsed.get("reason", "No reason provided.")
        except Exception as e:
            logging.warning(f"⚠️ Ollama response parsing failed: {e}")
            return 0, result["response"].content.strip()

    error_msg = result.get("error", "Timeout/Unknown failure")
    logging.error(f"❌ Ollama matching failed: {error_msg}")
    return 0, f"Error: {error_msg}. Please ensure Ollama is running."

# --- Streamlit UI ---
st.title("🧠 Smart LLM-Powered Job Matcher")

applied_indices = []

for idx, row in df.iterrows():
    # Make column access robust
    job_title = row.get('Job Title', 'Unknown Title')
    comp_loc = row.get('Company and Location', row.get('Company', 'Unknown Company'))
    
    with st.expander(f"📄 {job_title} at {comp_loc}"):
        job_desc = build_job_description(row)
        match_pct, reason = get_match_percentage(job_desc, resume_text)

        st.markdown(f"**🔢 Match Score:** `{match_pct}%`")
        st.markdown(f"**📝 Reason:** _{reason}_")
        
        apply_link = row.get('Apply Link', '#')
        st.markdown(f"**🔗 Job Link:** [Open Posting]({apply_link})")

        if match_pct >= 40:
            if st.button(f"✅ Apply Now", key=f"apply_{idx}"):
                df.at[idx, "Status"] = "Applied"
                applied_indices.append(idx)
                logging.info(f"📌 Marked as Applied: {row['Job Title']} at {row['Company and Location']}")
                st.success("✅ Marked as Applied")
        else:
            df.at[idx, "Status"] = "Rejected"
            logging.info(f"🚫 Rejected job due to low score: {row['Job Title']} at {row['Company and Location']}")
            st.warning("❌ Job Rejected due to low match score.")

# --- Save Updates ---
if applied_indices:
    df.to_csv("linkedin_scrapejobs_updated.csv", index=False)
    st.success("📁 Job statuses saved to 'linkedin_scrapejobs_updated.csv'")
    logging.info("📁 Job statuses updated and saved to CSV.")
