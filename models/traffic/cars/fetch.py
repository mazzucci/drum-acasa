"""Restore missing comparison photos, in order and at least six seconds apart."""

import json
import sys
import time
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image

cache = Path("study")
sources = json.loads(Path("sources.json").read_text())


def restore(code):
    row = sources[code]
    name = code + ".jpg"
    for folder in (cache, Path("previous/study"), Path("refs")):
        path = folder / name
        if path.exists():
            data = path.read_bytes()
            break
    else:
        path = cache / name
        clock = cache / ".last"
        last = float(clock.read_text()) if clock.exists() else 0.0
        time.sleep(max(0, 6 + last - time.time()))
        print("Fetching", row["title"], flush=True)
        request = Request(
            row["thumb"],
            headers={"User-Agent": "DN1A-traffic-reference/2.0 (offline art study, Wikimedia Commons)"},
        )
        try:
            with urlopen(request, timeout=45) as response:
                data = response.read()
        finally:
            clock.write_text(str(time.time()))
        with Image.open(BytesIO(data)) as photo:
            assert photo.format == "JPEG"
            photo.verify()
        path.write_bytes(data)
    if sha256(data).hexdigest() != row["sha256"]:
        print("Recheck landmarks before using a changed Commons thumbnail", path, file=sys.stderr)


if __name__ == "__main__":
    cache.mkdir(exist_ok=True)
    for code in sys.argv[1:] or sources:
        restore(code)
