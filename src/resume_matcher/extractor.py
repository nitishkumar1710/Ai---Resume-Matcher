
import pdfplumber


def pdf_to_text(file_path: str) -> str:

    extracted_text = []

    with pdfplumber.open(file_path) as pdf:

        print(f"Total pages: {len(pdf.pages)}")

        for page_number, page in enumerate(pdf.pages, start=1):

            text = page.extract_text()

            if text:
                extracted_text.append(text)

            print(f"Processed page {page_number}")

    return "\n".join(extracted_text)
