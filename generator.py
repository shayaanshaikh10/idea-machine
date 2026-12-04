"""Gemini AI logic for Idea Machine.

This module keeps all AI prompt building, API calls, and JSON parsing separate
from the Streamlit UI so each file stays easy to read and test.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

# Load environment variables from a local .env file (if one exists).
load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash"
CONTENT_TYPES = ["Song", "Short film", "Music video"]
TONE_PRESETS = ["Cinematic", "Chill", "Hype", "Mysterious", "Emotional"]

# Detailed system prompt that tells Gemini how to act as a YouTube strategist.
SYSTEM_PROMPT = """You are an expert YouTube strategist for an AI film and music studio.
Your job is to create practical, ready-to-upload YouTube metadata that attracts genuine viewers without clickbait.

Follow these rules strictly:
1. Titles:
   - Return exactly 5 title ideas.
   - Keep EVERY title strictly under 70 characters.
   - Vary the style across the 5 titles (for example: curiosity, emotional, descriptive, keyword-rich, and atmospheric).
   - No clickbait lies and no ALL CAPS spam.

2. Description:
   - Start with 2 strong opening hook lines (these are the lines viewers see before clicking "Show more").
   - Follow with one blank line, then a short story/context paragraph (2 to 4 sentences) that matches the requested tone and content type.
   - Do NOT invent fake URLs or fake credits. Studio links and credits are appended separately.

