


import os
import tempfile
import shutil
from io import BytesIO
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser

from pypdf import PdfReader
from docx import Document
from PIL import Image, ImageOps
import pytesseract


# ==================================================
# 1. TESSERACT OCR SETTINGS
# ==================================================

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def is_tesseract_available():
    return (
        os.path.exists(TESSERACT_PATH)
        or shutil.which("tesseract") is not None
    )


# ==================================================
# 2. HTML TEXT EXTRACTOR
# ==================================================

class HTMLTextExtractor(HTMLParser):

    def __init__(self):
        super().__init__()
        self.text_parts = []

    def handle_data(self, data):
        cleaned = data.strip()

        if cleaned:
            self.text_parts.append(cleaned)

    def get_text(self):
        return "\n".join(self.text_parts)


# ==================================================
# 3. PREPARE PDF BYTES
# ==================================================

def prepare_pdf_bytes(file_bytes):

    if not file_bytes:
        return None, "The uploaded PDF is empty."

    # Find PDF signature, even if extra bytes occur before it.
    signature_position = file_bytes.find(b"%PDF")

    if signature_position == -1:
        return None, (
            "No PDF signature was found. "
            "The uploaded file may not be a valid PDF."
        )

    return file_bytes[signature_position:], None


# ==================================================
# 4. PDF EXTRACTION USING PYPDF
# ==================================================

def extract_pdf_pypdf(file_bytes):

    try:
        reader = PdfReader(
            BytesIO(file_bytes),
            strict=False
        )

        if reader.is_encrypted:

            try:
                result = reader.decrypt("")

                if not result:
                    return None, "This PDF is password-protected."

            except Exception:
                return None, "Unable to open the encrypted PDF."

        extracted_pages = []

        for page in reader.pages:

            try:
                page_text = page.extract_text()

                if page_text:
                    extracted_pages.append(page_text)

            except Exception:
                continue

        return "\n".join(extracted_pages).strip(), None

    except Exception as error:
        return None, str(error)


# ==================================================
# 5. PDF EXTRACTION USING PYMUPDF
# ==================================================

def extract_pdf_pymupdf(file_bytes):

    try:
        import fitz

        document = fitz.open(
            stream=file_bytes,
            filetype="pdf"
        )

        if document.is_encrypted:

            if not document.authenticate(""):
                document.close()
                return None, "This PDF is password-protected."

        extracted_pages = []

        for page in document:

            try:
                page_text = page.get_text("text")

                if page_text:
                    extracted_pages.append(page_text)

            except Exception:
                continue

        document.close()

        return "\n".join(extracted_pages).strip(), None

    except Exception as error:
        return None, str(error)


# ==================================================
# 6. OCR FOR SCANNED PDF FILES
# ==================================================

def extract_pdf_ocr(file_bytes):

    if not is_tesseract_available():
        return None, (
            "Scanned PDF detected, but Tesseract OCR is not installed. "
            "Install Tesseract to extract scanned PDF text."
        )

    try:
        import fitz

        document = fitz.open(
            stream=file_bytes,
            filetype="pdf"
        )

        if document.is_encrypted:

            if not document.authenticate(""):
                document.close()
                return None, "This PDF is password-protected."

        extracted_pages = []

        for page_number, page in enumerate(document):

            try:
                pixmap = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                image = Image.open(
                    BytesIO(pixmap.tobytes("png"))
                )

                image = ImageOps.grayscale(image)

                page_text = pytesseract.image_to_string(
                    image,
                    config="--psm 6"
                ).strip()

                if page_text:
                    extracted_pages.append(
                        f"Page {page_number + 1}\n{page_text}"
                    )

            except Exception:
                continue

        document.close()

        result = "\n\n".join(extracted_pages).strip()

        if result:
            return result, None

        return None, "OCR could not find readable text in this PDF."

    except Exception as error:
        return None, str(error)


# ==================================================
# 7. MAIN PDF READER
# ==================================================

def extract_pdf_text(file_bytes):

    prepared_bytes, preparation_error = prepare_pdf_bytes(
        file_bytes
    )

    if preparation_error:
        return (
            "Document extraction failed: "
            + preparation_error
        )

    errors = []

    # Attempt 1: pypdf
    text, error = extract_pdf_pypdf(prepared_bytes)

    if text and len(text.strip()) >= 10:
        return text

    if error:
        errors.append("pypdf: " + error)

    # Attempt 2: PyMuPDF
    text, error = extract_pdf_pymupdf(prepared_bytes)

    if text and len(text.strip()) >= 10:
        return text

    if error:
        errors.append("PyMuPDF: " + error)

    # Attempt 3: OCR for scanned PDFs
    text, error = extract_pdf_ocr(prepared_bytes)

    if text:
        return text

    if error:
        errors.append("OCR: " + error)

    return (
        "Document extraction failed: "
        "Unable to read this PDF using the available methods. "
        + " | ".join(errors)
    )


# ==================================================
# 8. READ DOCX
# ==================================================

def extract_docx_text(file_bytes):

    try:
        document = Document(BytesIO(file_bytes))

        extracted_text = []

        for paragraph in document.paragraphs:

            if paragraph.text.strip():
                extracted_text.append(paragraph.text)

        for table in document.tables:

            for row in table.rows:

                row_text = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if row_text:
                    extracted_text.append(
                        " | ".join(row_text)
                    )

        result = "\n".join(extracted_text).strip()

        if not result:
            return "No readable text found in the DOCX file."

        return result

    except Exception as error:
        return (
            "Document extraction failed: "
            f"Unable to read DOCX file. Details: {error}"
        )


