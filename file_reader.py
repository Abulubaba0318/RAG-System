import os
import pypdf
from docx2pdf import convert
import tempfile
import fitz
from PIL import Image
import cv2
import numpy as np
import io
import re
from pptx import Presentation
import openpyxl
from ocr_engine import ocr_engine


# --------------------- CLEAN OCR TEXT ---------------------
def clean_ocr_text(text):
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[^a-zA-Z0-9\s\.\,\;\:\-\(\)\[\]\{\}/\\&+="\'\!\?\@\#\$\%\^\*]', '', text)
    return text.strip()


# --------------------- PREPROCESS IMAGE FOR OCR ---------------------
def preprocess_image_for_ocr(image):
    img_array = np.array(image)

    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    denoised = cv2.fastNlMeansDenoising(enhanced, None, 10, 7, 21)

    return Image.fromarray(denoised)


# --------------------- READ PPTX ---------------------------
def read_pptx(file_path):
    file_name = os.path.basename(file_path)
    prs = Presentation(file_path)
    pages = []

    for i, slide in enumerate(prs.slides):
        slide_text = ""

        # Extract slide text
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                slide_text += shape.text + "\n"

        if slide_text.strip():
            pages.append({
                "text": slide_text.strip(),
                "page": i + 1,
                "document_name": file_name,
                "type": "text"
            })

        # Extract images from PPT and apply OCR
        for j, shape in enumerate(slide.shapes):
            if shape.shape_type == 13:  # Image
                image = shape.image
                image_bytes = image.blob
                img = Image.open(io.BytesIO(image_bytes))

                preprocessed_img = preprocess_image_for_ocr(img)

                try:
                    ocr_text = ocr_engine.extract_text(preprocessed_img)
                except Exception as e:
                    print(f"OCR failed: {e}")
                    ocr_text = ""

                ocr_text = clean_ocr_text(ocr_text)
                ocr_text = clean_ocr_text(ocr_text)
                
                # Direct OCR text usage
                combined_text = ("[Image Text] " + ocr_text) if ocr_text else ""

                if len(combined_text) > 10:
                    pages.append({
                        "text": combined_text,
                        "page": i + 1,
                        "document_name": file_name,
                        "type": "image",
                        "image_index": j + 1
                    })

    return pages


# --------------------- READ EXCEL ---------------------------
def read_excel(file_path):
    file_name = os.path.basename(file_path)
    wb = openpyxl.load_workbook(file_path, data_only=True)
    chunks = []

    for sheet_index, sheet in enumerate(wb.worksheets, start=1):
        sheet_name = sheet.title
        for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            row_text = " | ".join([str(cell) for cell in row if cell is not None])
            if row_text.strip():
                chunks.append({
                    "text": row_text.strip(),
                    "page": sheet_index,
                    "sheet_name": sheet_name,
                    "row": row_index,
                    "document_name": file_name,
                    "type": "text"
                })

    return chunks


# --------------------- READ FILE ---------------------------
def read_file(file_path):
    file_path = str(file_path)
    ext = os.path.splitext(file_path)[1].lower()
    original_name = os.path.basename(file_path)

    if ext == ".docx":
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            pdf_path = tmp.name

        convert(file_path, pdf_path)
        chunks = read_pdf(pdf_path, original_name)
        os.unlink(pdf_path)
        return chunks

    elif ext == ".pptx":
        return read_pptx(file_path)

    elif ext in [".xlsx", ".xls"]:
        return read_excel(file_path)

    else:
        return read_pdf(file_path, original_name)


# --------------------- READ PDF TEXT + OCR IMAGES ---------------------------
def read_pdf(pdf_path, original_name):
    reader = pypdf.PdfReader(pdf_path)
    pages = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        text = text.strip()
        if not text:
            continue

        # lightweight heading detection: first short line as section title
        lines = text.split("\n")
        if len(lines) > 1:
            first = lines[0].strip()
            if 3 <= len(first.split()) <= 10:
                rest = "\n".join(lines[1:])
                text = f"Section title: {first}. " + rest

        pages.append({
            "text": text,
            "page": i + 1,
            "document_name": original_name,
            "type": "text"
        })

    image_chunks = extract_images_text_from_pdf(pdf_path, original_name)

    return pages + image_chunks


# --------------------- OCR IMAGES FROM PDF ---------------------------
def extract_images_text_from_pdf(pdf_path, original_name):
    doc = fitz.open(pdf_path)
    image_chunks = []

    for page_number in range(len(doc)):
        page = doc[page_number]
        image_list = page.get_images(full=True)

        for img_index, img in enumerate(image_list, start=1):
            xref = img[0]

            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image = Image.open(io.BytesIO(image_bytes))

                preprocessed_image = preprocess_image_for_ocr(image)

                try:
                    ocr_text = ocr_engine.extract_text(preprocessed_image)
                except Exception as e:
                    print(f"OCR failed: {e}")
                    ocr_text = ""

                ocr_text = clean_ocr_text(ocr_text)
                ocr_text = clean_ocr_text(ocr_text)
                
                # Direct OCR text usage
                combined_text = ("[Image Text] " + ocr_text) if ocr_text else ""

                if len(combined_text) > 10:
                    image_chunks.append({
                        "text": combined_text,
                        "page": page_number + 1,
                        "document_name": original_name,
                        "type": "image",
                        "image_index": img_index
                    })

            except Exception as e:
                print(f"Error processing image {img_index} on page {page_number + 1}: {e}")

    doc.close()
    return image_chunks