3. Hashtags:
   - Return an array of 10 to 15 SEPARATE hashtag strings (aim for 12). Never return fewer than 10 hashtags.
   - Mix broad discovery tags (like #AIMusic or #ShortFilm) with specific niche tags.
   - Every hashtag must start with # and contain NO spaces.

4. Output format:
   - Return valid JSON matching the requested schema only.
"""


class IdeaGeneratorError(Exception):
    """Friendly, user-facing error raised when generation cannot complete."""


class _IdeaSchema(BaseModel):
    """Expected JSON structure for a full YouTube idea pack."""

    titles: list[str] = Field(description="5 YouTube title ideas, each under 70 characters.")
    description: str = Field(
        description="YouTube description body: 2 strong opening lines + short context paragraph."
    )
    hashtags: list[str] = Field(description="10 to 15 hashtags starting with # and without spaces.")


class _TitlesSchema(BaseModel):
    """Expected JSON structure when regenerating only the titles."""

    titles: list[str] = Field(description="5 fresh YouTube title ideas, each under 70 characters.")


@dataclass
class StudioProfile:
    """Optional studio branding details configured in the sidebar."""

    studio_name: str = ""
    youtube_url: str = ""
    spotify_url: str = ""
    instagram_url: str = ""
    default_credits: str = ""


def get_api_key(override_key: str | None = None) -> str:
    """Return the Gemini API key from an explicit value or GEMINI_API_KEY env var."""
    api_key = (override_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise IdeaGeneratorError(
            "Missing GEMINI_API_KEY. Add it to your `.env` file locally, "
            "or set it in Streamlit Secrets when deployed."
        )
    return api_key


def get_model_name(override_model: str | None = None) -> str:
    """Return the Gemini model name from GEMINI_MODEL env var or the fast default."""
    model = (override_model or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL).strip()
    return model or DEFAULT_MODEL


def format_studio_footer(studio: StudioProfile | None) -> str:
    """Format studio links and credits, or return a clean placeholder if empty."""
    if studio is None:
        return (
            "---\n"
            "Studio: [Your Studio Name]\n"
            "YouTube: [Your YouTube Link] | Spotify: [Your Spotify Link] | Instagram: [Your Instagram Link]\n"
            "Credits: [Your Studio Credits]"
        )

    lines: list[str] = []
    if studio.studio_name.strip():
        lines.append(f"Created by {studio.studio_name.strip()}")

    link_parts: list[str] = []
    if studio.youtube_url.strip():
        link_parts.append(f"YouTube: {studio.youtube_url.strip()}")
    if studio.spotify_url.strip():
        link_parts.append(f"Spotify: {studio.spotify_url.strip()}")
    if studio.instagram_url.strip():
        link_parts.append(f"Instagram: {studio.instagram_url.strip()}")

    if link_parts:
        lines.append("\n".join(link_parts))

    if studio.default_credits.strip():
        lines.append(f"Credits:\n{studio.default_credits.strip()}")

    # If the user left every sidebar field blank, include a clear placeholder.
    if not lines:
        return (
            "---\n"
            "Studio: [Your Studio Name]\n"
            "YouTube: [Your YouTube Link] | Spotify: [Your Spotify Link] | Instagram: [Your Instagram Link]\n"
            "Credits: [Your Studio Credits]"
        )

    return "---\n" + "\n\n".join(lines)


def build_full_description(base_description: str, studio: StudioProfile | None = None) -> str:
    """Combine the generated description body with the studio links/credits footer."""
    body = base_description.strip()
    footer = format_studio_footer(studio)
    return f"{body}\n\n{footer}"


def _clean_titles(raw_titles: list[str]) -> list[str]:
    """Strip whitespace and remove empty title entries."""
    cleaned = [title.strip() for title in raw_titles if title and title.strip()]
    return cleaned[:5]


def _clean_hashtags(raw_hashtags: list[str]) -> list[str]:
    """Split grouped tags if needed, ensure # prefix, and remove duplicates/spaces."""
    cleaned: list[str] = []
    seen: set[str] = set()

    for raw_item in raw_hashtags:
        # Split on whitespace or commas in case multiple tags were put in one string.
        for part in re.split(r"[\s,]+", (raw_item or "").strip()):
            normalized = part.strip()
            if not normalized:
                continue
            if not normalized.startswith("#"):
                normalized = f"#{normalized}"
            if len(normalized) <= 1:
                continue
            lower_tag = normalized.lower()
            if lower_tag not in seen:
                seen.add(lower_tag)
                cleaned.append(normalized)

    return cleaned[:15]


def _call_gemini_json(
    prompt: str,
    schema: type[BaseModel],
    api_key: str,
    model_name: str,
    validator: Callable[[BaseModel], None] | None = None,
) -> BaseModel:
    """Call Gemini asking for structured JSON, retrying once if parsing/validation fails."""
    client = genai.Client(api_key=api_key)

    last_parse_error: Exception | None = None
    # Disable thinking tokens on Flash models so studio generations return in ~2-3s.
    thinking_config = (
        types.ThinkingConfig(thinking_budget=0)
        if "flash" in model_name.lower()
        else None
    )

    # Try at most twice: initial request + 1 retry if JSON parsing or content rules fail.
    for _attempt in range(2):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.8,
                    thinking_config=thinking_config,
                ),
            )
        except genai_errors.APIError as err:
            raise IdeaGeneratorError(_friendly_api_error(err)) from err
        except Exception as err:
            raise IdeaGeneratorError(
                "Could not reach the Gemini API. Please check your internet connection and try again."
            ) from err

        raw_text = (response.text or "").strip()
        if not raw_text:
            last_parse_error = ValueError("Empty response from Gemini.")
            continue

        try:
            data = json.loads(raw_text)
            parsed = schema.model_validate(data)
            if validator is not None:
                validator(parsed)
            return parsed
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as err:
            last_parse_error = err
            continue

    raise IdeaGeneratorError(
        "Gemini returned an unexpected or incomplete format twice in a row. Please click Generate again."
    ) from last_parse_error


def _friendly_api_error(err: genai_errors.APIError) -> str:
    """Translate Gemini API status codes into helpful, non-technical messages."""
    code = getattr(err, "code", None)
    if code in (401, 403):
        return (
            "Your Gemini API key was rejected or lacks permission. "
            "Double-check `GEMINI_API_KEY` in your `.env` or Streamlit Secrets."
        )
    if code == 429:
        return "Gemini rate limit or quota reached. Wait a few seconds and try again."
    if code == 404:
        return (
            "The configured Gemini model was not found or is retired. "
            "Check `GEMINI_MODEL` or reset it to `gemini-3.5-flash`."
        )
    if code in (503, 504):
        return (
            "The Gemini model is temporarily busy or took too long to respond. "
            "Please try again in a moment."
        )
    if code == 400:
        return "Gemini rejected the request. Try rephrasing your topic or checking your settings."
    return f"Gemini API error (status {code}). Please try again in a moment."


