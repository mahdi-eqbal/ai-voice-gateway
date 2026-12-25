"""Verify the bundled speech engine and static models before decoder creation."""
from pathlib import Path
import hashlib
import importlib.util
import json

def checked_decoder():
    spec=importlib.util.find_spec('pocketsphinx')
    if not spec or not spec.origin:
        raise RuntimeError('Missing decoder')
    folder=Path(spec.origin).parent
    pins=json.loads((Path(__file__).resolve().parents[1]/'fixtures/speech_files.json').read_text())
    actual={p.relative_to(folder.parent).as_posix() for p in folder.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts}
    if not pins or actual!=set(pins):
        raise RuntimeError('Unexpected speech package files')
    for name,expected in pins.items():
        path=folder.parent/name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise RuntimeError('Unexpected speech asset')
    from pocketsphinx import Decoder
    return Decoder
