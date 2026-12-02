
from resume_matcher.extractor import pdf_to_text
from resume_matcher.llm_extractor import (
    extract_resume_data,
    extract_jd_data
)

print("Reading PDFs...")

resume_text = pdf_to_text("data/resumes/Student_Resume.pdf")
jd_text = pdf_to_text("data/Job_Description.pdf")

print("\nExtracting resume information...")
resume = extract_resume_data(resume_text)

print("\nExtracting job description information...")
jd = extract_jd_data(jd_text)

print("\n========== RESUME DATA ==========")
print(resume.model_dump_json(indent=2))

print("\n========== JOB DESCRIPTION DATA ==========")
print(jd.model_dump_json(indent=2))

print("\nLLM extraction successful!")
