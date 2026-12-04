"""FastAPI backend for Idea Machine.

Serves the Apple-inspired light-mode frontend from ./static and exposes clean
JSON API endpoints powered by generator.py.

Run locally with:
    uvicorn app:app --reload
or:
    python app.py
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from generator import (
    CONTENT_TYPES,
    TONE_PRESETS,
    IdeaGeneratorError,
    StudioProfile,
    build_full_description,
    generate_idea_pack,
    get_model_name,
    regenerate_titles,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Idea Machine")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class StudioInput(BaseModel):
    """Studio links and credits sent from the frontend."""

    studio_name: str = ""
    youtube_url: str = ""
    spotify_url: str = ""
    instagram_url: str = ""
    default_credits: str = ""


class GenerateRequest(BaseModel):
    """Request body for generating a full YouTube metadata pack."""

    topic: str = ""
    content_type: str = "Song"
    tone: str = "Cinematic"
    studio: StudioInput = Field(default_factory=StudioInput)


class RegenerateTitlesRequest(BaseModel):
    """Request body for refreshing only the 5 YouTube titles."""

    topic: str = ""
    content_type: str = "Song"
    tone: str = "Cinematic"
    previous_titles: list[str] = Field(default_factory=list)


class FormatDescriptionRequest(BaseModel):
    """Request body for re-attaching an updated studio footer to a description."""

    base_description: str = ""
    studio: StudioInput = Field(default_factory=StudioInput)


def _to_studio_profile(studio: StudioInput) -> StudioProfile:
    """Convert Pydantic request data into generator.StudioProfile."""
    return StudioProfile(
        studio_name=studio.studio_name,
        youtube_url=studio.youtube_url,
        spotify_url=studio.spotify_url,
        instagram_url=studio.instagram_url,
        default_credits=studio.default_credits,
    )


@app.get("/")
def read_index() -> FileResponse:
    """Serve the main single-page frontend."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/config")
def read_config() -> dict[str, object]:
    """Send UI options and non-secret configuration status to the frontend."""
    has_api_key = bool((os.getenv("GEMINI_API_KEY") or "").strip())
    return {
        "content_types": CONTENT_TYPES,
        "tone_presets": TONE_PRESETS,
        "has_api_key": has_api_key,
        "model": get_model_name(),
    }


@app.post("/api/generate")
def api_generate(payload: GenerateRequest) -> JSONResponse:
    """Generate 5 titles, 1 description, and 10-15 hashtags."""
    try:
        result = generate_idea_pack(
            topic=payload.topic,
            content_type=payload.content_type,
            tone=payload.tone,
            studio=_to_studio_profile(payload.studio),
        )
        return JSONResponse(status_code=200, content=result)
    except IdeaGeneratorError as err:
        return JSONResponse(status_code=400, content={"error": str(err)})
    except Exception:
        return JSONResponse(
            status_code=500,
            content={"error": "Something unexpected went wrong while generating. Please try again."},
        )


@app.post("/api/regenerate-titles")
def api_regenerate_titles(payload: RegenerateTitlesRequest) -> JSONResponse:
    """Generate 5 fresh titles without regenerating description or hashtags."""
    try:
        titles = regenerate_titles(
            topic=payload.topic,
            content_type=payload.content_type,
            tone=payload.tone,
            previous_titles=payload.previous_titles,
        )
        return JSONResponse(status_code=200, content={"titles": titles})
    except IdeaGeneratorError as err:
        return JSONResponse(status_code=400, content={"error": str(err)})
    except Exception:
        return JSONResponse(
            status_code=500,
            content={"error": "Could not regenerate titles right now. Please try again."},
        )


@app.post("/api/format-description")
def api_format_description(payload: FormatDescriptionRequest) -> dict[str, str]:
    """Recompute the full description when the user updates their studio profile."""
    description = build_full_description(
        payload.base_description,
        _to_studio_profile(payload.studio),
    )
    return {"description": description}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
