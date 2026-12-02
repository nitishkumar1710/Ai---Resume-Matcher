

import json
from pathlib import Path

from sentence_transformers import SentenceTransformer

from resume_matcher.extractor import pdf_to_text
from resume_matcher.llm_extractor import (
    extract_resume_data,
    extract_jd_data
)
from resume_matcher.store import ResumeVectorStore

from resume_matcher.scorer import (
    build_resume_text,
    calculate_keyword_score,
    calculate_requirement_score,
    calculate_overall_score,
    classify_match,
    generate_suggestions
)


# ==========================================
# 1. PDF EXTRACTION
# ==========================================

print("\n========== PDF EXTRACTION ==========")

resume_text = pdf_to_text("data/resumes/Student_Resume.pdf")
jd_text = pdf_to_text("data/Job_Description.pdf")


# ==========================================
# 2. LLM INFORMATION EXTRACTION
# ==========================================

print("\n========== LLM EXTRACTION ==========")

resume_file = Path("data/extracted_resume.json")
jd_file = Path("data/extracted_jd.json")

if resume_file.exists() and jd_file.exists():

    print("Loading saved extraction...")

    resume_data = json.loads(resume_file.read_text())
    jd_data = json.loads(jd_file.read_text())

else:

    print("Extracting information using Groq...")

    resume = extract_resume_data(resume_text)
    jd = extract_jd_data(jd_text)

    resume_data = resume.model_dump()
    jd_data = jd.model_dump()

    resume_file.write_text(
        json.dumps(resume_data, indent=2)
    )

    jd_file.write_text(
        json.dumps(jd_data, indent=2)
    )

print("Resume and JD information ready!")


# ==========================================
# 3. PREPARE SKILLS AND RESUME CONTENT
# ==========================================

resume_skills = resume_data.get("skills", [])
jd_skills = jd_data.get("required_skills", [])

if not resume_skills:
    raise ValueError("No skills found in the resume.")

if not jd_skills:
    raise ValueError("No requirements found in the job description.")

resume_full_text = build_resume_text(resume_data)


# ==========================================
# 4. GENERATE EMBEDDINGS
# ==========================================

print("\n========== GENERATING EMBEDDINGS ==========")

model = SentenceTransformer("all-MiniLM-L6-v2")

resume_vectors = model.encode(
    resume_skills,
    normalize_embeddings=True
)

jd_vectors = model.encode(
    jd_skills,
    normalize_embeddings=True
)

print("Embeddings generated successfully!")


# ==========================================
# 5. QDRANT VECTOR STORAGE
# ==========================================

print("\n========== QDRANT STORAGE ==========")

store = ResumeVectorStore()

try:

    store.reset_collection(
        vector_size=len(resume_vectors[0])
    )

    store.add_resume_skills(
        resume_skills,
        resume_vectors
    )

    print(
        f"Stored {len(resume_skills)} resume skill entries in Qdrant."
    )


    # ======================================
    # 6. HYBRID MATCHING
    # ======================================

    print("\n========== HYBRID MATCHING ==========")

    results = []

    for index, requirement in enumerate(jd_skills):

        # Semantic matching through Qdrant
        matches = store.search(
            jd_vectors[index],
            limit=1
        )

        if matches:
            semantic_score = matches[0].score
            closest_skill = matches[0].payload["skill"]
        else:
            semantic_score = 0.0
            closest_skill = "No matching evidence found"

        # Keyword matching against complete resume
        keyword_score = calculate_keyword_score(
            requirement,
            resume_full_text
        )

        # Combined score
        final_score = calculate_requirement_score(
            semantic_score,
            keyword_score
        )

        status = classify_match(final_score)

        results.append({
            "requirement": requirement,
            "closest_skill": closest_skill,
            "semantic_score": semantic_score,
            "keyword_score": keyword_score,
            "score": final_score,
            "status": status
        })


    # ======================================
    # 7. REQUIREMENT ANALYSIS
    # ======================================

    print("\n========== REQUIREMENT ANALYSIS ==========")

    for item in results:

        print(f"\nRequirement: {item['requirement']}")

        print(
            f"Closest Resume Evidence: {item['closest_skill']}"
        )

        print(
            f"Semantic Score: {item['semantic_score']:.3f}"
        )

        print(
            f"Keyword Score: {item['keyword_score']:.3f}"
        )

        print(
            f"Hybrid Score: {item['score']:.3f}"
        )

        print(
            f"Status: {item['status']}"
        )


    # ======================================
    # 8. FINAL MATCH REPORT
    # ======================================

    overall_score = calculate_overall_score(results)

    print("\n========== FINAL MATCH REPORT ==========")

    print(
        f"Candidate: {resume_data.get('name', 'Unknown')}"
    )

    print(
        f"Job Role: {jd_data.get('job_title', 'Not specified')}"
    )

    print(
        f"Estimated Overall Match: {overall_score:.2f}%"
    )


    # ======================================
    # 9. MATCHED REQUIREMENTS
    # ======================================

    print("\n========== MATCHED REQUIREMENTS ==========")

    for item in results:
        if item["status"] == "Matched":
            print(f"+ {item['requirement']}")


    # ======================================
    # 10. PARTIAL MATCHES
    # ======================================

    print("\n========== PARTIAL MATCHES ==========")

    for item in results:
        if item["status"] == "Partial Match":
            print(f"~ {item['requirement']}")


    # ======================================
    # 11. MISSING REQUIREMENTS
    # ======================================

    print("\n========== MISSING REQUIREMENTS ==========")

    for item in results:
        if item["status"] == "Missing":
            print(f"- {item['requirement']}")


    # ======================================
    # 12. IMPROVEMENT SUGGESTIONS
    # ======================================

    print("\n========== IMPROVEMENT SUGGESTIONS ==========")

    suggestions = generate_suggestions(results)

    for suggestion in suggestions:
        print(f"- {suggestion}")


finally:
    store.close()


print("\n========== PIPELINE COMPLETED ==========")
