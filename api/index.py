from __future__ import annotations

import tempfile
from pathlib import Path
import sys

from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse, Response

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generate_poster_from_excel import create_poster
from poster_tools import download_google_sheet_xlsx


app = FastAPI(title="Luxury Poster Generator")


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/index.html", status_code=307)


@app.get("/health")
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/generate")
@app.post("/api/generate")
async def generate(sheet_url: str = Form(...), template: str = Form("classic")) -> Response:
    if "docs.google.com/spreadsheets" not in sheet_url:
        raise HTTPException(status_code=400, detail="Please provide a valid Google Sheet URL.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        excel_path = tmp_path / "inventory.xlsx"
        poster_path = tmp_path / "poster.jpg"

        try:
            download_google_sheet_xlsx(sheet_url, excel_path)
            create_poster(excel_path, poster_path, template=template)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Poster generation failed: {exc}") from exc

        return Response(content=poster_path.read_bytes(), media_type="image/jpeg")


@app.exception_handler(HTTPException)
def handle_http_exception(_, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
