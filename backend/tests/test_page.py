"""
T3: the page itself. One window, six pages, every tool once, nothing from the network (PRD 2, 3.1, 5.1)
"""

import re
from collections import Counter
from pathlib import Path

import pytest

from backend.app.engine.pdf.pymupdf_engine import PAGES_AT_ONCE

STATIC = Path(__file__).parents[1] / "app" / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SCRIPTS = {name: (STATIC / name).read_text(encoding="utf-8") for name in ("motion.js", "app.js", "pages.js", "sheets.js", "macos.js", "settings.js", "desktop.js")}
CSS = (STATIC / "styles.css").read_text(encoding="utf-8")
MOTION_CSS = (STATIC / "motion.css").read_text(encoding="utf-8")
EVERYTHING = {"index.html": HTML, "styles.css": CSS, "motion.css": MOTION_CSS, **SCRIPTS}

PAGES = {
    "pages": ["merge", "split", "rotate", "reorder", "delete-pages", "extract-pages", "crop"],
    "convert": ["compress", "pdf2img", "img2pdf", "ocr", "office", "pdf2word", "pdf2excel", "repair"],
    "content": ["watermark", "page-numbers", "metadata", "text", "sign", "form", "redact", "protect", "unlock"],
}


def test_each_tool_is_on_exactly_one_page():
    found = re.findall(r'class="tool-btn" data-tool="([\w-]+)" data-category="(\w+)"', HTML)
    assert len(found) == sum(map(len, PAGES.values()))
    assert {page: [tool for tool, on in found if on == page] for page in PAGES} == PAGES


def test_there_is_one_window():
    assert HTML.count('class="light ') == 3  # one set of red, yellow, green
    assert HTML.count('class="dock"') == 1
    shell = HTML[HTML.index('<div class="shell"'):HTML.index('<div id="veil"')]
    assert 'class="menubar"' in shell and 'class="dock"' in shell
    for gone in ("wallpaper", 'class="window', "data-drag", "data-win=", "titlebar"):
        assert gone not in HTML + CSS, gone
    for gone in ("genie", "openWin", "closeWin", "minWin", "zoomWin"):
        assert gone not in SCRIPTS["macos.js"], gone
    assert re.search(r"\.dock\{[^}]*position:relative", CSS), "the bottom bar must be part of the page, not float over it"


def test_six_pages_are_in_the_bottom_bar_and_the_menu():
    order = ["pages", "convert", "content", "agent", "history", "system"]
    assert re.findall(r'class="nav-tab dock-item" data-page="(\w+)"', HTML) == order
    assert re.findall(r'data-cmd="page:(\w+)"><span>[^<]+</span><kbd>Ctrl\+(\d)</kbd>', HTML) == [(p, str(i)) for i, p in enumerate(order, 1)]
    for shortcut in ("Ctrl+Tab", "Ctrl+K", "Ctrl+O", "Ctrl+Enter"):
        assert f"<kbd>{shortcut}</kbd>" in HTML, shortcut


@pytest.mark.parametrize("word", ["demo", "Synthetic", "Contoh PDF", "Architecture_Spec", "Master_Document"])
def test_sample_documents_are_gone(word):
    assert [name for name, text in EVERYTHING.items() if word.lower() in text.lower()] == []


def test_nothing_is_loaded_from_the_network():
    for name, text in EVERYTHING.items():
        links = [url for url in re.findall(r"(?:https?:)?//[\w.-]+\.\w+[^\s\"')]*", text) if "www.w3.org" not in url]
        assert links == [], name


def test_only_inter_is_named_as_font():
    assert not re.search(r"SF Pro|SF Mono|-apple-system|BlinkMac", CSS)


def test_ids_are_unique_and_exist_for_the_script():
    ids = Counter(re.findall(r'\bid="([^"]+)"', HTML))
    assert [name for name, count in ids.items() if count > 1] == []
    made_by_script = set(re.findall(r'id="([\w-]+)"', SCRIPTS["app.js"]))
    for name, text in SCRIPTS.items():
        used = set(re.findall(r'(?:byId|getElementById)\("([\w-]+)"\)', text))
        assert used - set(ids) - made_by_script == set(), name


