"""Curated local portraits, no network requests at runtime."""
from pathlib import Path
import base64
import unicodedata

ROOT = Path(__file__).resolve().parent / 'fighter_images'
RECORDS = {
    'charlesoliveira': ('charles_oliveira.jpg', 'Renan Silva', 'CC0 1.0', 'https://commons.wikimedia.org/wiki/File:Charles_Oliveira_UFC.jpg'),
    'justingaethje': ('justin_gaethje.jpg', 'Richard Norris', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Justin_Gaethje.jpg'),
}

def resolve_photo(name, api_id=None, use_api=False):
    key = ''.join(c for c in unicodedata.normalize('NFKD', name).casefold() if c.isascii() and c.isalnum())
    record = RECORDS.get(key)
    if not record:
        return None
    filename, artist, license, source = record
    path = ROOT / filename
    if not path.is_file():
        return None
    return 'data:image/jpeg;base64,' + base64.b64encode(path.read_bytes()).decode('ascii'), artist, license, source
