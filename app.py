import tempfile
from pathlib import Path

import streamlit as st
import pandas as pd
from sentence_transformers import SentenceTransformer

from resume_matcher.ats_parser import analyze_resume_pdf
from resume_matcher.extractor import pdf_to_text
from resume_matcher.llm_extractor import (
    extract_resume_data,
    extract_jd_data
)
from resume_matcher.store import ResumeVectorStore
from resume_matcher.screening import assess_screening
from resume_matcher.scorer import (
    build_resume_text,
    calculate_keyword_score,
    calculate_requirement_score,
    calculate_overall_score,
    classify_match,
    generate_suggestions
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Resume Matcher",
    page_icon="📄",
    layout="wide"
)

st.title("📄 AI Resume Matcher")

st.write(
    "Upload a resume and job description to analyze "
    "their compatibility using AI and semantic matching."
)


# ==========================================
# LOAD EMBEDDING MODEL
# ==========================================

@st.cache_resource
def load_embedding_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


# ==========================================
# FILE UPLOAD
# ==========================================

st.subheader("Upload Documents")

col1, col2 = st.columns(2)

with col1:
    resume_file = st.file_uploader(
        "Upload Resume (PDF)",
        type=["pdf"],
        key="resume"
    )

with col2:
    jd_file = st.file_uploader(
        "Upload Job Description (PDF)",
        type=["pdf"],
        key="jd"
    )


# ==========================================
# ANALYZE BUTTON
# ==========================================

if st.button(
    "Analyze Resume",
    type="primary",
    disabled=not (resume_file and jd_file)
):

    store = None
    st.session_state.pop("report", None)

    try:
        with st.spinner("Processing documents..."):

            # Save uploaded files temporarily
            with tempfile.TemporaryDirectory() as temp_dir:
                resume_path = Path(temp_dir) / "resume.pdf"
                jd_path = Path(temp_dir) / "job_description.pdf"

                resume_path.write_bytes(resume_file.getvalue())
                jd_path.write_bytes(jd_file.getvalue())

                # Extract PDF text
                resume_text = pdf_to_text(str(resume_path))
                jd_text = pdf_to_text(str(jd_path))

                # ATS compatibility assessment
                ats_report = analyze_resume_pdf(str(resume_path))

                if not resume_text.strip() or not jd_text.strip():
                    st.error(
                        "Could not extract text from one of the PDFs. "
                        "Please upload text-readable PDFs."
                    )
                    st.stop()

                # Extract structured information using Groq
                resume_data = extract_resume_data(
                    resume_text
                ).model_dump()

                jd_data = extract_jd_data(
                    jd_text
                ).model_dump()

            # ==========================================
            # PREPARE DATA
            # ==========================================

            resume_skills = resume_data.get("skills", [])
            jd_skills = jd_data.get("required_skills", [])

            if not resume_skills or not jd_skills:
                st.error(
                    "Could not identify skills or requirements. "
                    "Please check the uploaded documents."
                )
                st.stop()

            resume_full_text = build_resume_text(resume_data)

            # ==========================================
            # GENERATE EMBEDDINGS
            # ==========================================

            model = load_embedding_model()

            resume_vectors = model.encode(
                resume_skills,
                normalize_embeddings=True
            )

            jd_vectors = model.encode(
                jd_skills,
                normalize_embeddings=True
            )

            # ==========================================
            # QDRANT STORAGE
            # ==========================================

            store = ResumeVectorStore()

            store.reset_collection(
                vector_size=len(resume_vectors[0])
            )

            store.add_resume_skills(
                resume_skills,
                resume_vectors
            )

            # ==========================================
            # HYBRID MATCHING
            # ==========================================

            results = []

            for index, requirement in enumerate(jd_skills):
                matches = store.search(
                    jd_vectors[index],
                    limit=1
                )

                if matches:
                    semantic_score = matches[0].score
                    closest_skill = matches[0].payload["skill"]
                else:
                    semantic_score = 0.0
                    closest_skill = "No evidence found"

                keyword_score = calculate_keyword_score(
                    requirement,
                    resume_full_text
                )

                final_score = calculate_requirement_score(
                    semantic_score,
                    keyword_score
                )

                results.append({
                    "Requirement": requirement,
                    "Closest Resume Evidence": closest_skill,
                    "Semantic Score": round(semantic_score, 3),
                    "Keyword Score": round(keyword_score, 3),
                    "Hybrid Score": round(final_score, 3),
                    "Status": classify_match(final_score)
                })

            # ==========================================
            # OVERALL MATCH SCORE
            # ==========================================

            overall_score = calculate_overall_score([
                {"score": item["Hybrid Score"]}
                for item in results
            ])

            # ==========================================
            # IMPROVEMENT SUGGESTIONS
            # ==========================================

            suggestions = generate_suggestions([
                {
                    "requirement": item["Requirement"],
                    "score": item["Hybrid Score"],
                    "status": item["Status"]
                }
                for item in results
            ])

            # ==========================================
            # JD SCREENING ASSESSMENT
            # ==========================================

            screening_report = assess_screening(
                resume_data,
                jd_data
            )

            # ==========================================
            # SAVE REPORT
            # ==========================================

            st.session_state["report"] = {
                "candidate": resume_data.get("name", "Unknown"),
                "job_title": jd_data.get(
                    "job_title",
                    "Not specified"
                ),
                "score": overall_score,
                "results": results,
                "suggestions": suggestions,
                "ats": ats_report,
                "screening": screening_report
            }

    except Exception as error:
        st.error(f"An error occurred: {error}")

    finally:
        if store is not None:
            store.close()


