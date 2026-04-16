import base64
import streamlit as st
import logging
import os

from core.resume import Resume
from core.pdf_utils import DocxToPDF
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

from utils.env_loader import get_env

# -------------------------------
# ENV VALIDATION
# -------------------------------
try:
    get_env("ollama_model", required=True)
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
    
    # 1. Page Setup (Margings)
    sections_list = doc.sections
    for s in sections_list:
        s.top_margin = Inches(0.75)
        s.bottom_margin = Inches(0.75)
        s.left_margin = Inches(0.75)
        s.right_margin = Inches(0.75)

    # 2. Global Style
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(10)

    # 3. Parsing and Formatting
    lines = clean_text.split("\n")
    headers = ["PROFESSIONAL SUMMARY", "TECHNICAL SKILLS", "PROFESSIONAL EXPERIENCE", "EDUCATION", "DECLARATION"]
    current_section = None

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
            
        up_line = line.upper()
        is_header = any(h in up_line for h in headers)

        if i == 0: # NAME
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(line.upper())
            run.bold = True
            run.font.size = Pt(18)
        elif i == 1: # TITLE
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(line)
            run.font.size = Pt(12)
            run.italic = True
            
            # --- ADD A HORIZONTAL LINE ---
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(contact_info_text if 'contact_info_text' in locals() else f"{email} | {phone} | {location}")
            run.font.size = Pt(9)
            
            # Add line after contact
            p_line = doc.add_paragraph()
            p_line.paragraph_format.space_after = Pt(0)
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement
            p_obj = p_line._p
            pPr = p_obj.get_or_add_pPr()
            pBdr = OxmlElement('w:pBdr')
            bottom = OxmlElement('w:bottom')
            bottom.set(qn('w:val'), 'single')
            bottom.set(qn('w:sz'), '6')
            bottom.set(qn('w:space'), '1')
            bottom.set(qn('w:color'), '000000')
            pBdr.append(bottom)
            pPr.append(pBdr)

        elif is_header:
            current_section = next(h for h in headers if h in up_line)
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            run = p.add_run(current_section)
            run.bold = True
            run.font.size = Pt(11)
            # Shade or Underline? Underline is more ATS
            run.underline = True
            
        elif current_section == "TECHNICAL SKILLS" and "|" in line:
            table = doc.add_table(rows=1, cols=2)
            table.autofit = True
            cells = table.rows[0].cells
            cat, skills_list = line.split("|", 1)
            
            # Category
            p_cat = cells[0].paragraphs[0]
            run_cat = p_cat.add_run(cat.strip())
            run_cat.bold = True
            
            # Skills
            cells[1].text = skills_list.strip()
            
        elif current_section == "PROFESSIONAL EXPERIENCE" and "|" in line:
            # Bold the company/date line
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            run = p.add_run(line)
            run.bold = True
        elif current_section == "PROFESSIONAL EXPERIENCE" and line.startswith("Role:"):
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.italic = True
        else:
            p = doc.add_paragraph(line)
            if line.startswith("-") or line.startswith("*"):
                p.style = 'List Bullet'
            p.paragraph_format.space_after = Pt(2)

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