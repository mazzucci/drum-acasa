"""Restore only the reference images needed for match.py, one request at a time."""

import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from match import sets

root = Path("study")
root.mkdir(exist_ok=True)
photos = json.loads(Path("commons.json").read_text())
supplied = json.loads(Path("reference_urls.json").read_text())
for items in sets.values():
    for code, *_ in items:
        if code in supplied:
            dest = Path("refs") / (code + ".jpg")
            url = supplied[code]
        else:
            info = photos[code]
            dest = root / (code + ".jpg")
            dest.with_suffix(".json").write_text(json.dumps(info, indent=2, ensure_ascii=False))
            url = info["thumb"]
        if dest.exists():
            continue
        print("Reference", code, flush=True)
        request = Request(url, headers={"User-Agent": "DN1A-reference-study/1.0 (offline art research)"})
        for attempt in range(3):
            time.sleep(6 + attempt * 30)
            try:
                with urlopen(request, timeout=45) as f:
                    data = f.read()
                if not data.startswith(b"\xff\xd8"):
                    raise ValueError("Expected a JPEG thumbnail")
                dest.write_bytes(data)
                break
            except HTTPError as e:
                if e.code != 429 or attempt == 2:
                    raise
                time.sleep(int(e.headers.get("Retry-After", "60")))
