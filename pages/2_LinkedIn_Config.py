
import streamlit as st
import yaml
from datetime import datetime
from pathlib import Path
import logging
import os
import subprocess
import threading

# -------------------------------
# CONFIG
# -------------------------------
st.set_page_config(page_title="LinkedIn Config", layout="wide")

# Logging
logging.basicConfig(
    filename="linkedin_input.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Directory for resumes
RESUME_DIR = Path("data/resumes")
RESUME_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_YAML = "config.yaml"

# -------------------------------
# UI
# -------------------------------
st.title("🔗 LinkedIn Auto Apply - Configuration")
st.write("Fill in your details to configure job matching")

logging.info("User opened LinkedIn config page")

# -------------------------------
# INPUTS
# -------------------------------
st.header("1. LinkedIn Credentials")
email = st.text_input("Email")
password = st.text_input("Password", type="password")

st.header("2. Job Preferences")
job_type = st.selectbox("Job Type", ["Remote", "On-site", "Hybrid"])
years_of_exp = st.number_input("Years of Experience", 0, 50)
positions = st.text_area("Preferred Positions (comma-separated)")
locations = st.text_area("Preferred Locations (comma-separated)")

st.header("3. Company Preferences")
high_priority_companies = st.text_area("High Priority Companies")
low_priority_companies = st.text_area("Blacklisted Companies")

st.header("4. Languages")
languages_input = st.text_area("Languages (e.g. English:Fluent, Tamil:Native)")

st.header("5. Interests")
interests = st.text_area("Areas of Interest")

st.header("6. Notice Period")
notice_period = st.text_input("Notice Period")

st.header("7. Salary Range")
salary_range = st.text_input("Expected Salary Range")

st.header("8. Additional Info")
gender = st.selectbox("Gender", ["Prefer not to say", "Male", "Female", "Other"])
disability = st.text_input("Disability")
ethnicity = st.text_input("Ethnicity")
authorization = st.text_input("Legal Authorization")

# -------------------------------
# RESUME UPLOAD
# -------------------------------
st.header("📄 Upload Resume")
resume_file = st.file_uploader("Upload Resume (.docx)", type=["docx"])

resume_path = None

if resume_file:
    if not email.strip():
        st.error("Enter email before uploading resume")
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_email = email.replace("@", "_").replace(".", "_")

        filename = f"{safe_email}_{timestamp}.docx"
        resume_path = RESUME_DIR / filename

        with open(resume_path, "wb") as f:
            f.write(resume_file.read())

        st.success(f"Resume saved: {filename}")
        logging.info(f"Resume saved: {resume_path}")

# -------------------------------
# SAVE CONFIG
# -------------------------------
if st.button("Save Configuration"):

    if not email.strip() or not password.strip():
        st.error("Email and password are required")
        st.stop()

    user_data = {
        "linkedin": {
            "email": email.strip(),
            "password": password.strip()
        },
        "job_preferences": {
            "job_type": job_type,
            "years_of_experience": years_of_exp,
            "positions": [p.strip() for p in positions.split(",") if p.strip()],
            "locations": [l.strip() for l in locations.split(",") if l.strip()]
        },
        "priority_companies": {
            "high": [c.strip() for c in high_priority_companies.split(",") if c.strip()],
            "low": [c.strip() for c in low_priority_companies.split(",") if c.strip()]
        },
        "languages": {
            lang.split(":")[0].strip(): lang.split(":")[1].strip()
            for lang in languages_input.split(",") if ":" in lang
        },
        "interests": [i.strip() for i in interests.split(",") if i.strip()],
        "notice_period": notice_period.strip(),
        "salary_range_inr": salary_range.strip(),
        "additional_info": {
            "gender": gender,
            "disability": disability.strip(),
            "ethnicity": ethnicity.strip(),
            "legal_authorization": authorization.strip()
        },
        "resume_filename": str(resume_path) if resume_path else ""
    }

    try:
        with open(CONFIG_YAML, "w") as f:
            yaml.dump(user_data, f, sort_keys=False)

        logging.info("Config saved successfully")
        st.info("🚀 Configuration saved. Triggering scraper to update jobs list...")
        
        # Function to run scraper
        def run_scraper():
            try:
                # Use absolute path to ensure it's found
                script_path = os.path.join(os.getcwd(), "core", "scraper.py")
                subprocess.run(["python", script_path], check=True)
                logging.info("Auto-triggered scraper completed successfully")
            except Exception as e:
                logging.error(f"Auto-triggered scraper failed: {e}")

        # Run in background so UI doesn't freeze
        thread = threading.Thread(target=run_scraper)
        thread.start()

        st.success("✅ Scraper is running in the background to fetch new jobs!")
        st.info("👉 You can go to 'Job Matcher' page now; jobs will update soon.")

    except Exception as e:
        logging.error(f"Config save failed: {e}")
        st.error(f"Failed to save config: {e}")
