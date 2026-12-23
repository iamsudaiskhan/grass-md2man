# GRASS Markdown to man pages

[![tests](https://github.com/iamsudaiskhan/grass-md2man/actions/workflows/tests.yml/badge.svg)](https://github.com/iamsudaiskhan/grass-md2man/actions/workflows/tests.yml)

Turns the Markdown docs of [GRASS GIS](https://grass.osgeo.org) into man pages. One Python file, no dependencies.

```bash
python md2man.py examples/i.atcorr.md -o man/
man -l man/i.atcorr.1
```

You can pass many files at once.

## What it does

A table like this in Markdown:

```
| Code | Description              | Details                       |
|------|--------------------------|-------------------------------|
| 6    | **hrv** (spot)           | enter month, day, hh.ddd      |
| 7    | **tm** (landsat)         | enter month, day, hh.ddd      |
```

becomes this in the terminal:

```
┌──────┬───────────────┬──────────────────────────┐
│ Code │ Description   │ Details                  │
├──────┼───────────────┼──────────────────────────┤
│ 6    │ hrv (spot)    │ enter month, day, hh.ddd │
├──────┼───────────────┼──────────────────────────┤
│ 7    │ tm (landsat)  │ enter month, day, hh.ddd │
└──────┴───────────────┴──────────────────────────┘
```

It also handles headings, bold, italics, inline code, links, images, nested lists and code blocks. The name, description and keywords come from the YAML header that GRASS adds when it builds the docs, so use the files in `dist.*/docs/mkdocs/source`.

It covers the Markdown that GRASS uses, not all of Markdown. For example, it does not support HTML tags or quotes.

## Tests

```bash
pip install pytest
pytest
```

If `groff` is installed, one test renders the full `i.atcorr` page, checks for warnings and looks for leftover Markdown.

## Credits

I wrote the first version for a freelance client, and share this one with their permission. `examples/i.atcorr.md` comes from the GRASS GIS documentation, under the GNU GPL, version 2 or later.
