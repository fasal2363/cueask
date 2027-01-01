import re
import sys
from pathlib import Path
import time

# Lets Python find the "app" folder from inside "ui"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from app.pipeline import process_video, ask_stream
from app.llm import format_time


# Use: turn [15:46] in the summary into a YouTube link
def link_times(text: str, video_id: str) -> str:
    def to_link(m):
        seconds = int(m[1]) * 60 + int(m[2])
        return f"[{m[1]}:{m[2]}](https://youtu.be/{video_id}?t={seconds})"
    return re.sub(r"\[(\d+):(\d{2})\]", to_link, text)


# Use: move the player to a time and start playing
def jump(seconds: int) -> None:
    st.session_state.start = seconds
    st.session_state.autoplay = True

# Use: slow the stream down so it looks like typing
def slow_stream(pieces, delay: float = 0.05):
    for piece in pieces:
        for word in re.findall(r"\S+\s*|\s+", piece):
            yield word
            time.sleep(delay)


st.set_page_config(page_title="CueAsk", layout="wide")
st.title("CueAsk")
st.caption("Ask a YouTube video, jump to the moment")

st.session_state.setdefault("messages", [])   # this session's chat
st.session_state.setdefault("start", 0) # player position
st.session_state.setdefault("autoplay", False)       

url = st.text_input("Paste a YouTube link")
if st.button("Process video") and url:
    with st.spinner("Preparing the video..."):
        try:
            st.session_state.video = process_video(url)
            st.session_state.messages = []
            st.session_state.start = 0
        except Exception as error:
            st.error(f"Could not process: {str(error)[:150]}")

video = st.session_state.get("video")
if video:
    video_id = video["video_id"]
    left, right = st.columns(2)

    with left:
            st.video(f"https://www.youtube.com/watch?v={video_id}",
            start_time=st.session_state.start,
            autoplay=st.session_state.autoplay)
    with right:
        st.subheader("Summary and topics")
        summary = video["summary"] or "Summary not available. Process again later."
        st.markdown(link_times(summary, video_id))

    language = st.selectbox("Answer language", ["English", "Malayalam", "Hindi"])
    question = st.chat_input("Ask about this video")

    # Use: draw the time buttons for one answer
    def show_times(i, times):
        columns = st.columns(8)
        for n, t in enumerate(times):
            columns[n % 8].button(f"▶ {format_time(t)}", key=f"{i}_{t}",
                                  on_click=jump, args=(t,))

    # Earlier messages
    for i, (asked, result) in enumerate(st.session_state.messages):
        st.chat_message("user").write(asked)
        with st.chat_message("assistant"):
            st.markdown(result["answer"])
            show_times(i, result["timestamps"])

    # New question (only ONE call to Gemini)
    if question:
        st.chat_message("user").write(question)
        with st.chat_message("assistant"):
            try:
                pieces, times = ask_stream(video_id, question, language)
                text = st.write_stream(slow_stream(pieces))
                st.session_state.messages.append(
                    (question, {"answer": text, "timestamps": times}))
                show_times(len(st.session_state.messages) - 1, times)
            except Exception as error:
                print("Answer failed:", error)
                st.warning("Could not answer. Please try again shortly.")