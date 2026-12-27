"""
T4: motion. One place for durations and curves, one switch for reduced motion (docs/MOTION_SPEC.md)
"""

import re
from pathlib import Path

STATIC = Path(__file__).parents[1] / "app" / "static"
HTML, CSS, MOTION_CSS = ((STATIC / name).read_text(encoding="utf-8") for name in ("index.html", "styles.css", "motion.css"))
SCRIPTS = {name: (STATIC / name).read_text(encoding="utf-8") for name in ("motion.js", "app.js", "pages.js", "macos.js", "desktop.js")}
SPEC = (STATIC.parents[2] / "docs" / "MOTION_SPEC.md").read_text(encoding="utf-8")
RULES = re.sub(r"/\*.*?\*/", "", MOTION_CSS, flags=re.S)
TOKENS = dict(re.findall(r"--([me]-[\w-]+):([^;}]+)", RULES[RULES.index(":root{"):RULES.index("[data-motion")]))
MOVES = r"(?:^|[;{])\s*((?:transform|translate|rotate|scale|grid-template-rows|clip-path):(?!none)[^;}]+)"


def block(css: str, start: str) -> str:
    """The text between the braces after start."""
    begin = css.index(start) + len(start)
    depth, at = 1, begin
    while depth:
        depth += {"{": 1, "}": -1}.get(css[at], 0)
        at += 1
    return css[begin:at - 1]


def test_motion_is_loaded_before_the_page_uses_it():
    assert HTML.index("styles.css?") < HTML.index("motion.css?")
    assert HTML.index("motion.js?") < HTML.index("app.js?")


def test_styles_contain_no_motion():
    assert re.findall(r"transition|animation|@keyframes|cubic-bezier", CSS) == []


def test_durations_and_curves_are_only_written_as_tokens():
    after_tokens = RULES[RULES.index("}", RULES.index("[data-motion")):]
    assert re.findall(r"(?<![\w-])\d*\.?\d+m?s\b", after_tokens) == []
    assert "cubic-bezier" not in after_tokens
    for name, text in SCRIPTS.items():
        assert "cubic-bezier" not in text, name
        assert re.findall(r"\b(?:duration|time): ?\d", text) == [], name


def test_used_tokens_exist():
    used = set(re.findall(r"var\(--([me]-[\w-]+)", RULES))
    for text in SCRIPTS.values():
        used |= {f"m-{name}" for name in re.findall(r'\bms\("([\w-]+)"\)', text) + re.findall(r'\btime: "([\w-]+)"', text)}
        used |= {f"e-{name}" for name in re.findall(r'\bcurve\("([\w-]+)"\)', text) + re.findall(r'\bease: "([\w-]+)"', text)}
    assert len(used) > 25 and used - set(TOKENS) == set()


def test_keyframes_are_defined_and_used():
    defined = re.findall(r"@keyframes ([\w-]+)", RULES)
    assert len(defined) == len(set(defined))
    rest = re.sub(r"@keyframes [\w-]+", "", RULES)
    assert [name for name in defined if not re.search(rf"(?<![\w-]){name}(?![\w-])", rest)] == []


def test_only_motion_js_starts_animations():
    for name, text in SCRIPTS.items():
        if name != "motion.js":
            assert not re.search(r"\.animate\(|startViewTransition|getAnimations", text), name


def test_reduced_motion_only_fades():
    reduced = block(RULES, '[data-motion="reduced"]{')
    assert TOKENS["m-fade"] == "120ms"
    assert set(re.findall(r"--m-(?!gap|calm-delay)[\w-]+:([^;]+)", reduced)) == {"var(--m-fade)"}
    assert set(re.findall(r"--m-(?:gap-[\w-]+|calm-delay):([^;]+)", reduced)) == {"0ms"}
    assert {name for name in TOKENS if name.startswith("m-gap-")} == {f"m-{name}" for name in re.findall(r"--m-(gap-[\w-]+):", reduced)}

    full = block(RULES, 'html:not([data-motion="reduced"]){')
    always = RULES.replace(full, "")
    always = re.sub(r"@keyframes [\w-]+\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", always)
    assert re.findall(MOVES, full) and re.findall(MOVES, always) == []


def test_reduced_motion_follows_windows_and_the_control_centre():
    head = HTML[:HTML.index("</head>")]
    assert "prefers-reduced-motion: reduce" in head and "dataset.motion" in head  # before the first paint
    assert 'id="btn-toggle-motion"' in HTML
    assert "prefers-reduced-motion: reduce" in SCRIPTS["motion.js"] and "systemMotion" in SCRIPTS["macos.js"]


def test_every_code_of_the_spec_has_a_result():
    """No code may be forgotten: section 4 lists them, section 8 says how each one was checked."""
    listed, results = SPEC[SPEC.index("## 4."):SPEC.index("## 5.")], SPEC[SPEC.index("## 8."):]
    codes = re.findall(r"^\| ([A-Z]\d+) \|", listed, re.M)
    assert len(codes) == len(set(codes)) == 128
    assert re.findall(r"^\| ([A-Z]\d+) \|", results, re.M) == codes
    assert not re.search(r"\| (?:Baru|Ubah|Ada)\b[^|]*\|$", listed, re.M)
