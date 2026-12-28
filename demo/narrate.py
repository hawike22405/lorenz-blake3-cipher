"""Rebuild synchronized narration, the readable transcript and shot list. Run in demo/."""

import json
import subprocess
import sys
from pathlib import Path


def tc(t):
    return f"{int(t // 60):02}:{t % 60:04.1f}"


def write_text():
    story = [
        "# Shot list",
        "",
        "Times are minutes and seconds. The terminal shots use the original PTY event offsets. Movement in the mathematical and schematic sequences is illustrative.",
    ]
    script = [
        "# One image, two keys",
        "",
        "English narration. The opening shows Chelsea, a tabby cat. The camera approaches her iris. Encrypted bytes fill the same frame with a multicolored pattern. After verification the photograph returns. The rejected output frame stays empty.",
    ]
    for edit, heading in [("github", "Flagship"), ("full", "Research film")]:
        rows = json.loads(Path("film", edit + ".json").read_text())
        script.extend(["", "## " + heading, ""])
        story.extend(["", "## " + heading, "", "| Start | End | Shot |", "|---|---|---|"])
        for r in rows:
            story.append(f"| {tc(r['start'])} | {tc(r['end'])} | {r['name']} |")
            for cue in r["cues"]:
                script.extend([f"**{tc(cue['start'])}**  {cue['text']}", ""])
    Path("narration.md").write_text("\n".join(script).rstrip() + "\n")
    Path("storyboard.md").write_text("\n".join(story) + "\n")


if __name__ == "__main__":
    subprocess.run([sys.executable, "film/voice.py"], check=True)
    write_text()
