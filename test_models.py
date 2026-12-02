
from resume_matcher.models import ResumeData, JobDescriptionData

resume = ResumeData(
    name="Test Candidate",
    skills=["C++", "SQL", "Excel"],
    education=["B.Tech Computer Science"],
    experience=["Data Intern"]
)

jd = JobDescriptionData(
    job_title="Data Analyst",
    required_skills=["SQL", "Excel"],
    preferred_skills=["Power BI"],
    qualifications=["Bachelor's Degree"],
    responsibilities=["Analyze business data"]
)

print("RESUME DATA:")
print(resume.model_dump())

print("\nJOB DESCRIPTION DATA:")
print(jd.model_dump())

print("\nPydantic validation successful!")
