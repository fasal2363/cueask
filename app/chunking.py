from langchain_core.documents import Document

def chunk_transcript(video_id: str, lines: list[dict],
                     max_second: int = 45, overlap: int =2) -> list[Document]:
    docs = []
    first = 0

    while first < len(lines):
        last = first
        while last < len(lines) and lines[last]['start'] - lines[first]['start'] < max_second:
            last += 1

        part = lines[first:last]
        text = " ".join(line["text"].replace("\n", " ") for line in part)

        docs.append(Document(
            page_content=text,
            metadata={'video_id': video_id, "start": int(part[0]['start'])},
        ))

        if last == len(lines):
            break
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