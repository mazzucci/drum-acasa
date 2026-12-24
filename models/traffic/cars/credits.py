"""Refresh the credits without fetching or embedding any reference images."""

import json
from pathlib import Path

from picks import shots

selected = json.loads(Path("sources.json").read_text())
extras = json.loads(Path("other_sources.json").read_text())
licenses = {
    "CC BY-SA 3.0 de": "https://creativecommons.org/licenses/by-sa/3.0/de/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/",
}


def line(key, a, caption=""):
    name = a["title"].removeprefix("File:").replace("|", " / ")
    author = " ".join(a["author"].split()).replace("|", " / ")
    lic = a["license"]
    url = a.get("licenseUrl") or licenses.get(lic, a["url"])
    return f"| {key} | {caption} | [{name}](<{a['url']}>) by {author} | [{lic}](<{url}>) |"


def section(title, rows):
    return [
        "## " + title,
        "",
        "| ID | View | Wikimedia Commons file and contributor | License |",
        "|---|---|---|---|",
        *rows,
        "",
    ]


lines = [
    "# Photographic credits",
    "",
    "Each left panel in the three comparison sheets is a separate Wikimedia Commons photograph, resized, cropped, masked and annotated with the projected geometry. The modified panels retain the individual terms below, including the corresponding ShareAlike license where applicable. The links lead to the photographers, file histories and license notices. Keep the credits with the sheets. No photograph is used to texture a model or to produce the daylight preview.",
    "",
    "The supplied reference manifest identifies individual Commons sources and licenses. These differ from the general KartaView description in the brief. The credits here follow the file-specific records.",
    "",
]
used = []
for k, s in shots.items():
    code = s["code"]
    caption = "[" + k.replace("_", " · ") + "](match_" + s["car"] + ".jpg)"
    used.append(line(code, selected[code], caption))
lines.extend(section("Four views per car", used))
for key, title in [
    ("supplied", "Other supplied photographs inspected"),
    ("studies", "Other photographs reviewed during selection"),
]:
    lines.extend(section(title, [line(k, v, "Reference only") for k, v in extras[key].items()]))
Path("CREDITS.md").write_text("\n".join(lines))
