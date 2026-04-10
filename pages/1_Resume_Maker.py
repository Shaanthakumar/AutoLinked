import base64
import streamlit as st
import logging
import os

from core.resume import Resume
from core.pdf_utils import DocxToPDF
from docx import Document
from docx.shared import Pt

from utils.env_loader import get_env

# -------------------------------
# ENV VALIDATION
# -------------------------------
try:
    get_env("TOKEN", required=True)
    get_env("resume_model", required=True)
except Exception as e:
    st.error(str(e))
    st.stop()

# -------------------------------
# LOGGING
# -------------------------------
logging.basicConfig(
    filename="resume_generator.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# -------------------------------
# UI CONFIG
# -------------------------------
st.set_page_config(page_title="Customizable Resume Maker", page_icon=":invoice:")
st.title("Customizable ATS-Friendly Resume Generator")
st.write("Fill in the details below to generate a fully customizable resume.")

# -------------------------------
# HELPERS
# -------------------------------
def validate_input(inputs):
    return all(inputs)

# -------------------------------
# SESSION STATE INIT
# -------------------------------
if "education_entries" not in st.session_state:
    st.session_state.education_entries = []

if "experience_entries" not in st.session_state:
    st.session_state.experience_entries = []

if "project_entries" not in st.session_state:
    st.session_state.project_entries = []

# -------------------------------
# FORM
# -------------------------------
with st.form(key="resume_form"):
    name = st.text_input("*Your Name")
    position = st.text_input("*Position/Role")

    st.subheader("Contact Information")
    email = st.text_input("*Email")
    phone = st.text_input("*Phone")
    linkedin = st.text_input("LinkedIn Profile (Optional)")
    github = st.text_input("GitHub Profile (Optional)")
    location = st.text_input("Location")

    st.subheader("About Me")
    about = st.text_area("About Me (Optional)")

    st.subheader("Skills & Expertise")
    skills = st.text_area("*Skills")

    st.subheader("Job Description")
    job_role = st.text_input("*Job Role")
    job_responsibilities = st.text_area("*Job Responsibilities")

    submit_button = st.form_submit_button("Generate Resume")

# -------------------------------
# DYNAMIC SECTIONS
# -------------------------------
st.subheader("Education")
if st.button("+ Add Education"):
    st.session_state.education_entries.append({
        "Institution": "",
        "Course": "",
        "CGPA": "",
        "Duration": ""
    })

for i, edu in enumerate(st.session_state.education_entries):
    with st.expander(f"Education {i + 1}"):
        edu["Institution"] = st.text_input(f"Institution {i}", edu["Institution"], key=f"edu_inst_{i}")
        edu["Course"] = st.text_input(f"Course {i}", edu["Course"], key=f"edu_course_{i}")
        edu["CGPA"] = st.text_input(f"CGPA {i}", edu["CGPA"], key=f"edu_cgpa_{i}")
        edu["Duration"] = st.text_input(f"Duration {i}", edu["Duration"], key=f"edu_dur_{i}")

st.subheader("Work Experience")
if st.button("+ Add Experience"):
    st.session_state.experience_entries.append({
        "Company": "",
        "Job Title": "",
        "Duration": "",
        "Responsibilities": ""
    })

for i, exp in enumerate(st.session_state.experience_entries):
    with st.expander(f"Experience {i + 1}"):
        exp["Company"] = st.text_input(f"Company {i}", exp["Company"], key=f"exp_comp_{i}")
        exp["Job Title"] = st.text_input(f"Title {i}", exp["Job Title"], key=f"exp_title_{i}")
        exp["Duration"] = st.text_input(f"Duration {i}", exp["Duration"], key=f"exp_dur_{i}")
        exp["Responsibilities"] = st.text_area(f"Responsibilities {i}", exp["Responsibilities"], key=f"exp_resp_{i}")

st.subheader("Projects")
if st.button("+ Add Project"):
    st.session_state.project_entries.append({
        "Project Name": "",
        "Description": "",
        "Duration": ""
    })

for i, proj in enumerate(st.session_state.project_entries):
    with st.expander(f"Project {i + 1}"):
        proj["Project Name"] = st.text_input(f"Project {i}", proj["Project Name"], key=f"proj_name_{i}")
        proj["Description"] = st.text_area(f"Description {i}", proj["Description"], key=f"proj_desc_{i}")
        proj["Duration"] = st.text_input(f"Duration {i}", proj["Duration"], key=f"proj_dur_{i}")

# -------------------------------
# GENERATION
# -------------------------------
if submit_button:

    if not name.strip():
        st.error("Name is required")
        st.stop()

    required = [name, position, email, phone, skills, job_role, job_responsibilities]

    if not validate_input(required):
        st.warning("Please fill all required fields")
        st.stop()

    education_text = "\n".join([
        f"{e['Institution']} | {e['Course']} | {e['CGPA']} | {e['Duration']}"
        for e in st.session_state.education_entries
    ]) or "Not Provided"

    experience_text = "\n".join([
        f"{e['Company']} | {e['Job Title']} ({e['Duration']}): {e['Responsibilities']}"
        for e in st.session_state.experience_entries
    ]) or "No experience"

    project_text = "\n".join([
        f"{p['Project Name']} ({p['Duration']}): {p['Description']}"
        for p in st.session_state.project_entries
    ]) or "No projects"

    resume = Resume(
        name=name,
        contact=f"{email} | {phone} | {linkedin or 'N/A'} | {github or 'N/A'} | {location or 'N/A'}",
        education=education_text,
        skills=skills,
        experience=experience_text,
        projects=project_text,
        job=job_role
    )

    st.info("Generating resume...")

    try:
        response = resume.run()
    except Exception as e:
        st.error(f"API Error: {e}")
        st.stop()

    if response.startswith("⚠"):
        st.error(response)
        st.stop()

    st.subheader("Generated Resume")
    st.code(response)

    # Extract clean content
    if "**Expected Output:**" in response:
        _, clean_text = response.split("**Expected Output:**", 1)
        clean_text = clean_text.strip()
    else:
        clean_text = response.strip()

    # Save file
    save_dir = "data/resumes"
    os.makedirs(save_dir, exist_ok=True)

    file_path = os.path.join(save_dir, f"{name}_resume.docx")

    doc = Document()

    for line in clean_text.split("\n"):
        p = doc.add_paragraph(line.strip())
        if p.runs:
            p.runs[0].font.size = Pt(10.5)

    try:
        doc.save(file_path)
        st.success("Resume saved successfully")

        with open(file_path, "rb") as f:
            st.download_button(
                label="Download Resume",
                data=f,
                file_name=f"{name}_resume.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
    except Exception as e:
        st.error(f"Save failed: {e}")