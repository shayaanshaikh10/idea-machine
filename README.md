# Idea Machine

Idea Machine is a lightweight web app for an AI film and music studio. Enter a song or film topic, pick your content type and tone, and get 5 YouTube title ideas, 1 ready-to-paste description, and 10–15 hashtags in seconds.

> **[Screenshot Placeholder]**
> _Add a screenshot of the running Streamlit app here (for example: `![Idea Machine Screenshot](docs/screenshot.png)`)._

## Features

- **Fast metadata pack**: Generates 5 YouTube titles (under 70 characters), 1 ready-to-paste description with a strong 2-line hook, and 10–15 broad + niche hashtags.
- **Content types**: Supports **Song**, **Short film**, and **Music video**.
- **Tone presets**: Switch between **Cinematic**, **Chill**, **Hype**, **Mysterious**, and **Emotional**.
- **Studio profile sidebar**: Save your studio name, YouTube/Spotify/Instagram links, and default credits so they automatically append to every description.
- **Regenerate titles only**: Refresh just the 5 titles without losing or regenerating your description and hashtags.
- **One-click copy**: Every output section renders in a copyable `st.code` block.
- **Structured JSON + retry**: Requests structured JSON from Gemini and retries once automatically if formatting breaks.
- **Session history**: Keeps your last 5 generations in `st.session_state` so you can revisit or reload them anytime.
- **Friendly error handling**: Clear messages for missing API keys, empty topics, rate limits, or API issues (no raw tracebacks).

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
   GEMINI_MODEL=gemini-2.5-flash
   ```

5. **Start the app**

   ```bash
   streamlit run app.py
   ```

## How to get a free Gemini API key

1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Sign in with your Google account.
3. Click **Get API key** → **Create API key**.
4. Copy the generated key and paste it into your local `.env` file (never commit `.env` to GitHub).

## How to deploy on Streamlit Community Cloud

1. Push this project to a public (or private) GitHub repository. Make sure `.env` is ignored by `.gitignore`.
2. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app** → select your repository, branch (`main`), and main file path (`app.py`).
4. Open **Advanced settings** → **Secrets** and add:

   ```toml
   GEMINI_API_KEY = "your_real_gemini_api_key"
   GEMINI_MODEL = "gemini-2.5-flash"
   ```

5. Click **Deploy**. Streamlit Community Cloud will install `requirements.txt` and launch the app.

## How I built it

- **Tools used**: Python 3.10+, [Streamlit](https://streamlit.io/) for the UI, the official [`google-genai`](https://pypi.org/project/google-genai/) SDK (`gemini-2.5-flash` default), `pydantic` (included with the SDK) for JSON schema validation, and `python-dotenv` for local environment variables.
- **Approach**: I split the project into two focused files so the code stays easy to read and maintain:
  - `generator.py` handles the YouTube strategist system prompt, Gemini API calls, structured JSON validation with a 1-retry fallback, studio footer formatting, and friendly `IdeaGeneratorError` messages.
  - `app.py` handles the Streamlit interface, sidebar studio profile, copyable `st.code` output blocks, title-only regeneration, and `st.session_state` history for the last 5 generations.

## What I'd add next

- **Thumbnail text ideas**: Generate 3–5 short, high-contrast 2–4 word thumbnail hook phrases.
- **Multi-platform output**: Adapt captions and hashtags for Instagram Reels, TikTok, and YouTube Shorts in one click.
- **Export to `.txt` / Markdown**: Download the full release pack as a single text file for upload checklists.
- **A/B title scoring**: Ask Gemini to score each title for curiosity, clarity, and searchability with quick improvement tips.
- **Saved studio presets**: Persist the sidebar studio profile to a local JSON file or browser storage across sessions.
