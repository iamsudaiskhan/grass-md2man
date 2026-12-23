import shutil
import subprocess
from pathlib import Path

import pytest

from md2man import convert, inline

EXAMPLE = Path(__file__).parent / "examples" / "i.atcorr.md"


@pytest.mark.parametrize("markdown, expected", [
    ("**bold** and *italic*", r"\fBbold\fR and \fIitalic\fR"),
    ("*see **this** now*", r"\fIsee \fBthis\fI now\fR"),
    ("_also italic_", r"\fIalso italic\fR"),
    ("`a_b_c`", r"\fBa_b_c\fR"),
    ("snake_case_name", "snake_case_name"),
    ("2 * 3 * 4", "2 * 3 * 4"),
    ("[r.info](r.info.md)", "r.info"),
    ("[site](https://example.org)", "site <https://example.org>"),
    ("![map](map.png)", "[Image: map]"),
    (r"C:\temp", r"C:\etemp"),
    (r"\*not italic\*", "*not italic*"),
])
def test_inline(markdown, expected):
    assert inline(markdown) == expected


def test_code_block_is_kept_exactly():
    page = convert("Text\n\n```sh\nr.info map=*a*\n.hidden **x**\n```\n\nAfter", "x")
    assert ".nf\nr.info map=*a*\n\\&.hidden **x**\n.fi" in page
    assert page.rstrip().endswith("After")


def test_nested_list():
    page = convert("- one\n  more\n    - two\n- three\n", "x")
    assert page.count(".IP") == 3
    assert page.count(".RS") == page.count(".RE") == 1
    assert "one more" in page


def test_table_cells():
    page = convert("| A | B |\n|---|---|\n| 1 | **x** \\| y |\n", "x")
    assert "T{\n\\fBx\\fR | y\nT}" in page


def test_yaml_header_becomes_the_name_section():
    page = convert("---\nname: r.test\ndescription: Does a thing.\n---\n\nHello", "other")
    assert '.TH "r.test" 1' in page
    assert ".SH NAME\nr.test \\- Does a thing." in page


@pytest.mark.skipif(not shutil.which("groff"), reason="groff is not installed")
def test_example_renders_without_leftovers():
    page = convert(EXAMPLE.read_text(encoding="utf-8"), "i.atcorr")
    result = subprocess.run(["groff", "-t", "-man", "-Tutf8", "-Kutf8", "-P-c", "-wmac", "-Wbreak", "-rLL=100n"],
                            input=page, capture_output=True, text=True, check=True)
    assert result.stderr == ""
    for leftover in ("**", "```", "](", "|---"):
        assert leftover not in result.stdout
    assert "Nikolaos Ves" in result.stdout
