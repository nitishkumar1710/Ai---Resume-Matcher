from pathlib import Path
from resume_matcher.extractor import pdf_to_text

resume_path = Path("data/resumes/Student_Resume.pdf")
jd_path = Path("data/Job_Description.pdf")

print("\nReading Resume...")
resume_text = pdf_to_text(str(resume_path))

print("\nReading Job Description...")
jd_text = pdf_to_text(str(jd_path))

print("\n========== RESULTS ==========")
print("Resume characters:", len(resume_text))
print("JD characters:", len(jd_text))
print("Resume successful:", bool(resume_text.strip()))
print("JD successful:", bool(jd_text.strip()))