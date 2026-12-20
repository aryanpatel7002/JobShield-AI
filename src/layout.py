"""Reconstruct text from positioned lines without fetching document links."""

import re
import unicodedata


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).replace("\u00ad", "").replace("\u200b", "")


def unspace(line: str) -> str:
    """Collapse tracked capitals, keeping the larger gap between words."""
    if re.fullmatch(r"(?:[A-Z]\s+){2,}[A-Z]", line):
        return " ".join(word.replace(" ", "") for word in re.split(r" {2,}", line))
    return line


def positioned_text(page, details=None) -> str:
    width, height = page.rect.width, page.rect.height
    cells, seen = [], set()
    for block in page.get_text("dict", flags=0)["blocks"]:
        for line in block.get("lines", []):
            x, y, r, b = line["bbox"]
            raw = normalize("".join(span["text"] for span in line["spans"])).strip()
            key = round(x), round(y), raw
            if not raw or key in seen:
                continue
            seen.add(key)
            if y < height * 0.13 and len(raw) == 1 and raw.isalpha() and b - y > 18:
                continue  # large isolated monogram
            if y > height * 0.9 and re.fullmatch(r"(?:Page )?\d+\s*(?:/|of)\s*\d+", raw, re.I):
                continue
            if details is not None and (y < height * 0.1 or y > height * 0.93):
                details.setdefault("margins", []).append(
                    (page.number + 1, "header" if y < height * 0.1 else "footer")
                )
            cells.append(((y + b) / 2, x, r, b - y, unspace(raw)))
    rows = []
    for cell in sorted(cells):
        if not rows or abs(rows[-1][0][0] - cell[0]) > min(4, cell[3] * 0.42):
            rows.append([])
        rows[-1].append(cell)
    for row in rows:
        row.sort(key=lambda c: c[1])
    output, columns = [], [[], []]

    def flush():
        for column in columns:
            if column:
                output.append(paragraphs(column))
                column.clear()

    for row in rows:
        line = "  ".join(c[4] for c in row)
        # Keep amount columns aligned even when opposite prose columns are separate.
        table = re.search(r"(?i)monthly.*annual|annual.*monthly", line) or (
            len(row) > 1 and re.search(r"^(?:₹|rs\.?|inr|\$|usd|\d[\d,]*(?:\.\d+)?$)", row[-1][4], re.I)
        )
        if table or any(c[1] < width * 0.47 and c[2] > width * 0.57 for c in row):
            flush()
            output.append(line)
        else:
            for cell in row:
                columns[int(cell[1] >= width * 0.47)].append(cell)
    flush()
    # Wide paragraphs may have been split into individual full-width lines.
    text = "\n".join(output)
    text = re.sub(r"(?<=[\w,])\n(?!\S+@)(?=[a-z][a-z]*\b(?![ \t]*:))", " ", text)
    return text


def paragraphs(cells):
    lines = []
    last = None
    for y, x, r, h, s in cells:
        if (
            last
            and y - last[0] < 1.75 * h
            and abs(x - last[1]) < 7
            and not re.search(r"[.!?।:]$", lines[-1])
            and s[0].islower()
            and "@" not in s
        ):
            lines[-1] += " " + s
        else:
            lines.append(s)
        last = (y, x)
    return "\n".join(lines)