# ==================================================
# 9. READ TXT
# ==================================================

def extract_txt_text(file_bytes):

    try:
        for encoding in (
            "utf-8",
            "utf-16",
            "cp1252",
            "latin-1"
        ):

            try:
                text = file_bytes.decode(encoding).strip()

                if text:
                    return text

            except UnicodeDecodeError:
                continue

        return "No readable text found in the TXT file."

    except Exception as error:
        return (
            "Document extraction failed: "
            f"Unable to read TXT file. Details: {error}"
        )


# ==================================================
# 10. READ IMAGES USING OCR
# ==================================================

def extract_image_text(file_bytes):

    try:
        if not is_tesseract_available():
            return (
                "Image OCR failed: Tesseract OCR is not installed "
                "or its installation path is incorrect."
            )

        image = Image.open(BytesIO(file_bytes))

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        extracted_text = pytesseract.image_to_string(
            image,
            config="--psm 6"
        ).strip()

        if not extracted_text:
            return "No readable text found in the image."

        return extracted_text

    except Exception as error:
        return f"Image OCR failed: {error}"


# ==================================================
# 11. READ EMAIL FILES (EML)
# ==================================================

def extract_eml_text(file_bytes):

    try:
        message = BytesParser(
            policy=policy.default
        ).parsebytes(file_bytes)

        extracted_parts = []

        headers = [
            ("From", message.get("From")),
            ("To", message.get("To")),
            ("Subject", message.get("Subject")),
            ("Date", message.get("Date"))
        ]

        for label, value in headers:

            if value:
                extracted_parts.append(
                    f"{label}: {value}"
                )

        plain_parts = []
        html_parts = []

        if message.is_multipart():

            for part in message.walk():

                if part.get_content_maintype() == "multipart":
                    continue

                try:
                    body = part.get_content()

                    if not body:
                        continue

                    if part.get_content_type() == "text/plain":
                        plain_parts.append(str(body))

                    elif part.get_content_type() == "text/html":
                        html_parts.append(str(body))

                except Exception:
                    continue

        else:

            try:
                body = message.get_content()

                if message.get_content_type() == "text/html":
                    html_parts.append(str(body))

                elif body:
                    plain_parts.append(str(body))

            except Exception:
                pass

        if plain_parts:
            extracted_parts.extend(plain_parts)

        elif html_parts:

            for html in html_parts:

                parser = HTMLTextExtractor()
                parser.feed(html)

                body = parser.get_text()

                if body:
                    extracted_parts.append(body)

        result = "\n".join(extracted_parts).strip()

        if not result:
            return "No readable text found in the email."

        return result

    except Exception as error:
        return (
            "Document extraction failed: "
            f"Unable to read email. Details: {error}"
        )


# ==================================================
# 12. READ MP4 VIDEO USING FRAME OCR
# ==================================================

def extract_video_text(file_bytes):

    temp_path = None
    capture = None

    try:
        if not is_tesseract_available():
            return (
                "Video extraction failed: Tesseract OCR is not installed."
            )

        try:
            import cv2

        except ImportError:
            return (
                "Video extraction failed: OpenCV is not installed. "
                "Run: pip install opencv-python-headless"
            )

        with tempfile.NamedTemporaryFile(
            suffix=".mp4",
            delete=False
        ) as temp_file:

            temp_file.write(file_bytes)
            temp_path = temp_file.name

        capture = cv2.VideoCapture(temp_path)

        if not capture.isOpened():
            return (
                "Video extraction failed: "
                "Unable to open this MP4 video."
            )

        fps = capture.get(cv2.CAP_PROP_FPS)

        if not fps or fps <= 0:
            fps = 25

        frame_interval = max(int(fps * 2), 1)

        frame_number = 0
        extracted_frames = []

        while True:

            success, frame = capture.read()

            if not success:
                break

            if frame_number % frame_interval == 0:

                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                image = Image.fromarray(rgb_frame)

                frame_text = pytesseract.image_to_string(
                    image
                ).strip()

                if frame_text:
                    extracted_frames.append(frame_text)

            frame_number += 1

        capture.release()
        capture = None

        result = "\n".join(extracted_frames).strip()

        if not result:
            return "No readable text found in the video."

        return result

    except Exception as error:
        return f"Video extraction failed: {error}"

    finally:

        if capture is not None:
            capture.release()

        if temp_path and os.path.exists(temp_path):

            try:
                os.remove(temp_path)

            except OSError:
                pass


# ==================================================
# 13. MAIN FILE EXTRACTION FUNCTION
# ==================================================

def extract_text(file):

    try:
        if hasattr(file, "seek"):
            file.seek(0)

        file_bytes = file.read()

        if not file_bytes:
            return (
                "Document extraction failed: "
                "Uploaded file is empty."
            )

        filename = getattr(file, "name", "")

        extension = os.path.splitext(filename)[1].lower()

        if extension == ".pdf":
            return extract_pdf_text(file_bytes)

        elif extension == ".docx":
            return extract_docx_text(file_bytes)

        elif extension == ".txt":
            return extract_txt_text(file_bytes)

        elif extension in (
            ".png",
            ".jpg",
            ".jpeg",
            ".webp"
        ):
            return extract_image_text(file_bytes)

        elif extension == ".eml":
            return extract_eml_text(file_bytes)

        elif extension == ".mp4":
            return extract_video_text(file_bytes)

        else:
            return "Unsupported file format."

    except Exception as error:
        return (
            "Document extraction failed: "
            f"Unable to process uploaded file. Details: {error}"
        )
