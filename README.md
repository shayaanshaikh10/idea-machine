# Idea Machine

Idea Machine is a lightweight web app for an AI film and music studio. Enter a song or film topic, pick your content type and tone, and get 5 YouTube title ideas, 1 ready-to-paste description, and 10–15 hashtags in a minimal Apple-inspired light-mode UI.

> **[Screenshot Placeholder]**
> _Add a screenshot of the running web app here (for example: `![Idea Machine Screenshot](docs/screenshot.png)`)._

## Features

- **Minimal Apple-inspired light UI**: Clean off-white canvas (`#F5F5F7`), crisp elevated cards, frosted top bar, and system San Francisco typography—no frontend build step required.
- **Fast metadata pack**: Generates 5 YouTube titles (with character-count badges, target < 70 chars), 1 ready-to-paste description with a strong 2-line hook, and 10–15 broad + niche hashtags.
- **Content types**: Supports **Song**, **Short film**, and **Music video**.
- **Tone presets**: Segmented control for **Cinematic**, **Chill**, **Hype**, **Mysterious**, and **Emotional**.
- **Studio profile drawer**: Save your studio name, YouTube/Spotify/Instagram links, and default credits in your browser (`localStorage`) so they automatically append to every description.
- **Regenerate titles only**: Refresh just the 5 titles without regenerating your description or hashtags.
- **One-click copy**: Dedicated Copy buttons for Titles, Description, and Hashtags.
- **Structured JSON + retry**: Requests structured JSON from Gemini and retries once automatically if formatting breaks.
- **Session history**: Keeps your last 5 generations in `sessionStorage` so you can revisit or reload them anytime.
- **Friendly error handling**: Clear inline alerts for missing API keys, empty topics, rate limits, or API issues (no raw tracebacks).

## Project structure

```text
idea-machine/
  app.py              # FastAPI server and API endpoints
  generator.py        # Gemini prompts, API calls, JSON parsing + retry
  static/
    index.html        # Minimal semantic HTML5 UI
    style.css         # Apple-inspired light-mode styling
    app.js            # Vanilla JS fetch, clipboard, studio profile & history
  requirements.txt
  .env.example
  .gitignore
  README.md
```

## How to run locally

1. **Clone the repository**

   ```bash
   git clone https://github.com/YOUR_USERNAME/idea-machine.git
   cd idea-machine
   ```

2. **Create and activate a virtual environment**

   On Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   On macOS / Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Add your `.env` file**

   Copy `.env.example` to `.env` and replace `your_key_here` with your real Gemini API key:

   ```bash
   cp .env.example .env
   ```

   Inside `.env`:
   ```env
   GEMINI_API_KEY=your_key_here
   GEMINI_MODEL=gemini-3.5-flash
   ```

5. **Start the app**

   ```bash
   uvicorn app:app --reload
   ```
   *(Or run `python app.py` directly, then open `http://127.0.0.1:8000` in your browser.)*

## How to get a free Gemini API key

1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Sign in with your Google account.
3. Click **Get API key** → **Create API key**.
4. Copy the generated key and paste it into your local `.env` file (never commit `.env` to GitHub).

## How to deploy

Because Idea Machine is a standard FastAPI app with static files, you can deploy it on any Python host such as **Render**, **Railway**, or **Fly.io**:

1. Push this project to a GitHub repository (make sure `.env` is ignored by `.gitignore`).
2. Create a new Web Service connected to your repo.
3. Set the build command to:
   ```bash
   pip install -r requirements.txt
   ```
4. Set the start command to:
   ```bash
   uvicorn app:app --host 0.0.0.0 --port $PORT
   ```
5. Add `GEMINI_API_KEY` (and optionally `GEMINI_MODEL=gemini-3.5-flash`) in your host's Environment Variables settings.

## How I built it

- **Tools used**: Python 3.10+, [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/), vanilla HTML/CSS/JavaScript, the official [`google-genai`](https://pypi.org/project/google-genai/) SDK (`gemini-3.5-flash` default), `pydantic` for JSON schema validation, and `python-dotenv`.
- **Approach**: I kept the backend AI logic cleanly isolated inside `generator.py`, exposed lightweight JSON endpoints in `app.py`, and built a distraction-free light-mode interface in `static/` inspired by Apple design principles—subtle surface contrast, system typography, segmented controls, and zero frontend build tooling.

## What I'd add next

- **Thumbnail text ideas**: Generate 3–5 short, high-contrast 2–4 word thumbnail hook phrases.
- **Multi-platform output**: Adapt captions and hashtags for Instagram Reels, TikTok, and YouTube Shorts in one click.
- **Export to `.txt` / Markdown**: Download the full release pack as a single text file for upload checklists.
- **A/B title scoring**: Ask Gemini to score each title for curiosity, clarity, and searchability with quick improvement tips.
- **Keyboard shortcuts & click-to-copy per title**: Click any individual title row to copy just that title.
