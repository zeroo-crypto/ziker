"""Mengimpor SVG dari buat_desain.py ke FigCraft lalu menyambungkan bar bawah sebagai prototipe.

    python design/satu-jendela/susun_figcraft.py <figcraft-cli.exe> <folder svg> <hasil.figcraft>
"""

import json
import subprocess
import sys
from pathlib import Path

CLI, SVG, TARGET = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
SCRIPT = SVG / "langkah.json"


def run(steps, *options):
    """Tanpa pilihan: membuat berkas baru. Dengan --in: mengubah berkas yang sudah ada."""
    SCRIPT.write_text(json.dumps(steps), encoding="utf-8")
    done = subprocess.run([CLI, "run", str(SCRIPT), *options, "--out", str(TARGET)], capture_output=True, text=True, encoding="utf-8")
    lines = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    if done.returncode or len(lines) != len(steps) or not all(line["ok"] for line in lines):
        sys.exit(done.stdout + done.stderr)
    return [line["result"] for line in lines]


light = sorted(p for p in SVG.glob("*.svg") if "gelap" not in p.stem)
dark = sorted(p for p in SVG.glob("*.svg") if "gelap" in p.stem)
files = [(p, i, 0) for i, p in enumerate(light)] + [(p, i, 1) for i, p in enumerate(dark)]
imported = run([{"command": "page.rename", "params": {"name": "Satu jendela"}}]
               + [{"command": "file.import", "params": {"path": str(p), "x": x * 1380, "y": y * 900}} for p, x, y in files])[1:]
frames = {p.stem: item["id"] for (p, _, _), item in zip(files, imported)}

names = [p.stem[3:] for p in light[:6]]
wanted = [(stem, name) for stem in frames for name in names if not stem.startswith("07")]
found = run([{"command": "node.find", "params": {"root": frames[stem], "name": f"Ke {name}"}} for stem, name in wanted], "--in", str(TARGET), "--in-place")
links = []
for (stem, name), result in zip(wanted, found):
    assert result["total"] == 1, (stem, name, result)
    suffix = " gelap" if stem.endswith("gelap") else ""
    target = next(i for s, i in frames.items() if s[3:] == name + suffix)
    if target != frames[stem]:
        links.append({"command": "proto.interaction.add", "params": {"id": result["ids"][0], "dest": target}})
start = frames[light[0].stem]
run(links + [{"command": "proto.flow.add", "params": {"start": start, "name": "Mulai"}}], "--in", str(TARGET), "--in-place")
page = str(TARGET.parent / "satu-jendela" / "prototipe.html")
run([{"command": "file.exportPrototypeHtml", "params": {"path": page}}], "--in", str(TARGET), "--in-place")
print(len(frames), "layar,", len(links), "sambungan")
