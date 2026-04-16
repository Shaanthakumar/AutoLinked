import ollama
import os
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

class Resume:
    """
    Class to generate ATS-friendly resume using a local Ollama model.
    """

    def __init__(self, name, contact, education, skills, experience, projects, job):
        
        # Default to 'mistral' if not specified in env
        self.model = os.getenv("ollama_model", "mistral")

        self.name = name
        self.contact = contact
        self.education = education 
        self.skills = skills 
        self.experience = experience 
        self.projects = projects 
        self.job = job 

    def construct_prompt(self):
        """
        Constructs a clean prompt for the LLM with job description and candidate details.
        """
        return f"""
You are an expert Executive Resume Writer. Your task is to generate a HIGHLY PROFESSIONAL, ATS-optimized resume. 

**Core Principles:**
1. **Impact-Driven**: Use strong action verbs (e.g., "Architected", "Spearheaded", "Optimized").
2. **Quantifiable Results**: Whenever possible, include metrics or scale.
3. **Structured & Clean**: Follow the exact hierarchy provided.

**REQUIRED SECTIONS:**
- [NAME] (Candidate full name)
- [TITLE] (Professional headline)
- PROFESSIONAL SUMMARY (A high-impact paragraph or bulleted list summarizing expertise)
- TECHNICAL SKILLS (Grouped by category, e.g., 'Languages | Python, C++')
- PROFESSIONAL EXPERIENCE (Company, Role, Dates, and impact-driven bullet points)
- EDUCATION (Degree, Institution, Date)
- DECLARATION (Standard formal declaration)

**Input Data:**
- Name: {self.name}
- Contact: {self.contact}
- Education: {self.education}
- Skills: {self.skills}
- Experience: {self.experience}
- Projects: {self.projects}

**Job Description:**
{self.job}

**Output Guidelines:**
- Use [NAME] and [TITLE] as the first two lines.
- No Markdown like **bold** in the output body (I will handle formatting).
- Use " | " for category/skill separation.
- Ensure the tone is sophisticated and professional.
"""

    def run(self):
        """
        Sends a prompt to the local Ollama instance and returns the generated resume.
        """
        logging.info(f"📤 Sending request to local Ollama (Model: {self.model})...")

        try:
            response = ollama.chat(model=self.model, messages=[
                {
                    'role': 'user',
                    'content': self.construct_prompt(),
                },
            ])

            if 'message' in response and 'content' in response['message']:
                return response['message']['content']
            else:
                logging.warning("⚠ Unexpected format from Ollama API.")
                return str(response)

        except Exception as e:
            logging.error(f"❌ Ollama Request Failed: {e}")
            return f"⚠ Ollama Error: {e}. Make sure Ollama is running locally."








