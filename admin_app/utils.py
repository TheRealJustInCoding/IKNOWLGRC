import pdfplumber, docx, pytesseract, os, requests, warnings,io, fitz, re, nltk
from django.conf import settings
from openai import OpenAI
from groq import Groq
from pdf2image import convert_from_path
from io import BytesIO
from PIL import Image
from nltk.tokenize import sent_tokenize

client = Groq(api_key=settings.GROQ_API_KEY)  # Or replace with your actual key

def extract_tables_recursively(table):
    """
    Recursively extract tables (including nested tables) from a docx table.
    Returns a nested list representing table rows and cells.
    """
    data = []
    for row in table.rows:
        row_data = []
        for cell in row.cells:
            nested_tables = cell.tables
            if nested_tables:
                nested_texts = []
                for nested_table in nested_tables:
                    nested_table_data = extract_tables_recursively(nested_table)
                    nested_texts.append('\n'.join(['\t'.join(r) for r in nested_table_data]))
                cell_text = '\n'.join(nested_texts)
            else:
                cell_text = cell.text.strip()
            row_data.append(cell_text)
        data.append(row_data)
    return data


def extract_text_and_tables_from_docx(file):
    doc = docx.Document(file)
    paragraphs = []
    tables = []

    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text.strip())

    for table in doc.tables:
        table_data = extract_tables_recursively(table)
        tables.append(table_data)

    all_tables_text = []
    for table in tables:
        for row in table:
            all_tables_text.append('\t'.join(row))

    full_text = "\n".join(paragraphs + all_tables_text)
    return full_text, tables


def extract_text_and_tables_from_pdf(file):
    text = ""
    tables = []
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text += page_text + "\n"

            page_tables = page.extract_tables()
            for table in page_tables:
                tables.append(table)

            for table in page_tables:
                for row in table:
                    text += '\t'.join(cell or '' for cell in row) + "\n"

    return text.strip(), tables

nltk.download('punkt')

def extract_important_info(text, keywords=None, max_sentences=5):
    """
    Extracts a summary and metadata from text using keyword-based filtering.
    Works for both DOCX and PDF (including OCR outputs).
    """
    if keywords is None:
        keywords = ['project', 'budget', 'deadline', 'summary', 'recommendation', 'introduction']

    cleaned_text = re.sub(r"\[OCR_Page\d+_Image\d+\]", " ", text)
    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()

    sentences = sent_tokenize(cleaned_text)

    important_lines = [s for s in sentences if any(k in s.lower() for k in keywords)]

    if important_lines:
        summary = " ".join(important_lines[:max_sentences])
    else:
        summary = " ".join(sentences[:max_sentences]) if sentences else ""

    authors = ""
    department = ""
    date_issued = ""
    extracted_keywords = ", ".join(keywords)

    return {
        "summary": summary.strip(),
        "keywords": extracted_keywords,
        "authors": authors,
        "department": department,
        "date_issued": date_issued,
    }

warnings.filterwarnings("ignore", category=UserWarning, module="pdfminer")

def extract_text_from_docx(file):
    doc = docx.Document(file)
    return "\n".join([para.text for para in doc.paragraphs if para.text.strip()])


def extract_text_from_pdf(file):
    """
    Extract all text from a PDF (native text + tables + OCR from images).
    Works with both file path and Django InMemoryUploadedFile.
    """
    text = ""
    tables = []

    try:
        # Normalize input into BytesIO
        if hasattr(file, "read"):  # InMemoryUploadedFile (Django)
            file.seek(0)
            file_bytes = file.read()
            file_stream = BytesIO(file_bytes)
            file.seek(0)
            doc = fitz.open(stream=file_bytes, filetype="pdf")
        else:  # file path
            with open(file, "rb") as f:
                file_bytes = f.read()
            file_stream = BytesIO(file_bytes)
            doc = fitz.open(stream=file_bytes, filetype="pdf")

        for page_index, page in enumerate(doc):
            # 1. Native text extraction
            page_text = page.get_text("text") or ""
            text += page_text + "\n"

            # 2. Tables (detected by tabs)
            blocks = page.get_text("blocks")
            for b in blocks:
                if "\t" in b[4]:
                    tables.append(b[4])
                    text += b[4] + "\n"

            # 3. OCR on embedded images (always attempt)
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                img_pil = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                ocr_text = pytesseract.image_to_string(img_pil, lang="eng")
                if ocr_text.strip():
                    text += f"\n[OCR_Page{page_index+1}_Image{img_index+1}]\n" + ocr_text + "\n"

        # 4. Fallback OCR if still empty
        if not text.strip():
            print("⚠️ No text found at all, forcing OCR for each page...")
            for page_index in range(len(doc)):
                pix = doc[page_index].get_pixmap()
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                text += pytesseract.image_to_string(img, lang="eng") + "\n"

    except Exception as e:
        print("❌ Error extracting PDF:", e)

    return text.strip(), tables

def get_public_impact_analysis_groq(text: str) -> str:
    model_id = getattr(settings, "GROQ_MODEL_ID", "llama-3.3-70b-versatile")
    try:
        prompt = (
            "You are an AI expert analyzing public documents for their benefit to the public.\n\n"
            "Analyze the following document and summarize how it could positively impact the community:\n\n"
            f"{text}"
        )

        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=512,
        )

        if hasattr(response, "choices") and response.choices:
            return response.choices[0].message.content.strip()

        return "No impact analysis returned."

    except Exception as e:
        print("❌ Groq API error:", e)
        return f"Impact analysis unavailable: {str(e)}"
    

def list_groq_models():
    url = "https://api.groq.com/openai/v1/models"
    headers = {
        "Authorization": f"Bearer {os.environ['GROQ_API_KEY']}",
        "Content-Type": "application/json",
    }
    resp = requests.get(url, headers=headers)
    return resp.json().get("data", [])