def _validate_inputs(topic: str, content_type: str, tone: str) -> tuple[str, str, str]:
    """Check user inputs before calling the API."""
    clean_topic = topic.strip()
    if not clean_topic:
        raise IdeaGeneratorError("Please enter a song or film topic before generating.")

    clean_type = content_type if content_type in CONTENT_TYPES else CONTENT_TYPES[0]
    clean_tone = tone if tone in TONE_PRESETS else TONE_PRESETS[0]
    return clean_topic, clean_type, clean_tone


def generate_idea_pack(
    topic: str,
    content_type: str,
    tone: str = "Cinematic",
    studio: StudioProfile | None = None,
    api_key: str | None = None,
    model_name: str | None = None,
) -> dict[str, object]:
    """Generate 5 titles, 1 ready-to-paste description, and 10-15 hashtags."""
    clean_topic, clean_type, clean_tone = _validate_inputs(topic, content_type, tone)
    resolved_key = get_api_key(api_key)
    resolved_model = get_model_name(model_name)

    user_prompt = (
        f"Content type: {clean_type}\n"
        f"Tone preset: {clean_tone}\n"
        f"Topic / creative brief: {clean_topic}\n\n"
        "Generate:\n"
        "- Exactly 5 varied YouTube titles (each strictly under 70 characters, matching the tone)\n"
        "- 1 YouTube description body (2 strong opening hook lines + 1 short story/context paragraph)\n"
        "- 12 hashtags (at least 10 and at most 15 separate items in the hashtags list, mix of broad and niche, no spaces, starting with #)"
    )

    def _validate_idea_pack(parsed_item: BaseModel) -> None:
        assert isinstance(parsed_item, _IdeaSchema)
        if len(_clean_titles(parsed_item.titles)) < 5:
            raise ValueError("Expected 5 titles.")
        if not parsed_item.description.strip():
            raise ValueError("Expected a non-empty description.")
        if len(_clean_hashtags(parsed_item.hashtags)) < 10:
            raise ValueError("Expected at least 10 hashtags.")

    parsed = _call_gemini_json(
        prompt=user_prompt,
        schema=_IdeaSchema,
        api_key=resolved_key,
        model_name=resolved_model,
        validator=_validate_idea_pack,
    )
    assert isinstance(parsed, _IdeaSchema)

    titles = _clean_titles(parsed.titles)
    hashtags = _clean_hashtags(parsed.hashtags)
    base_description = parsed.description.strip()

    if not titles or not base_description or not hashtags:
        raise IdeaGeneratorError(
            "Gemini returned incomplete results. Please try generating again."
        )

    return {
        "topic": clean_topic,
        "content_type": clean_type,
        "tone": clean_tone,
        "titles": titles,
        "base_description": base_description,
        "description": build_full_description(base_description, studio),
        "hashtags": hashtags,
    }


def regenerate_titles(
    topic: str,
    content_type: str,
    tone: str = "Cinematic",
    previous_titles: list[str] | None = None,
    api_key: str | None = None,
    model_name: str | None = None,
) -> list[str]:
    """Generate 5 fresh YouTube titles without regenerating description or hashtags."""
    clean_topic, clean_type, clean_tone = _validate_inputs(topic, content_type, tone)
    resolved_key = get_api_key(api_key)
    resolved_model = get_model_name(model_name)

    avoid_text = ""
    if previous_titles:
        joined = "\n".join(f"- {title}" for title in previous_titles)
        avoid_text = f"\nAvoid repeating these previous titles:\n{joined}\n"

    user_prompt = (
        f"Content type: {clean_type}\n"
        f"Tone preset: {clean_tone}\n"
        f"Topic / creative brief: {clean_topic}\n"
        f"{avoid_text}\n"
        "Generate 5 brand-new, varied YouTube titles (each strictly under 70 characters, "
        "no clickbait lies, no ALL CAPS spam)."
    )

    def _validate_titles(parsed_item: BaseModel) -> None:
        assert isinstance(parsed_item, _TitlesSchema)
        if len(_clean_titles(parsed_item.titles)) < 5:
            raise ValueError("Expected 5 titles.")

    parsed = _call_gemini_json(
        prompt=user_prompt,
        schema=_TitlesSchema,
        api_key=resolved_key,
        model_name=resolved_model,
        validator=_validate_titles,
    )
    assert isinstance(parsed, _TitlesSchema)

    titles = _clean_titles(parsed.titles)
    if not titles:
        raise IdeaGeneratorError("Could not generate new titles. Please try again.")
    return titles
