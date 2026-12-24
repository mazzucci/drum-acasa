"""Publish all reference attributions, with the calibration photos listed first."""

import json
from pathlib import Path

photos = json.loads(Path("commons.json").read_text())
for cr in json.loads(Path("refs/credits.json").read_text()):
    photos[cr["file"][:-4]] = cr
cameras = json.loads(Path("cameras.json").read_text())
used = {r["file"]: k for k, ls in cameras.items() for r in ls}
lics = {
    "CC BY-SA 3.0 de": "https://creativecommons.org/licenses/by-sa/3.0/de/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/",
}
lines = [
    "# Photographic studies",
    "",
    "The photos are reference material only. Each study panel in a match JPEG is a scaled, darkened copy of the credited photo with added mesh contours and landmark markers. Each panel is available separately under the license shown for its source, including the same ShareAlike terms where applicable. The source links lead to the full file histories and license notices. No study photograph enters a GLB or a daylight preview.",
    "",
    "The supplied files are indexed by the authors and licenses in `refs/credits.json`. This manifest identifies individual Commons sources. The general KartaView attribution in the brief differs from that manifest.",
    "",
]
for label, subset in [
    ("Camera comparisons", used),
    ("Other supplied photos", [i for i in photos if "-" in i and i not in used]),
    ("Other Commons studies", [i for i in photos if "-" not in i and i not in used]),
]:
    lines += ["## " + label, "", "| ID | Comparison | Source and author | License |", "|---|---|---|---|"]
    for f in subset:
        r = photos[f]
        lic = r["license"]
        url = r.get("licenseUrl") or lics.get(lic, r["url"])
        title = r["title"][5:].replace("|", " / ")
        author = " ".join(r["author"].split()).replace("|", " / ")
        lines.append(f"| {f} | {used.get(f, '—')} | [{title}](<{r['url']}>) by {author} | [{lic}](<{url}>) |")
    lines += [""]
Path("CREDITS.md").write_text("\n".join(lines))
