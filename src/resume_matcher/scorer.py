
import re


STOPWORDS = {
    "a", "an", "the", "and", "or", "to", "of", "in", "for",
    "with", "on", "by", "is", "are", "be", "ability", "strong",
    "basic", "understanding", "familiarity", "interest",
    "working", "skills", "skill", "experience", "knowledge"
}


def normalize_text(text):
    """Convert text into normalized keywords."""
    words = re.findall(r"[a-zA-Z0-9+#.]+", str(text).lower())

    return {
        word for word in words
        if len(word) > 1 and word not in STOPWORDS
    }


def build_resume_text(resume_data):
    """Combine all relevant resume sections."""
    sections = [
        "skills",
        "education",
        "experience",
        "projects",
        "certifications"
    ]

    content = []

    for section in sections:
        values = resume_data.get(section, [])

        if isinstance(values, list):
            content.extend(str(value) for value in values)
        elif values:
            content.append(str(values))

    return " ".join(content)


def calculate_keyword_score(requirement, resume_text):
    """Calculate keyword overlap between requirement and resume."""
    required_words = normalize_text(requirement)
    resume_words = normalize_text(resume_text)

    if not required_words:
        return 0.0

    matched_words = required_words.intersection(resume_words)

    return len(matched_words) / len(required_words)


def calculate_requirement_score(semantic_score, keyword_score):
    """Combine semantic and keyword matching scores."""
    semantic_score = max(0.0, min(1.0, float(semantic_score)))
    keyword_score = max(0.0, min(1.0, float(keyword_score)))

    return (0.65 * semantic_score) + (0.35 * keyword_score)


def classify_match(score):
    """Classify an individual requirement."""
    if score >= 0.55:
        return "Matched"
    elif score >= 0.35:
        return "Partial Match"

    return "Missing"


def calculate_overall_score(results):
    """Calculate the average requirement matching score."""
    if not results:
        return 0.0

    average = sum(item["score"] for item in results) / len(results)

    return average * 100


def generate_suggestions(results):
    """Generate improvement suggestions."""
    suggestions = []

    for item in results:
        if item["status"] == "Missing":
            suggestions.append(
                f"Add relevant evidence for: {item['requirement']}"
            )

        elif item["status"] == "Partial Match":
            suggestions.append(
                f"Strengthen evidence for: {item['requirement']}"
            )

    if not suggestions:
        suggestions.append(
            "Your resume covers the evaluated requirements well. "
            "Keep your supporting experience and project details specific."
        )

    return suggestions
