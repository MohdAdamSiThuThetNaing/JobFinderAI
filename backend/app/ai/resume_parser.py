from io import BytesIO
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_RESUME_BYTES = 5 * 1024 * 1024
MAX_RESUME_TEXT_CHARACTERS = 40_000
MAX_DOCX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024
MAX_RESUME_PDF_PAGES = 200
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


async def extract_resume_text(file: UploadFile) -> str:
    suffix = f".{(file.filename or '').rsplit('.', maxsplit=1)[-1].lower()}"
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Upload a PDF, DOCX, or TXT resume",
        )

    if file.size is not None and file.size > MAX_RESUME_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume must be 5 MB or smaller",
        )
    content = await file.read(MAX_RESUME_BYTES + 1)
    if len(content) > MAX_RESUME_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume must be 5 MB or smaller",
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The uploaded resume is empty",
        )

    try:
        if suffix == ".pdf":
            if not content.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF signature")
            reader = PdfReader(BytesIO(content))
            if len(reader.pages) > MAX_RESUME_PDF_PAGES:
                raise ValueError("PDF has too many pages")
            text = "\n".join(page.extract_text() or "" for page in reader.pages)[
                :MAX_RESUME_TEXT_CHARACTERS
            ]
        elif suffix == ".docx":
            if not content.startswith(b"PK"):
                raise ValueError("Invalid DOCX signature")
            with ZipFile(BytesIO(content)) as archive:
                entries = archive.infolist()
                if (
                    len(entries) > 1000
                    or sum(item.file_size for item in entries) > MAX_DOCX_UNCOMPRESSED_BYTES
                ):
                    raise ValueError("DOCX content is too large")
            document = Document(BytesIO(content))
            text = "\n".join(paragraph.text for paragraph in document.paragraphs)[
                :MAX_RESUME_TEXT_CHARACTERS
            ]
        else:
            text = content.decode("utf-8-sig")
            if "\x00" in text:
                raise ValueError("Invalid text file")
    except (
        BadZipFile,
        PackageNotFoundError,
        PdfReadError,
        OSError,
        EOFError,
        ValueError,
        UnicodeDecodeError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Could not read the uploaded resume",
        ) from error

    extracted = text.strip()
    if not extracted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No readable text was found in the resume",
        )
    return extracted[:MAX_RESUME_TEXT_CHARACTERS]
