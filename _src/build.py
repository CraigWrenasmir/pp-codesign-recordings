#!/usr/bin/env python3
"""Build the static recordings site from manifest.json.

Each manifest entry:
  slug, title, original, date, duration, blurb, group,
  summary (path to .md), transcript (path to whisper .txt, optional)
"""
import html
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent
OUT = HERE / "out"
MANIFEST = json.loads((HERE / "manifest.json").read_text())

CSS = """
:root {
  color-scheme: light dark;
  --bg: #faf8f5; --card: #ffffff; --ink: #26222c; --ink2: #6b6377;
  --line: #e5dfe9; --accent: #7b2795; --accent-wash: #f4e8f8;
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #191521; --card: #221c2c; --ink: #f0ecf4; --ink2: #b3aabf;
          --line: #383044; --accent: #cf8ee2; --accent-wash: #33203c; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
  font: 17px/1.6 ui-sans-serif, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
main { max-width: 760px; margin: 0 auto; padding: 36px 20px 80px; }
a { color: var(--accent); }
h1 { font-size: 1.9rem; line-height: 1.2; letter-spacing: -.015em; margin: 0 0 10px; text-wrap: balance; }
.lede { color: var(--ink2); margin: 0 0 30px; max-width: 58ch; }
.group { font-size: .78rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  color: var(--accent); margin: 34px 0 12px; }
.cards { display: grid; gap: 12px; }
.card { display: block; background: var(--card); border: 1.5px solid var(--line); border-radius: 14px;
  padding: 18px 20px; text-decoration: none; color: inherit;
  box-shadow: 0 1px 2px rgba(0,0,0,.04), 0 6px 18px rgba(0,0,0,.04); }
.card:hover { border-color: var(--accent); }
.card b { display: block; font-size: 1.08rem; margin-bottom: 3px; }
.card small { color: var(--ink2); display: block; }
.card .meta { margin-top: 8px; font-size: .8rem; color: var(--ink2); }
.back { display: inline-block; margin-bottom: 22px; font-weight: 600; text-decoration: none; }
.pagemeta { color: var(--ink2); font-size: .9rem; margin: 0 0 26px; }
article h1 { font-size: 1.7rem; }
article h2 { font-size: 1.25rem; margin: 34px 0 8px; letter-spacing: -.01em; }
article h3 { font-size: 1.05rem; margin: 24px 0 6px; }
article ul, article ol { padding-left: 24px; }
article li { margin: 5px 0; }
details.transcript { margin-top: 44px; border: 1.5px solid var(--line); border-radius: 14px;
  background: var(--card); padding: 4px 20px 8px; }
details.transcript summary { cursor: pointer; font-weight: 700; padding: 14px 0; }
details.transcript p { color: var(--ink2); font-size: .92rem; margin: 10px 0; }
.note { background: var(--accent-wash); border: 1px solid var(--accent); border-radius: 12px;
  padding: 12px 16px; font-size: .9rem; margin: 26px 0 0; }
footer { margin-top: 56px; color: var(--ink2); font-size: .8rem; }
"""

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<main>
"""

FOOT = """
<footer>Positive Partnerships co-design recordings · transcribed with Whisper, summarised with Claude ·
names and details may contain transcription errors — check against the full transcript before quoting anyone.</footer>
</main>
</body>
</html>
"""


def md_to_html(path):
    return subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "html", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout


def transcript_html(path):
    lines = [l.strip() for l in pathlib.Path(path).read_text().splitlines() if l.strip()]
    return "\n".join(f"<p>{html.escape(l)}</p>" for l in lines)


def build():
    OUT.mkdir(exist_ok=True)
    (OUT / "pages").mkdir(exist_ok=True)

    groups = {}
    for e in MANIFEST["recordings"]:
        groups.setdefault(e["group"], []).append(e)

    cards = []
    for gname, entries in groups.items():
        cards.append(f'<div class="group">{html.escape(gname)}</div>\n<div class="cards">')
        for e in entries:
            cards.append(
                f'<a class="card" href="pages/{e["slug"]}.html"><b>{html.escape(e["title"])}</b>'
                f'<small>{html.escape(e["blurb"])}</small>'
                f'<div class="meta">{html.escape(e["original"])} · {e["date"]} · {e["duration"]}</div></a>'
            )
        cards.append("</div>")

    index = HEAD.format(title=html.escape(MANIFEST["title"]), css=CSS)
    index += f'<h1>{html.escape(MANIFEST["title"])}</h1>\n<p class="lede">{html.escape(MANIFEST["lede"])}</p>\n'
    index += "\n".join(cards)
    index += ('\n<p class="note">These pages are unlisted but public — please don\'t share the link '
              "beyond the team. Summaries are AI-generated from imperfect room recordings; the full "
              "transcript sits under each summary for checking the detail.</p>")
    index += FOOT
    (OUT / "index.html").write_text(index)

    for e in MANIFEST["recordings"]:
        page = HEAD.format(title=html.escape(e["title"]), css=CSS)
        page += '<a class="back" href="../index.html">&larr; All recordings</a>\n'
        page += f'<h1>{html.escape(e["title"])}</h1>\n'
        page += (f'<p class="pagemeta">Recording: {html.escape(e["original"])} · {e["date"]} · '
                 f'{e["duration"]}</p>\n<article>\n')
        body = md_to_html(e["summary"])
        # the summary files open with their own H1; drop it since the page supplies one
        if body.lstrip().startswith("<h1"):
            body = body.split("</h1>", 1)[1]
        page += body + "\n</article>\n"
        if e.get("transcript"):
            page += ('<details class="transcript"><summary>Full transcript (unedited Whisper output)'
                     "</summary>\n" + transcript_html(e["transcript"]) + "\n</details>")
        page += FOOT
        (OUT / "pages" / f'{e["slug"]}.html').write_text(page)

    print(f"built {1 + len(MANIFEST['recordings'])} pages into {OUT}")


if __name__ == "__main__":
    build()
