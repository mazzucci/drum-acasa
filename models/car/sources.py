"""Optional, sequential fetch for reproducing the calibration sheets and lighting.
The mesh build reads no external art. See NOTES.md for rights and sources."""

import time, subprocess, hashlib
from pathlib import Path


# When the supplied reference folder is present, it stays read-only.
def reference(name):
    p = Path("refs") / (name + ".jpg")
    return str(p if p.exists() else Path("work") / (name + ".jpg"))


files = {
    reference("1300cat-17"): (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ec/Buzau_Dacia_1300_2.jpg/1280px-Buzau_Dacia_1300_2.jpg",
        "d4b87ea77eb12e02c7766a728894ce9fa1c9f15bded1bde4d73d101a9b8a0d84",
    ),
    reference("1300cat-19"): (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/6/63/Dacia_%287907504152%29.jpg/1280px-Dacia_%287907504152%29.jpg",
        "38800b8c1f55014c800091aec2b5e70a2afcc87904c732d92cbcd48707ca02a8",
    ),
    "work/look80.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/2/28/Dacia-1300-20150503-aa-unreg-alx.jpg/1280px-Dacia-1300-20150503-aa-unreg-alx.jpg",
        "0d2fdbdcc527e8e33bf702d781bc1b862295a369cc0d3108381f4c1a252a61df",
    ),
    "work/look82.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e2/Dacia-1300-20150503-da-unreg-alx.jpg/1280px-Dacia-1300-20150503-da-unreg-alx.jpg",
        "bc862b074ea28d2c598b77399469e142edb7507c25f011dae7774396c4a83f1c",
    ),
    "work/look224.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e3/Renault_12_profil.jpg/1280px-Renault_12_profil.jpg",
        "547d55abd9423d7a0a9fe6d049dd01bb8bf41c5e8845b5b64b534f9229aff52c",
    ),
    "work/look33.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/4/4e/Dacia_1300_-_Rear_View.jpg",
        "9a818e190b87d23d2ff2728a1b67d92004735356e3eba1992074659b198273a9",
    ),
    "cache/rural_asphalt_road_4k.hdr": (
        "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/rural_asphalt_road_4k.hdr",
        "325e8626aefa9cfdf66026bdfd669209d44cba1a32536e172db215e0e21a22d7",
    ),
}
# The two supplied files have the same framing as the Commons thumbnails
# but a different JPEG encoding. Verify the appropriate copy in each case.
thumb_hashes = {
    "work/1300cat-17.jpg": "86e63e95d0a139064d4bfcdae99f205841fe23ed061e7c6b15e221c21fb19bf4",
    "work/1300cat-19.jpg": "002cc25b32a1caf63c9880543b4b0a14618b716cb07d85709bcdc3c820b50afb",
}
if __name__ == "__main__":
    for filename, (url, sha) in files.items():
        f = Path(filename)
        f.parent.mkdir(exist_ok=True)
        if not f.exists():
            if "wikimedia" in url:
                time.sleep(5)
            subprocess.run(["curl", "-fSL", url, "-o", str(f)], check=True)
        if hashlib.sha256(f.read_bytes()).hexdigest() != thumb_hashes.get(filename, sha):
            raise RuntimeError("Source changed: " + filename)
