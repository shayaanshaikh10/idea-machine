"""Idea Machine — Streamlit UI for generating YouTube metadata.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import os

import streamlit as st

from generator import (
    CONTENT_TYPES,
    TONE_PRESETS,
    IdeaGeneratorError,
    StudioProfile,
    build_full_description,
    generate_idea_pack,
    regenerate_titles,
)


def get_config_value(key: str) -> str | None:
    """Read a config value from environment variables first, then Streamlit secrets."""
    env_value = os.getenv(key)
    if env_value and env_value.strip():
        return env_value.strip()

    try:
        secret_value = st.secrets.get(key)
        if secret_value is not None and str(secret_value).strip():
            return str(secret_value).strip()
    except Exception:
        # Local runs without .streamlit/secrets.toml raise when accessing st.secrets.
        return None

    return None


def load_history_item(item: dict[str, object]) -> None:
    """Load a saved generation from session history into the active view."""
    st.session_state["current_result"] = dict(item)


st.set_page_config(
    page_title="Idea Machine — YouTube Studio Assistant",
    page_icon=":material/movie_creation:",
    layout="centered",
)

# Initialize per-user session state in one clear place.
st.session_state.setdefault("current_result", None)
st.session_state.setdefault("history", [])

api_key = get_config_value("GEMINI_API_KEY")
model_name = get_config_value("GEMINI_MODEL")

# --- Sidebar: Studio Profile ---
with st.sidebar:
    st.header("Studio profile")
    st.caption("Added automatically to the bottom of every generated description.")

    studio_name = st.text_input(
        "Studio name",
        placeholder="e.g. Moonshot AI Studio",
        key="studio_name",
    )
    youtube_url = st.text_input(
        "YouTube link",
        placeholder="https://youtube.com/@yourstudio",
        key="youtube_url",
    )
    spotify_url = st.text_input(
        "Spotify link",
        placeholder="https://open.spotify.com/artist/...",
        key="spotify_url",
    )
    instagram_url = st.text_input(
        "Instagram link",
        placeholder="https://instagram.com/yourstudio",
        key="instagram_url",
    )
    default_credits = st.text_area(
        "Default credits",
        placeholder="Music & visuals by ...",
        height=90,
        key="default_credits",
    )

studio_profile = StudioProfile(
    studio_name=studio_name,
    youtube_url=youtube_url,
    spotify_url=spotify_url,
    instagram_url=instagram_url,
    default_credits=default_credits,
)

# --- Main Page Header ---
st.title("Idea Machine")
st.caption(
    "Generate 5 YouTube titles, a ready-to-paste description, and 10–15 hashtags "
    "for your studio's songs, short films, and music videos."
)

if not api_key:
    st.warning(
        "No `GEMINI_API_KEY` found. Add it to your `.env` file locally (or Streamlit Secrets when deployed) "
        "before generating.",
        title="API key not configured",
        icon=":material/key:",
    )

# --- Input Area ---
with st.container(border=True):
    topic = st.text_input(
        "Song or film topic",
        placeholder="e.g. a lo-fi song about monsoon nights",
        key="topic_input",
    )

    content_type = st.selectbox(
        "Content type",
        CONTENT_TYPES,
        key="content_type",
    )

    selected_tone = st.segmented_control(
        "Tone preset",
        TONE_PRESETS,
        default="Cinematic",
        key="tone_preset",
    )
    tone = selected_tone or "Cinematic"

    generate_clicked = st.button(
        "Generate",
        type="primary",
        icon=":material/auto_awesome:",
        width="stretch",
        key="generate_btn",
    )

if generate_clicked:
    try:
        with st.spinner("Generating titles, description, and hashtags..."):
            result = generate_idea_pack(
                topic=topic,
                content_type=content_type,
                tone=tone,
                studio=studio_profile,
                api_key=api_key,
                model_name=model_name,
            )
        st.session_state["current_result"] = result

        # Keep the 5 most recent generations in session history.
        history = list(st.session_state["history"])
        history.insert(0, dict(result))
        st.session_state["history"] = history[:5]
    except IdeaGeneratorError as err:
        st.error(str(err), icon=":material/error:")
    except Exception:
        st.error(
            "Something unexpected went wrong while talking to Gemini. Please try again.",
            icon=":material/error:",
        )

# --- Output Area ---
current = st.session_state["current_result"]
if current is not None:
    st.caption(
        f"Showing ideas for **{current['content_type']}** · Tone: **{current['tone']}** · "
        f"Topic: _{current['topic']}_"
    )

    # 1. Titles section
    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.subheader("Titles")
            regen_clicked = st.button(
                "Regenerate titles",
                icon=":material/refresh:",
                key="regen_titles_btn",
            )

        if regen_clicked:
            try:
                with st.spinner("Generating 5 fresh titles..."):
                    new_titles = regenerate_titles(
                        topic=str(current["topic"]),
                        content_type=str(current["content_type"]),
                        tone=str(current["tone"]),
                        previous_titles=list(current["titles"]),
                        api_key=api_key,
                        model_name=model_name,
                    )
                current["titles"] = new_titles
                st.session_state["current_result"] = current
            except IdeaGeneratorError as err:
                st.error(str(err), icon=":material/error:")
            except Exception:
                st.error(
                    "Could not regenerate titles right now. Please try again.",
                    icon=":material/error:",
                )

        titles_list = list(current["titles"])
        titles_text = "\n".join(titles_list)
        st.code(titles_text, language=None, wrap_lines=True)

        char_counts = ", ".join(str(len(t)) for t in titles_list)
        st.caption(f"Character counts (target < 70): {char_counts}")

    # 2. Description section (updates live if sidebar studio profile changes)
    with st.container(border=True):
        st.subheader("Description")
        full_description = build_full_description(
            str(current["base_description"]),
            studio_profile,
        )
        st.code(full_description, language=None, wrap_lines=True)

    # 3. Hashtags section
    with st.container(border=True):
        st.subheader("Hashtags")
        hashtags_text = " ".join(list(current["hashtags"]))
        st.code(hashtags_text, language=None, wrap_lines=True)
        st.caption(f"{len(current['hashtags'])} hashtags ready to paste.")

# --- Session History (Last 5) ---
history_items = st.session_state["history"]
if history_items:
    st.subheader("Recent history")
    st.caption("Last 5 generations from this session.")

    for idx, item in enumerate(history_items):
        label = f"{idx + 1}. {item['content_type']} · {item['tone']} — {item['topic']}"
        with st.expander(label, expanded=False):
            st.markdown("**Titles**")
            st.code("\n".join(list(item["titles"])), language=None, wrap_lines=True)

            st.markdown("**Description**")
            item_description = build_full_description(
                str(item["base_description"]),
                studio_profile,
            )
            st.code(item_description, language=None, wrap_lines=True)

            st.markdown("**Hashtags**")
            st.code(" ".join(list(item["hashtags"])), language=None, wrap_lines=True)

            st.button(
                "Load into main view",
                icon=":material/restore:",
                key=f"load_history_{idx}",
                on_click=load_history_item,
                args=(item,),
            )
