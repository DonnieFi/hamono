"""Check the file targets of relative inline links in tracked Markdown."""

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit


LINK = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")


def main():
    root = Path(__file__).resolve().parent.parent
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.md"], cwd=root
    ).decode().split("\0")
    broken = []
    for path in filter(None, paths):
        source = root / path
        for line_number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            for match in LINK.finditer(line):
                destination = match.group(1) or match.group(2)
                target = urlsplit(destination)
                if target.scheme or target.netloc or not target.path:
                    continue
                relative = unquote(target.path)
                resolved = (source.parent / relative).resolve()
                if not resolved.is_relative_to(root) or not resolved.exists():
                    broken.append(f"{path}:{line_number}: missing local target {destination}")

    for problem in broken:
        print(problem)
    if not broken:
        print("Relative Markdown link targets exist.")
    return int(bool(broken))


if __name__ == "__main__":
    raise SystemExit(main())
