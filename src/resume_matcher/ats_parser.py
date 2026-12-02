
import re
import pdfplumber


def analyze_resume_pdf(file_path):
    """
    Evaluate basic ATS compatibility using PDF text extraction,
    contact information, section headings, page count and content.
    """

    with pdfplumber.open(file_path) as pdf:
        page_count = len(pdf.pages)

        page_texts = [
            page.extract_text() or ""
            for page in pdf.pages
        ]

    full_text = "\n".join(page_texts)
    clean_text = full_text.strip()
    lower_text = clean_text.lower()

    word_count = len(clean_text.split())

    checks = []

    def add_check(name, passed, points, max_points, details):
        checks.append({
            "check": name,
            "status": "Pass" if passed else "Needs Attention",
            "points": points,
            "max_points": max_points,
            "details": details
        })

    # 1. PDF text extraction: 25 points

    if len(clean_text) >= 200:
        add_check(
            "PDF Text Extraction",
            True,
            25,
            25,
            "The PDF contains extractable text."
        )
    elif len(clean_text) >= 50:
        add_check(
            "PDF Text Extraction",
            False,
            12,
            25,
            "Only limited text was extracted. Check PDF readability."
        )
    else:
        add_check(
            "PDF Text Extraction",
            False,
            0,
            25,
            "Very little text was extracted. The PDF may be scanned or image-based."
        )

    # 2. Email detection: 10 points

    email_found = bool(
        re.search(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            clean_text
        )
    )

    add_check(
        "Email Address",
        email_found,
        10 if email_found else 0,
        10,
        "Email address detected." if email_found
        else "No recognizable email address found."
    )

    # 3. Phone detection: 10 points

    phone_candidates = re.findall(
        r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)",
        clean_text
    )

    phone_found = any(
        10 <= len(re.sub(r"\D", "", number)) <= 15
        for number in phone_candidates
    )

    add_check(
        "Phone Number",
        phone_found,
        10 if phone_found else 0,
        10,
        "A recognizable phone number was detected."
        if phone_found
        else "No recognizable phone number found."
    )

    # 4. Standard section headings: 20 points

    section_patterns = {
        "Experience": [
            r"professional experience",
            r"work experience",
            r"internship experience",
            r"experience"
        ],
        "Education": [
            r"education",
            r"academic background",
            r"educational qualifications"
        ],
        "Skills": [
            r"technical skills",
            r"skills",
            r"core competencies"
        ],
        "Projects": [
            r"projects",
            r"academic projects",
            r"personal projects"
        ]
    }

    found_sections = []

    for section, patterns in section_patterns.items():
        for pattern in patterns:
            if re.search(
                rf"(?im)^\s*{pattern}\s*:?\s*$",
                clean_text
            ):
                found_sections.append(section)
                break

    section_points = len(found_sections) * 5

    add_check(
        "Standard Resume Sections",
        len(found_sections) >= 3,
        section_points,
        20,
        (
            "Detected: " + ", ".join(found_sections)
            if found_sections
            else "No standard section headings were detected."
        )
    )

    # 5. Page count: 10 points

    if 1 <= page_count <= 2:
        page_points = 10
        page_passed = True
        page_details = f"Resume contains {page_count} page(s)."
    elif page_count == 3:
        page_points = 5
        page_passed = False
        page_details = "Three pages detected. Review whether all content is necessary."
    else:
        page_points = 0
        page_passed = False
        page_details = f"Unusual resume length: {page_count} pages."

    add_check(
        "Resume Length",
        page_passed,
        page_points,
        10,
        page_details
    )

    # 6. Content volume: 15 points

    if 150 <= word_count <= 1200:
        word_points = 15
        word_passed = True
        word_details = f"{word_count} words extracted."
    elif 80 <= word_count < 150 or 1200 < word_count <= 1600:
        word_points = 8
        word_passed = False
        word_details = (
            f"{word_count} words extracted. Review content length."
        )
    else:
        word_points = 0
        word_passed = False
        word_details = (
            f"{word_count} words extracted. Content may be too short or lengthy."
        )

    add_check(
        "Content Volume",
        word_passed,
        word_points,
        15,
        word_details
    )

    # 7. Date detection: 10 points

    date_found = bool(
        re.search(
            r"\b(?:19|20)\d{2}\b|"
            r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|"
            r"apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
            r"sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
            r"dec(?:ember)?)\s+\d{4}\b",
            lower_text
        )
    )

    add_check(
        "Date Information",
        date_found,
        10 if date_found else 0,
        10,
        "Recognizable dates or years were detected."
        if date_found
        else "No recognizable dates or years found."
    )

    total_score = sum(item["points"] for item in checks)

    return {
        "score": total_score,
        "page_count": page_count,
        "word_count": word_count,
        "extracted_characters": len(clean_text),
        "checks": checks,
        "limitations": [
            "This is a basic PDF compatibility assessment, not a test against a company's ATS.",
            "It does not reliably detect columns, tables, font problems or visual reading order.",
            "A passing check does not guarantee successful ATS parsing."
        ]
    }
