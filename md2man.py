"""Turn GRASS GIS Markdown docs into man pages: python md2man.py i.atcorr.md r.info.md -o man/

Needs only Python. Supports what the GRASS docs use: headings, paragraphs, bold, italics,
inline code, links, images, nested lists, tables, code blocks and a YAML header.
"""
import argparse
import re
from pathlib import Path

LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
INLINE = re.compile(
    r"\\(?P<escaped>[\\`*_{}\[\]()#+\-.!|<>])"
    r"|(?P<ticks>`+)(?P<code>.+?)(?P=ticks)"
    r"|!\[(?P<alt>[^\]]*)\]\([^)]*\)"
    r"|\[(?P<label>(?:[^\[\]]|\[[^\]]*\])*)\]\((?P<url>[^)\s]*)[^)]*\)"
    r"|<(?P<auto>https?://[^>]+)>"
    r"|(?P<bold>\*\*|__)(?=\S)(?P<strong>.+?)(?<=\S)(?P=bold)"
    r"|\*(?=\S)(?P<em>(?:\*\*[^*]+\*\*|[^*])+?)(?<=\S)\*(?!\*)"
    r"|(?<!\w)_(?=\S)(?P<under>[^_]+?)(?<=\S)_(?!\w)",
    re.S)


def escape(text):
    return text.replace("\\", "\\e").replace("-", "\\-")


def protect(line):
    """A line that starts with a dot or a quote would be read as a command."""
    return "\\&" + line if line[:1] in (".", "'") else line


def inline(text, font="R"):
    """Convert bold, italics, code and links inside a line of text."""
    out, end = [], 0
    for m in INLINE.finditer(text):
        out.append(escape(text[end:m.start()]))
        end = m.end()
        if m["escaped"]:
            out.append(escape(m["escaped"]))
        elif m["code"]:
            out.append(f"\\fB{escape(m['code'].strip())}\\f{font}")
        elif m["alt"] is not None:
            out.append(f"[Image: {escape(m['alt'])}]")
        elif m["label"] is not None:
            label = inline(m["label"], font)
            external = m["url"].startswith(("http://", "https://")) and m["url"] != m["label"]
            out.append(f"{label} <{escape(m['url'])}>" if external else label)
        elif m["auto"]:
            out.append(escape(m["auto"]))
        elif m["strong"]:
            out.append(f"\\fB{inline(m['strong'], 'B')}\\f{font}")
        else:
            out.append(f"\\fI{inline(m['em'] or m['under'], 'I')}\\f{font}")
    out.append(escape(text[end:]))
    return "".join(out)


def paragraph(lines):
    """Join wrapped lines. Two spaces at the end of a line keep the line break."""
    parts = [""]
    for line in lines:
        parts[-1] += (" " if parts[-1] else "") + line.strip()
        if line.endswith("  "):
            parts.append("")
    return "\n.br\n".join(protect(inline(p)) for p in parts if p)


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip().removeprefix("|"))
    if cells and not cells[-1].strip():
        cells.pop()
    return [c.strip().replace("\\|", "|") for c in cells]


def table(rows):
    columns = max(map(len, rows))
    out = [".TS", "allbox tab(\t);", "lb " * (columns - 1) + "lbx", "l " * (columns - 1) + "lx."]
    for row in rows:
        row += [""] * (columns - len(row))
        # T{ and T} let a long cell wrap onto more lines.
        out.append("\t".join(f"T{{\n{protect(inline(c))}\nT}}" if c else "" for c in row))
    return "\n".join([*out, ".TE"])


def code_block(lines):
    body = [protect(escape(line)) for line in lines]
    return "\n".join([".PP", ".in +4n", ".nf", *body, ".fi", ".in"])


def list_block(lines):
    out, indents = [], []
    item = None

    def finish():
        if item:
            out.append(paragraph(item))

    for line in lines:
        m = LIST_ITEM.match(line)
        if not m:
            item.append(line)
            continue
        finish()
        indent, bullet = len(m[1]), m[2]
        while indents and indent < indents[-1]:
            indents.pop()
            out.append(".RE")
        if not indents or indent > indents[-1]:
            if indents:
                out.append(".RS 4")
            indents.append(indent)
        out.append(".IP \\(bu 3" if bullet in "-*+" else f'.IP "{bullet}" 4')
        item = [m[3]]
    finish()
    out += [".RE"] * (len(indents) - 1)
    return "\n".join(out)


def front_matter(text):
    """Split off the YAML header. Only simple "key: value" lines are read."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    pairs = (line.split(":", 1) for line in m[1].splitlines() if ":" in line)
    return {k.strip(): v.strip().strip("\"'") for k, v in pairs}, text[m.end():]


def convert(text, name):
    meta, text = front_matter(text.replace("\r\n", "\n"))
    name = meta.get("name", name)
    out = ["'\\\" t", f'.TH "{escape(name)}" 1 "" "GRASS GIS" "GRASS GIS User\'s Manual"']
    if meta.get("description"):
        out += [".SH NAME", f"{escape(name)} \\- {inline(meta['description'])}"]
    if meta.get("keywords"):
        out += [".SH KEYWORDS", inline(meta["keywords"].strip("[] "))]

    lines, i = text.split("\n"), 0
    while i < len(lines):
        line, start = lines[i], i
        if not line.strip():
            i += 1
        elif fence := re.match(r"\s*(```+|~~~+)", line):
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence[1]):
                i += 1
            out.append(code_block(lines[start + 1:i]))
            i += 1
        elif heading := re.match(r"(#{1,6})\s+(.*?)\s*#*$", line):
            command = ".SH" if len(heading[1]) <= 2 else ".SS"
            out.append(f"{command}\n{protect(inline(heading[2]))}")
            i += 1
        elif "|" in line and i + 1 < len(lines) and "|" in lines[i + 1] and TABLE_RULE.match(lines[i + 1]):
            while i < len(lines) and "|" in lines[i]:
                i += 1
            out.append(table([split_row(row) for row in [line, *lines[start + 2:i]]]))
        elif LIST_ITEM.match(line):
            while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith("```"):
                i += 1
            out.append(list_block(lines[start:i]))
        else:
            while i < len(lines) and lines[i].strip() and (
                    i == start or not re.match(r"\s*(```|~~~|#{1,6}\s)|\s*[-*+]\s", lines[i])):
                i += 1
            out.append(".PP\n" + paragraph(lines[start:i]))
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Turn GRASS GIS Markdown docs into man pages.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("-o", "--out", type=Path, default=Path("."), help="output folder")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for file in args.files:
        target = args.out / f"{file.stem}.1"
        target.write_text(convert(file.read_text(encoding="utf-8"), file.stem), encoding="utf-8")
        print(target)


if __name__ == "__main__":
    main()
