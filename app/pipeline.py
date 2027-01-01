import json
import re
from difflib import get_close_matches
from app.vector_store import store
from app.config import BASE_DIR
from app.llm import answer, summarize
from app.transcript import get_video_id, get_transcript, TranscriptUnavailable
from app.video_fallback import describe_video
from app.chunking import chunk_transcript
from app.vector_store import search, has_video, add_chunks
from app.llm import answer_stream

CACHE_DIR = BASE_DIR / "data" / "cache"         # videos you process
EXAMPLES_DIR = BASE_DIR / "data" / "examples"   # preloaded videos

# Use: read a saved result, if there is one
def load_saved(video_id: str) -> dict | None:
    for folder in (EXAMPLES_DIR, CACHE_DIR):
        path = folder / f"{video_id}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    return None

# Use: save a result so we don't repeat the work
def save(data: dict) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{data['video_id']}.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

# Use: replace misspelled words with similar words from this video
def fix_typos(video_id: str, question: str) -> str:
    texts = store.get(where={"video_id": video_id})["documents"]
    vocabulary = set(re.findall(r"[a-z]+", " ".join(texts).lower()))

    def fix(match):
        word = match[0]
        if len(word) < 5 or word.lower() in vocabulary:
            return word                      # short or already known
        close = get_close_matches(word.lower(), vocabulary, n=1, cutoff=0.8)
        return close[0] if close else word

    return re.sub(r"[A-Za-z]+", fix, question)

# Use: prepare a video for questions
def process_video(url: str) -> dict:
    video_id = get_video_id(url)
    data = load_saved(video_id)

    if data is None:    # new video: get its text
        try:
            lines, source = get_transcript(video_id), 'caption'
        except TranscriptUnavailable:
            lines, source = describe_video(video_id), 'gemini'
        data = {"video_id": video_id, "source": source,
                "lines": lines, "summary": None}
        save(data)  # keep the text even if the next step fails

    docs = chunk_transcript(video_id, data["lines"])
    if not has_video(video_id): # rebuild the index if missing
        add_chunks(video_id, docs)  

    if not data["summary"]:
        try:
            data["summary"] = summarize(docs)
            save(data)
        except Exception as error:  # Gemini busy or quota reached
            print("Summary failed:", str(error)[:150])
    
    return data

# Use: answer a question about a processed video
def ask(video_id: str, question: str) -> dict:
    return answer(question, search(video_id, question))



# Use: reuse a saved answer, or ask Gemini and save the reply
def ask_stream(video_id: str, question: str, language: str = 'english'):
    question = fix_typos(video_id, question)
    key = " ".join(question.lower().split()).rstrip("?")   # ignore case, spacing, "?"
    if language != 'english':
        key = f"{language}|{key}"
    name = f"{video_id}_answers.json"

    for folder in (EXAMPLES_DIR, CACHE_DIR):
        path = folder / name
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            if key in saved:
                return iter([saved[key]["answer"]]), saved[key]["timestamps"]

    pieces, times = answer_stream(question, search(video_id, question), language)

    def stream_and_save():
        text = ""
        for piece in pieces:
            text += piece
            yield piece
        # Runs only if the whole answer arrived
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = CACHE_DIR / name
        saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        saved[key] = {"answer": text, "timestamps": times}
        path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")

    return stream_and_save(), times

def main():
    result = process_video(input("YouTube link: "))
    print("Source:", result["source"])
    print(result["summary"] or "Summary not available now. Try again later.")
    while question := input("\nQuestion (Enter to q): ").strip():
        if question.lower() == 'q':
            break
        try:
            print(ask(result["video_id"], question)["answer"])
        except Exception as error:
            print("Could not answer:", str(error)[:150])

if __name__ == '__main__':
    main()