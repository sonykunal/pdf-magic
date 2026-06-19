# PDF Workshop

A PDF web tool built with Next.js on the frontend and FastAPI on the backend.

The frontend is a polished upload and control surface. All file modification runs in the Python API, including image-to-PDF, merge, split, rotate, watermark, and PDF-to-DOCX. This keeps document processing in one backend layer where libraries such as PyMuPDF, `pdf2docx`, and `python-docx` can handle structure and layout more reliably.

## Features

- Convert images to one PDF through the backend.
- Merge multiple PDFs through the backend.
- Split a PDF by page range through the backend.
- Rotate PDF pages through the backend.
- Add a text watermark through the backend.
- Convert PDF to DOCX through the Python backend.

## Project Layout

```text
apps/web/       Next.js frontend
backend/        FastAPI backend
codex.json      Experimental service entrypoints
```

## Run Locally

Install frontend dependencies:

```bash
npm install
```

Install backend dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
```

Start the API:

```bash
npm run dev:api
```

Start the web app in another terminal:

```bash
npm run dev:web
```

Open `http://localhost:3000`.

The Next.js app rewrites `/server/*` to `http://127.0.0.1:8000/server/*` during local development.
