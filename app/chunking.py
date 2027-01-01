from langchain_core.documents import Document

def chunk_transcript(video_id: str, lines: list[dict],
                     max_second: int = 45, overlap: int =2) -> list[Document]:
    docs = []   # Store the chunks as LangChain Documents
    first = 0   # Index of the first caption in the current chunk

    while first < len(lines):
        last = first    # Start checking captions from the same index

        # Include captions that start less than 45 seconds after the first one
        while last < len(lines) and lines[last]['start'] - lines[first]['start'] < max_second:
            last += 1

        # Select captions from first up to, but not including, last
        part = lines[first:last]
        # Replace line breaks with spaces and join the captions into one string
        text = " ".join(line["text"].replace("\n", " ") for line in part)

        # Save the text, video ID, and start time in a Document
        docs.append(Document(
            page_content=text,
            metadata={'video_id': video_id, "start": int(part[0]['start'])},
        ))

        # Stop if this chunk includes the final caption
        if last == len(lines):
            break
        # Reuse up to 2 captions in the next chunk, but always move forward
        first = max(last - overlap, first + 1)
    return docs

def main():
    from transcript import get_transcript, get_video_id

    video_id = get_video_id(input('youtube link : '))
    docs = chunk_transcript(video_id, get_transcript(video_id))
    print("Chunks:", len(docs))

    for doc in docs[:3]:
        print("\n", doc.metadata, "\n", doc.page_content)

if __name__ == '__main__':
    main()