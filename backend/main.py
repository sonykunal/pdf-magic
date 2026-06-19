from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import fitz
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

app = FastAPI(
    title="PDF Workshop API",
    description="Python-powered file processing for PDF and image conversion.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PDF_MEDIA_TYPE = "application/pdf"
DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


@app.get("/server/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def cleanup(paths: list[Path]) -> None:
    for path in paths:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.exists():
            path.unlink(missing_ok=True)


def require_pdf(file: UploadFile) -> None:
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")


def require_image(file: UploadFile) -> None:
    filename = file.filename or ""
    if Path(filename).suffix.lower() not in IMAGE_SUFFIXES:
        raise HTTPException(status_code=400, detail="Please upload JPG or PNG images.")


async def save_upload(file: UploadFile, destination: Path) -> Path:
    with destination.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            output.write(chunk)
    return destination


def file_response(
    background_tasks: BackgroundTasks,
    output_path: Path,
    filename: str,
    media_type: str = PDF_MEDIA_TYPE,
    cleanup_paths: list[Path] | None = None,
) -> FileResponse:
    if not output_path.exists() or output_path.stat().st_size == 0:
        raise HTTPException(status_code=500, detail="Processing produced an empty file.")

    background_tasks.add_task(cleanup, cleanup_paths or [output_path.parent])
    return FileResponse(output_path, media_type=media_type, filename=filename)


@app.post("/server/convert/images-to-pdf")
async def images_to_pdf(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
) -> FileResponse:
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one image.")

    workdir = Path(tempfile.mkdtemp(prefix="pdf-magic-images-"))
    output_path = workdir / "images.pdf"

    try:
        output = fitz.open()
        for index, file in enumerate(files):
            require_image(file)
            input_path = workdir / f"image-{index}{Path(file.filename or '.jpg').suffix.lower()}"
            await save_upload(file, input_path)

            image_doc = fitz.open(input_path)
            try:
                pdf_bytes = image_doc.convert_to_pdf()
            finally:
                image_doc.close()

            image_pdf = fitz.open("pdf", pdf_bytes)
            try:
                output.insert_pdf(image_pdf)
            finally:
                image_pdf.close()

        output.save(output_path)
        output.close()
        return file_response(background_tasks, output_path, "images.pdf", cleanup_paths=[workdir])
    except HTTPException:
        cleanup([workdir])
        raise
    except Exception as exc:
        cleanup([workdir])
        raise HTTPException(status_code=500, detail=f"Image conversion failed: {exc}") from exc


@app.post("/server/convert/merge")
async def merge_pdfs(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
) -> FileResponse:
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="Upload at least two PDF files.")

    workdir = Path(tempfile.mkdtemp(prefix="pdf-magic-merge-"))
    output_path = workdir / "merged.pdf"

    try:
        output = fitz.open()
        for index, file in enumerate(files):
            require_pdf(file)
            input_path = workdir / f"input-{index}.pdf"
            await save_upload(file, input_path)

            source = fitz.open(input_path)
            try:
                output.insert_pdf(source)
            finally:
                source.close()

        output.save(output_path)
        output.close()
        return file_response(background_tasks, output_path, "merged.pdf", cleanup_paths=[workdir])
    except HTTPException:
        cleanup([workdir])
        raise
    except Exception as exc:
        cleanup([workdir])
        raise HTTPException(status_code=500, detail=f"Merge failed: {exc}") from exc


@app.post("/server/convert/split")
async def split_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    start: int = Form(...),
    end: int = Form(...),
) -> FileResponse:
    require_pdf(file)

    workdir = Path(tempfile.mkdtemp(prefix="pdf-magic-split-"))
    input_path = workdir / "input.pdf"
    output_path = workdir / f"pages-{start}-{end}.pdf"

    try:
        await save_upload(file, input_path)
        source = fitz.open(input_path)
        page_count = source.page_count

        if start < 1 or end < start or end > page_count:
            raise HTTPException(status_code=400, detail=f"Enter a page range between 1 and {page_count}.")

        output = fitz.open()
        output.insert_pdf(source, from_page=start - 1, to_page=end - 1)
        output.save(output_path)
        output.close()
        source.close()
        return file_response(background_tasks, output_path, output_path.name, cleanup_paths=[workdir])
    except HTTPException:
        cleanup([workdir])
        raise
    except Exception as exc:
        cleanup([workdir])
        raise HTTPException(status_code=500, detail=f"Split failed: {exc}") from exc


