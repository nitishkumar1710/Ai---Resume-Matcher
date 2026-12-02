
from pydantic import BaseModel, Field, field_validator


class ResumeData(BaseModel):
    name: str = Field(description="Candidate's full name")
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class JobDescriptionData(BaseModel):
    job_title: str = Field(default="Not specified")
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    experience_required: str = Field(default="Not specified")

    @field_validator("job_title", "experience_required", mode="before")
    @classmethod
    def normalize_string(cls, value):
        if isinstance(value, list):
            return ", ".join(str(item) for item in value) if value else "Not specified"
        return value
