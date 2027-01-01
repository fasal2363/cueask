from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from app.config import CHROMA_DIR, EMBED_MODEL

# Create one database connection, shared by all functions below
store = Chroma(
    collection_name='cueask',
    embedding_function=HuggingFaceEmbeddings(model_name=EMBED_MODEL),
    persist_directory=CHROMA_DIR,
    collection_metadata={"hnsw:space": "cosine"},
)

# Use: check whether a video is already saved 
def has_video(video_id: str) -> bool:
    # Fetch at most 1 matching ID; bool() gives True if one was found
    return bool(store.get(where={'video_id': video_id}, limit=1)['ids'])

# Use: save a video's chunks in the database
def add_chunks(video_id: str, docs: list) -> None:
    # Unique ID per chunk, such as wjZofJX0v4M_0, wjZofJX0v4M_1
    ids = [f"{video_id}_{i}" for i in range(len(docs))]
    # Embed every chunk and store text, numbers and start time
    store.add_documents(docs, ids=ids)

# Use: find the chunks closest in meaning to a question
def search(video_id: str, question: str, k: int = 5):
    return store.similarity_search_with_score(
        question,
        k=k,
        filter={"video_id": video_id},
    )

# Test block: runs only when you run this file directly
def main():
    # Imported here because only the test needs them
    from app.transcript import get_video_id, get_transcript
    from app.chunking import chunk_transcript

    # Get the video ID from the link you paste
    video_id = get_video_id(input('youtube link : '))

    # Process the video only if it isn't saved yet
    if not has_video(video_id):
        lines = get_transcript(video_id)
        docs = chunk_transcript(video_id, lines)
        add_chunks(video_id, docs)

    # Keep asking until you press Enter on an empty line
    while question := input('\nQuestion (Enter to q): ').strip():
        if question.lower() == 'q':
            break
        # doc = matching chunk, score = distance (lower is better)
        for doc, score in search(video_id, question, k=3):
            print(f"\n[{doc.metadata['start']}s] distance {score:.2f}")
            print(doc.page_content[:200])   # first 200 characters

if __name__ == '__main__':
    main()