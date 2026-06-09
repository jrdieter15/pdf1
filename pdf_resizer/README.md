# PDF Resizer

A FastAPI backend for resizing PDFs to target page sizes with optional preview and compression support.

## Features
- Resize PDF pages to standard presets or custom dimensions in millimeters.
- Preserve vector content using PyMuPDF page insertion.
- Optional content compression via pikepdf.
- Low-resolution PNG preview generation for the first page.
- Simple CLI for local resizing.

## Install

```bash
poetry install
```

## Run

```bash
uvicorn app.main:app --reload
```

or

```bash
python -m app
```

## Frontend

A SvelteKit frontend is available in the `frontend/` folder. To start the frontend independently:

```bash
cd frontend
npm install
npm run dev
```

The frontend proxies requests to a backend running at `http://127.0.0.1:8000` by default.

## API

### Resize PDF

`POST /resize`

Form fields:
- `file`: one or more PDF/document/image file uploads
- `size`: optional standard page size preset (`A3`, `A4`, `A5`, `A6`, `Letter`, `Legal`, `Tabloid`, `6x9`, `5x8`, `4x6`)
- `orientation`: `portrait` or `landscape` when using a `size` preset
- `width_mm`: width in millimeters (default: 210). Used when `size` is not provided.
- `height_mm`: height in millimeters (default: 297). Used when `size` is not provided.
- `mode`: `fit`, `fill`, or `stretch` (default: `fit`)
- `margin_mm`: output page margin in millimeters
- `dpi`: internal scale DPI (default: 300)
- `compress`: optional boolean to compress output PDF streams
- `per_page_overrides`: optional JSON object for individual page settings

### Merge PDFs

`POST /merge`

Form fields:
- `files`: multiple PDF or convertible upload files

### Share temporary output

`POST /share`

Form fields:
- `file`: PDF/document/image file upload
- `ttl_seconds`: optional link TTL in seconds (default: 86400)

`GET /share/{token}`

Returns the shared PDF if it has not expired.

`POST /share-result`

Form fields:
- `file`: one or more upload files
- `ttl_seconds`: optional link TTL in seconds
- same resize fields as `/resize`

### Preview PDF

`POST /preview`

Form fields:
- `file`: PDF file upload
- `dpi`: preview rasterization DPI (default: 150)
- `page_number`: zero-based page index to preview (default: 0)

## CLI

```bash
poetry run pdfresizer input.pdf output.pdf --size A4 --orientation landscape --mode fit --margin-mm 10
```

You can also pass `--width-mm` and `--height-mm` directly.