# ==========================================
# DISPLAY REPORT
# ==========================================

if "report" in st.session_state:

    report = st.session_state["report"]

    st.divider()
    st.header("Resume Matching Report")

    st.write(f"**Candidate:** {report['candidate']}")
    st.write(f"**Job Role:** {report['job_title']}")

    st.metric(
        label="Estimated Resume–JD Match",
        value=f"{report['score']:.2f}%"
    )

    st.caption(
        "This is an experimental matching score based on "
        "semantic similarity and keyword overlap, not a hiring probability."
    )

    # ==========================================
    # ATS COMPATIBILITY REPORT
    # ==========================================

    st.divider()
    st.header("ATS Compatibility Assessment")

    ats = report["ats"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "ATS Compatibility",
        f"{ats['score']}/100"
    )

    col2.metric(
        "Pages",
        ats["page_count"]
    )

    col3.metric(
        "Extracted Words",
        ats["word_count"]
    )

    st.subheader("ATS Checks")

    ats_df = pd.DataFrame(ats["checks"])

    st.dataframe(
        ats_df,
        width="stretch",
        hide_index=True
    )

    with st.expander("ATS Assessment Limitations"):
        for limitation in ats["limitations"]:
            st.write(f"- {limitation}")

    # ==========================================
    # JD SCREENING ASSESSMENT
    # ==========================================

    screening = report["screening"]

    st.divider()
    st.header("JD Screening Assessment")

    col1, col2 = st.columns(2)

    col1.metric(
        "Screening Match Score",
        f"{screening['score']}/100"
    )

    col2.metric(
        "Screening Verdict",
        screening["verdict"]
    )

    if screening["missing_mandatory"]:
        st.error(
            "Missing mandatory requirements: "
            + ", ".join(screening["missing_mandatory"])
        )
    else:
        st.success(
            "No mandatory skills were classified as missing."
        )

    if screening["partial_mandatory"]:
        st.warning(
            "Partially matched mandatory requirements: "
            + ", ".join(screening["partial_mandatory"])
        )

    if screening["mandatory"]:
        st.subheader("Mandatory Skills")
        st.dataframe(
            pd.DataFrame(screening["mandatory"]),
            hide_index=True,
            width="stretch"
        )
    else:
        st.info("No mandatory skills were extracted from the JD.")

    if screening["preferred"]:
        st.subheader("Preferred Skills")
        st.dataframe(
            pd.DataFrame(screening["preferred"]),
            hide_index=True,
            width="stretch"
        )

    if screening["qualifications"]:
        st.subheader("Qualifications")
        st.dataframe(
            pd.DataFrame(screening["qualifications"]),
            hide_index=True,
            width="stretch"
        )

    st.info(screening["experience_note"])

    with st.expander("Screening Assessment Limitations"):
        for limitation in screening["limitations"]:
            st.write(f"- {limitation}")

    # ==========================================
    # REQUIREMENT ANALYSIS
    # ==========================================

    results_df = pd.DataFrame(report["results"])

    st.subheader("Requirement Analysis")

    st.dataframe(
        results_df,
        width="stretch",
        hide_index=True
    )

    # ==========================================
    # MATCHING SUMMARY
    # ==========================================

    matched = sum(
        item["Status"] == "Matched"
        for item in report["results"]
    )

    partial = sum(
        item["Status"] == "Partial Match"
        for item in report["results"]
    )

    missing = sum(
        item["Status"] == "Missing"
        for item in report["results"]
    )

    st.subheader("Matching Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric("Matched", matched)
    col2.metric("Partial", partial)
    col3.metric("Missing", missing)

    # ==========================================
    # IMPROVEMENT SUGGESTIONS
    # ==========================================

    st.subheader("Improvement Suggestions")

    for suggestion in report["suggestions"]:
        st.write(f"• {suggestion}")

    # ==========================================
    # DOWNLOAD REPORT
    # ==========================================

    csv_data = results_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Matching Report (CSV)",
        data=csv_data,
        file_name="resume_matching_report.csv",
        mime="text/csv",
        width="stretch"
    )