@app.post("/server/convert/rotate")
async def rotate_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    angle: int = Form(...),
) -> FileResponse:
    require_pdf(file)
    if angle not in {90, 180, 270}:
        raise HTTPException(status_code=400, detail="Rotation must be 90, 180, or 270 degrees.")

    workdir = Path(tempfile.mkdtemp(prefix="pdf-magic-rotate-"))
    input_path = workdir / "input.pdf"
    output_path = workdir / "rotated.pdf"

    try:
        await save_upload(file, input_path)
        document = fitz.open(input_path)
        for page in document:
            page.set_rotation((page.rotation + angle) % 360)
        document.save(output_path)
        document.close()
        return file_response(background_tasks, output_path, "rotated.pdf", cleanup_paths=[workdir])
    except HTTPException:
        cleanup([workdir])
        raise
    except Exception as exc:
        cleanup([workdir])
        raise HTTPException(status_code=500, detail=f"Rotation failed: {exc}") from exc


@app.post("/server/convert/watermark")
async def watermark_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    text: str = Form(...),
) -> FileResponse:
    require_pdf(file)
    watermark = text.strip()
    if not watermark:
        raise HTTPException(status_code=400, detail="Enter watermark text.")

    workdir = Path(tempfile.mkdtemp(prefix="pdf-magic-watermark-"))
    input_path = workdir / "input.pdf"
    output_path = workdir / "watermarked.pdf"

    try:
        await save_upload(file, input_path)
        document = fitz.open(input_path)
        for page in document:
            rect = page.rect
            font_size = max(26, min(rect.width, rect.height) / 11)
            target = fitz.Rect(rect.x0 + 36, rect.y0 + rect.height * 0.42, rect.x1 - 36, rect.y1)
            page.insert_textbox(
                target,
                watermark,
                fontsize=font_size,
                fontname="helv",
                align=fitz.TEXT_ALIGN_CENTER,
                color=(0.86, 0.08, 0.18),
                fill_opacity=0.2,
                overlay=True,
            )
        document.save(output_path)
        document.close()
        return file_response(background_tasks, output_path, "watermarked.pdf", cleanup_paths=[workdir])
    except HTTPException:
        cleanup([workdir])
        raise
    except Exception as exc:
        cleanup([workdir])
        raise HTTPException(status_code=500, detail=f"Watermark failed: {exc}") from exc


@app.post("/server/convert/pdf-to-docx")
async def pdf_to_docx(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> FileResponse:
    require_pdf(file)

    try:
        from pdf2docx import Converter
    except ImportError as exc:
        raise HTTPException(
            status_code=501,
            detail="PDF to DOCX conversion requires pdf2docx. Run: pip install -r backend/requirements.txt",
        ) from exc

    workdir = Path(tempfile.mkdtemp(prefix="pdf-magic-docx-"))
    input_path = workdir / "input.pdf"
    output_path = workdir / f"{Path(file.filename or 'converted').stem}.docx"

    try:
        await save_upload(file, input_path)

        converter = Converter(str(input_path))
        try:
            converter.convert(str(output_path), start=0, end=None)
        finally:
            converter.close()

        return file_response(
            background_tasks,
            output_path,
            output_path.name,
            media_type=DOCX_MEDIA_TYPE,
            cleanup_paths=[workdir],
        )
    except HTTPException:
        cleanup([workdir])
        raise
    except Exception as exc:
        cleanup([workdir])
        raise HTTPException(status_code=500, detail=f"Conversion failed: {exc}") from exc
