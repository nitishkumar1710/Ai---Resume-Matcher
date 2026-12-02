
import os
import json

from groq import Groq
from dotenv import load_dotenv

from resume_matcher.models import ResumeData, JobDescriptionData

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found. Check your .env file.")

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-120b"


def _ask_llm(text: str, instructions: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an information extraction assistant. "
                    "Extract only information supported by the provided text. "
                    "Do not invent missing details. "
                    "Return valid JSON only."
                )
            },
            {
                "role": "user",
                "content": f"{instructions}\n\nDocument text:\n{text}"
            }
        ],
        response_format={"type": "json_object"},
        temperature=0
    )

    return response.choices[0].message.content


def extract_resume_data(text: str) -> ResumeData:
    instructions = """
    Extract the resume information into a JSON object with these fields:
    name, skills, education, experience, projects, certifications.

    All fields except name must be lists of strings.
    If the name is missing, use "Not specified".
    """

    result = _ask_llm(text, instructions)
    return ResumeData.model_validate_json(result)


def extract_jd_data(text: str) -> JobDescriptionData:
    instructions = """
    Extract the job description information into a JSON object with these fields:
    job_title, required_skills, preferred_skills, qualifications,
    responsibilities, experience_required.

    List fields must be lists of strings.
    If the job title or experience requirement is missing,
    use "Not specified".
    """

    result = _ask_llm(text, instructions)
    return JobDescriptionData.model_validate_json(result)
