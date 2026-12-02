import re


def as_list(value):
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return [str(x) for x in value]


def check_requirement(requirement, sections):
    req = str(requirement).strip().lower()
    req_words = set(re.findall(r"[a-zA-Z0-9+#.]+", req))

    stopwords = {
        "and", "the", "for", "with", "from", "using",
        "ability", "knowledge", "experience", "skills"
    }
    req_words -= stopwords

    best_score = 0
    best_section = "No evidence found"
    best_evidence = "No clear evidence found"

    for section, entries in sections.items():
        for entry in entries:
            text = str(entry)
            lower = text.lower()

            if req and req in lower:
                score = 1.0
            else:
                words = set(re.findall(r"[a-zA-Z0-9+#.]+", lower))
                words -= stopwords
                score = (
                    len(req_words & words) / len(req_words)
                    if req_words else 0
                )

            if score > best_score:
                best_score = score
                best_section = section
                best_evidence = text

    if best_score >= 0.60:
        status = "Matched"
    elif best_score >= 0.30:
        status = "Partial"
    else:
        status = "Missing"

    return {
        "requirement": requirement,
        "status": status,
        "evidence_section": best_section,
        "evidence": best_evidence
    }


def assess_screening(resume_data, jd_data):

    sections = {
        "Skills": as_list(resume_data.get("skills")),
        "Education": as_list(resume_data.get("education")),
        "Experience": as_list(resume_data.get("experience")),
        "Projects": as_list(resume_data.get("projects")),
        "Certifications": as_list(resume_data.get("certifications"))
    }

    mandatory = [
        check_requirement(x, sections)
        for x in as_list(jd_data.get("required_skills"))
    ]

    preferred = [
        check_requirement(x, sections)
        for x in as_list(jd_data.get("preferred_skills"))
    ]

    qualifications = [
        check_requirement(x, sections)
        for x in as_list(jd_data.get("qualifications"))
    ]

    def group_score(items):
        if not items:
            return None

        points = {
            "Matched": 1,
            "Partial": 0.5,
            "Missing": 0
        }

        return sum(points[x["status"]] for x in items) / len(items)

    groups = [
        (group_score(mandatory), 0.70),
        (group_score(preferred), 0.20),
        (group_score(qualifications), 0.10)
    ]

    available_weight = sum(
        weight for score, weight in groups if score is not None
    )

    if available_weight:
        score = sum(
            value * weight
            for value, weight in groups
            if value is not None
        ) / available_weight
        overall_score = round(score * 100)
    else:
        overall_score = 0

    missing = [
        x["requirement"] for x in mandatory
        if x["status"] == "Missing"
    ]

    partial = [
        x["requirement"] for x in mandatory
        if x["status"] == "Partial"
    ]

    if overall_score >= 75 and not missing:
        verdict = "Strong Match"
    elif overall_score >= 50:
        verdict = "Moderate Match"
    else:
        verdict = "Low Match"

    experience = jd_data.get(
        "experience_required", "Not specified"
    )

    return {
        "score": overall_score,
        "verdict": verdict,
        "mandatory": mandatory,
        "preferred": preferred,
        "qualifications": qualifications,
        "missing_mandatory": missing,
        "partial_mandatory": partial,
        "experience_required": experience,
        "experience_note": (
            f"Manually verify the JD experience requirement: {experience}"
            if experience and str(experience).lower() != "not specified"
            else "No specific experience requirement was extracted."
        ),
        "limitations": [
            "Evidence matching uses text overlap, not human verification.",
            "Related skills and synonyms may be missed.",
            "A match does not prove the candidate has the claimed skill.",
            "This is an estimate, not a company's ATS or hiring decision."
        ]
    }