def test_forms_start_empty():
    names = re.findall(r'<input type="text" id="filename-[\w-]+"[^>]*>', HTML)
    assert len(names) == sum(map(len, PAGES.values())) - 1 and not [tag for tag in names if "value=" in tag]
    assert re.search(r'id="text-box" class="[^"]*hidden', HTML)
    assert re.search(r'id="inspector-name">Belum ada file<', HTML)
    assert len(re.findall(r'id="inspector-(?:pages|size|dim|text|title)">—<', HTML)) == 5


def test_each_tool_is_in_the_menu_and_has_a_panel():
    tools = [tool for page in PAGES.values() for tool in page]
    assert re.findall(r'data-cmd="tool:([\w-]+)"', HTML) == tools
    for tool in tools:
        for part in ("pane", "dropzone", "input", "btn-run"):
            assert f'id="{part}-{tool}"' in HTML, (part, tool)
        assert re.search(rf'^  "?{tool}"?: \{{', SCRIPTS["app.js"], re.M), tool
        assert f'[data-ic="{tool}"]' in MOTION_CSS, tool


def test_passwords_are_hidden_and_sent_as_typed():
    """U3: a space at the edge belongs to the password."""
    fields = re.findall(r'<input type="password"[^>]*>', HTML)
    assert len(fields) == 3 and all("data-raw" in field and "autocomplete" in field for field in fields)


def test_parts_made_by_the_script_do_not_share_a_class_with_a_page():
    """The sheet of the redaction tool was called like the page Log Audit, and shrank it."""
    sections = {name for names in re.findall(r'<section[^>]*class="([^"]+)"', HTML) for name in names.split()}
    made = {name for names in re.findall(r'class="([^"$]+)"', SCRIPTS["sheets.js"]) for name in names.split()}
    assert "sheet-page" in sections and "sheet-leaf" in made and not sections & made


def test_settings_have_every_part_and_the_same_choices_as_the_program():
    from desktop.bridge import PREFERENCES

    parts = re.findall(r'class="set-tab[^"]*" data-set="(\w+)"', HTML)
    assert parts == ["look", "files", "privacy", "engines", "about"] == re.findall(r'id="set-(\w+)" class="set-pane', HTML)
    for key, buttons in re.findall(r'data-choice="(\w+)"[^>]*>(.*?)</div>', HTML):
        assert tuple(re.findall(r'value="(\w+)"', buttons)) == PREFERENCES[key], key
    for key in re.findall(r'data-switch="(\w+)"', HTML):
        assert PREFERENCES[key] == ("on", "off"), key
    assert all(f'makeSetting("{key}"' in SCRIPTS["macos.js"] for key in PREFERENCES if key != "page")


def test_information_for_a_report_has_no_folder_and_no_name():
    copied = SCRIPTS["settings.js"][SCRIPTS["settings.js"].index("copyText(["):SCRIPTS["settings.js"].index('].join("\\n")')]
    assert "sys-app" in copied and "sys-workspace" not in copied and "sys-allowed-roots" not in copied and "save-folder" not in copied


def test_the_page_blurs_behind_everything_that_opens_above_it():
    assert re.search(r"\.veil\{[^}]*backdrop-filter:blur", CSS) and 'id="veil"' in HTML
    for name, file in (("dialog", "app.js"), ("search", "macos.js"), ("control", "macos.js"), ("windows", "desktop.js")):
        assert SCRIPTS[file].count(f'veil("{name}"') >= 1, name


def test_page_pictures_are_asked_in_the_size_the_server_gives():
    """T5: when the two differ, some pages would never get a picture."""
    assert int(re.search(r"PICTURES_AT_ONCE = (\d+)", SCRIPTS["pages.js"]).group(1)) == PAGES_AT_ONCE
    for tool in ("delete-pages", "extract-pages", "reorder"):
        assert f'id="pages-{tool}"' in HTML and f'id="{tool}-helper"' in HTML


def test_dialogs_keep_the_focus_inside():
    """PRD 7: with Tab the focus used to leave the dialog for the menu bar."""
    dialog = SCRIPTS["app.js"][SCRIPTS["app.js"].index("function openDialog"):SCRIPTS["app.js"].index("/** Membalas true")]
    assert ".menu,#btn-cc" in dialog and 'e.key !== "Tab"' in dialog and "before?.focus" in dialog


def test_run_buttons_can_show_every_state():
    """PRD 7: off, ready, working, done, failed."""
    assert '.btn:disabled' in CSS
    for face in ("busy", "done", "fail"):
        assert f'[data-face="{face}"]' in CSS, face
