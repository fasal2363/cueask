import re
from urllib.parse import urlparse, parse_qs
from youtube_transcript_api import YouTubeTranscriptApi, CouldNotRetrieveTranscript

class TranscriptUnavailable(Exception):
    """Captions could not be fetched."""
#
def get_video_id(url: str) -> str:
    parsed = urlparse(url.strip())
    host = (parsed.hostname or '').removeprefix('www.').removeprefix('m.')
    parts = parsed.path.strip('/').split('/')
    video_id = ""

    if host == 'youtu.be':
        video_id = parts[0]
    elif host == 'youtube.com':
        if parts[0] == 'watch':
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parts[0] in ("shorts", "embed", "live") and len(parts) > 1:
            video_id = parts[1]

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("video is not found")
    return video_id

def get_transcript(video_id: str) -> list[dict]:
    try:
        fetched = YouTubeTranscriptApi().fetch(video_id, languages=['en'])
    except CouldNotRetrieveTranscript as error:
        raise TranscriptUnavailable(f"No transcript for {video_id}") from error
    return [{"text": line.text, "start": line.start} for line in fetched]

def main():
    vid = get_video_id(input('youtube link : '))
    lines = get_transcript(vid)
    print("Video ID:", vid, "| Lines:", len(lines))
    for line in lines[:5]:
        print(int(line["start"]), line["text"])

if __name__ == '__main__':
    main()