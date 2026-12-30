# PRD: ZIKer as a desktop app

| | |
|---|---|
| Product | ZEROo PDF Agent, a Windows desktop app |
| Built by | Claude Code, in the project folder `pdf agent` |
| Companion document | `docs/MOTION_SPEC.md` (all animations, must be read together with this one) |
| Visual reference | `design/PDF-Agent-macOS.figcraft` and the current web interface, for colors, icons, and components. For the window layout, this document applies |
| State of the code | Audited on December 26, 2026, commit `0d83a80` |

This document was translated from Indonesian. The app's interface is in Indonesian, so the interface texts quoted here are translations of what the app shows.

## 1. Summary

PDF Agent currently runs as a web page at `http://localhost:8765`. The app version wraps it in a Windows program that opens with a double-click, without a terminal or a browser. The existing macOS style stays, but everything lives in **one window**. Tools are divided over several pages, not over floating windows.

The work has four parts:

1. **App**: one window with six pages, the native Windows open and save dialogs, an installer.
2. **Animation**: consistent slide, tap, and calm movements on every element, detailed in 128 codes.
3. **Clean from the start**: no sample data. Parts that have never been used look empty.
4. **Bug fixes**: 16 problems found during the audit, including two that damage results and one security hole.

### Not part of this work

- New PDF tools beyond the 15 that exist.
- macOS, Linux, Android, or iOS versions.
- Automatic updates, accounts, sync, telemetry, or cloud AI.
- Rewriting the interface in React or another framework.

### Codes in this document

`KT` technical decision, `R` app requirement, `E` empty state, `B` bug, `T` work stage. Codes with other prefixes refer to MOTION_SPEC.

## 2. Rules that must not be broken

1. Follow `CLAUDE.md`: read the history of the `pdf agent` project in the Obsidian vault before starting. **This PRD was written without access to that vault.** If its contents conflict with the PRD, stop and ask.
2. Follow `docs/DECISIONS.md`: confirmation for destructive actions (ADR-003), logs without document contents (ADR-004), PDF engine separate from the agent (ADR-005).
3. Stay 100% offline. No fonts, scripts, or requests from outside the device.
4. Keep every element `id` used by `app.js`, except those this document says to remove.
5. The commands `pdf agent`, `pdf restart`, and `pdf agent test` keep working. The web version can still be run.
6. Do not upload `.env`, keys, tokens, logs, or temporary files. Check `git status` before every commit.
7. Do not use the Apple logo, built-in macOS icons, or the SF Pro font. This project's icons are its own and its font is Inter.
8. Do not mark work as finished without running the checks in section 10.

## 3. Technical decisions

| Code | Decision | Reason |
|---|---|---|
| KT1 | **pywebview** for the window, **PyInstaller** in *onedir* mode for packaging, **Inno Setup** for the installer | The backend is already Python. No need to add Rust or a companion process. Closes OPEN DECISION 01 (Option A). |
| KT2 | **One window with six pages.** No windows inside the window, no wallpaper, and no floating panels. The content fills the window. The bottom bar is **inside** the window, attached to its bottom edge, and switches pages | User decision, December 26, 2026, clarified when the T3 design was approved: one window, one set of buttons, and minimizing once hides everything. |
| KT3 | A window **without the Windows frame**. The menu bar becomes the title bar: the red, yellow, and green buttons at its left end control the app window, and its empty area is for dragging | There is only one set of window buttons, so it is not confusing. |
| KT4 | FastAPI stays, on `127.0.0.1` with a **random port** and a **session token** | The API and tests don't have to be rewritten, and it closes hole B1. |
| KT5 | App data in `%LOCALAPPDATA%\ZEROo\PDFAgent\` | The install folder is often not writable, and logs no longer mix with code. |

Tauri with the Python backend as a *sidecar* is the alternative to KT1. Switch only if test T1 fails, and ask first.

Add KT1 to KT5 to `docs/DECISIONS.md` as new ADRs after T1 passes.

### 3.1 Page layout

| Order | Page | Contents |
|---|---|---|
| 1 | **PDF Pages** | Merge, Split, Rotate, Reorder, Delete Pages, Extract Pages, Crop Margins |
| 2 | **Convert** | Compress, PDF to Images, Images to PDF, Local OCR, Word to PDF, PDF to Word, PDF to Excel, Repair PDF |
| 3 | **Content** | Watermark, Page Numbers, Metadata, Extract Text, Sign, Fill In Forms, Redact, Lock PDF, Unlock |
| 4 | **Agent** | Command, plan, and results |
| 5 | **Audit Log** | History of operations |
| 6 | **Settings** | Appearance, files, privacy, engines, and about. Until December 28, 2026 this page was called System Status |

```
┌──────────────────────────────────────────────────────┐
│ ● ● ●  PDF Pages  File View Tools Page         clock │  menu bar = title bar
├───────────┬──────────────────────────┬───────────────┤
│ tools on  │                          │               │
│ this      │      selected tool       │   inspector   │  content, changes
│ page      │                          │               │  per page
├───────────┴──────────────────────────┴───────────────┤
│         [1] [2] [3] [4] [5] [6] | [search]           │  bottom bar (Dock)
└──────────────────────────────────────────────────────┘
```

Rules:

1. All fifteen tools appear exactly once. The division is the same as the `data-category` already in `index.html`.
2. Pages 1 to 3 use the same layout: sidebar, tool panel, inspector. The sidebar only lists the tools of that page.
3. The **All / Pages / Convert / Content** filter in the toolbar is removed, because the pages replace it.
4. Every page remembers its last tool, files, inputs, results, and scroll position while the app is open.
5. The app opens on the last page used. The first time: PDF Pages.
6. The search in the sidebar searches all pages. Results from other pages carry the name of their page, and choosing one goes straight there.
7. A process keeps running when the user changes pages. The page's icon in the Dock shows a progress mark.
8. Panels cannot be dragged, minimized, or closed on their own. Remove the inner window logic from `macos.js`: `place`, `genie`, `openWin`, `closeWin`, `minWin`, `zoomWin`, and `[data-drag]` dragging.
9. `#tab-agent`, `#tab-history`, and `#tab-system` keep the same `id` as pages. `#tab-toolbox` holds the three tool pages.
10. The web version uses the same page layout. The red, yellow, and green buttons are hidden because the browser already has its own.

### 3.2 New file structure

```
desktop/
  main.py            app entry point
  bridge.py          functions JavaScript may call
  server.py          runs uvicorn in a thread, random port, token
  paths.py           app data locations
packaging/
  pdf-agent.spec     PyInstaller configuration
  installer.iss      Inno Setup configuration
  Indonesian.isl     installer translation
  build.ps1          builds the app and its installer in the dist folder
  icon.ico           PDF sheet icon from the current Dock
backend/app/static/
  motion.css         tokens and keyframes (see MOTION_SPEC)
  motion.js          animation helpers (see MOTION_SPEC)
```

### 3.3 Bridge to Windows

`bridge.py` only provides the functions below. Do not add functions that run arbitrary commands.

| Function | Behavior |
|---|---|
| `save_result(result_id, name)` | Opens the Save dialog. Copies the result atomically. Returns `{status: "saved"/"canceled"/"error", path, message}`. |
| `reveal(key)` | Shows a file in File Explorer. Only for files saved (`result_id`) or made by the agent (their location) in this session. |
| `pick_folder()` | Folder dialog for the agent. The chosen folder is added to the session's allow list. |
| `window_minimize()`, `window_toggle_max()`, `window_close()` | Called by the yellow, green, and red buttons. |
| `set_setting(key, value)` | Only `theme`, `motion`, `dock_magnify`, `layout`, and `page`. The page receives the values through its address when it opens, so `get_setting` is not needed. The window size is saved by `main.py`. |

In app mode, requests carry the header `X-ZEROO-App: 1`. Tools that produce a file answer with JSON `{result_id, filename, size_bytes, metrics}` and hold the result in a temporary folder. Without that header, the response is still a file as it is now, so the web version and old tests don't break. Results are deleted after being saved, canceled, or when the app closes.

## 4. App requirements

| Code | Requirement | Done when |
|---|---|---|
| R1 | A double-click opens the app without a terminal window | No console flashes in the release build |
| R2 | The opening screen uses the menu bar color of the theme, then the content appears (MOTION L1) | No white screen |
| R3 | Only one app runs | Opening it again brings up the existing window |
| R4 | The window can be moved, resized, minimized, and maximized | Double-clicking the menu bar maximizes. The last size is remembered. Minimum size 960 × 640 |
| R5 | The red, yellow, and green buttons on the left of the menu bar close, minimize, and maximize the app window | Minimizing uses the Windows taskbar. The buttons have names a screen reader can read |
| R6 | Drag files from File Explorer to anywhere on a tool page | Files go into the active tool. Wrong types are rejected with a reason. On pages 4 to 6, files are rejected with a hint to open a tool page |
| R7 | Native Windows Save dialog | A folder can be chosen. The initial name matches the file name field |
| R8 | The success notification has a **Show in folder** button | Explorer opens with the file selected |
| R9 | Closing while a process is running asks for confirmation | "A process is still running. Close and cancel it?" |
| R10 | Closing the app stops the server and cleans the temporary folder | No `python` process or port is left |
| R11 | Leftover temporary sessions are cleaned when the app opens | `session_*` folders older than 24 hours are deleted. The project folder currently still holds 41 MB of leftover sessions |
| R12 | WebView2 is not available | A clear message in Indonesian, not an app that closes immediately |
| R13 | Shortcuts: `Ctrl+1` to `Ctrl+6` change pages, `Ctrl+Tab` next page, `Ctrl+K` find a tool, `Ctrl+O` choose files, `Ctrl+Enter` run, `Esc` closes the top layer | They work on every page and are listed in the menus |
| R14 | The installer creates a Start menu shortcut, with a desktop shortcut as an option | Uninstalling removes the program, then asks before deleting data |

## 5. Clean from the start

### 5.1 Remove the Sample PDF feature

This feature is only for demos and must not exist in the app or on the web. Remove all of it:

- `app.js`: `createSyntheticPdfFile`, `initDemoLoader`, and the call in `boot`.
- `index.html`: the `#btn-load-demo` button in the Dock, the `.dock-sep` separator next to it, and the `data-cmd="demo"` menu item.
- `macos.js`: the `#btn-load-demo` listener and the `demo` command.
- `styles.css`: the `#btn-load-demo` and `.dock-sep` rules.
- The empty File menu item becomes **Choose files…** (`Ctrl+O`).

Done when searching for `demo`, `Synthetic`, `Contoh PDF`, `Architecture_Spec`, and `Master_Document` in `backend/app/static` finds nothing.

### 5.2 The audit log is empty until it is really used

**Current cause.** `zeroo_audit.jsonl` contains 523 records. The tests use the same `audit_logger` as the app, so every `pdf agent test` adds false records.

**Fix.**

1. Add `backend/tests/conftest.py` with an automatic *fixture* that redirects the log and temporary folder to `tmp_path`.
2. The app uses a new log at `%LOCALAPPDATA%\ZEROo\PDFAgent\audit.jsonl`. The old log is **not** imported and **not** deleted without the user's permission.
3. The log file is created at the first operation, not when the app opens.
4. Add a **Clear log** button to the Audit Log page, with a confirmation dialog. The button is hidden while the log is empty.

Done when running all tests does not change the size of the app's log, and a new installation shows empty state E9.

### 5.3 Empty, filled, and cleared states

Every row must be built. The app uses the original Indonesian texts exactly as written; they are translated here.

| Code | Part | When empty | After the content is removed |
|---|---|---|---|
| E1 | File drop area | "Choose a PDF file" and "or drag and drop it here" | Returns to this state. Focus returns to the drop area |
| E2 | Merge file list | Not shown | The row closes and the rest moves up. After the last row, the whole list closes |
| E3 | Merge with 1 file | "Add one more file to merge." | The hint disappears when there are 2 files |
| E4 | Result file name field | Only a placeholder | An automatic name is cleared. A name typed by the user is kept |
| E5 | Tool-specific fields (range, order, metadata) | Placeholder | Cleared. Metadata from the old file must not be left behind |
| E6 | Inspector | Empty paper picture, "No file yet", all values "—" | Returns to the empty state, not "0 KB" or "0 pages" |
| E7 | Extract Text result | The result box is not shown | The box closes and the Copy Text button disappears |
| E8 | Agent | "No plan yet" and "Choose an example command or write an instruction, then select Make Plan." | The **Delete plan** button returns this state |
| E9 | Audit Log | Clock icon, "No activity yet", "Operations you run will be recorded here." The table header is hidden | The same, after Clear log |
| E10 | Tool search in the sidebar | — | No results on any page: "No tool is called “{word}”." and a **Clear search** button |
| E11 | Spotlight without results | "No tool has that name." | — |
| E12 | System Status while loading | Skeleton rows, not a "Detecting…" that can get stuck | On failure: "The status could not be loaded." and a **Try again** button |
| E13 | A tool page opened for the first time | The first tool on that page is selected, without files | — |

## 6. Bug fixes

All of these were confirmed from the code or tested directly in a browser with a mock server. Every fix comes with a test that failed before the fix.

### Priority 0: wrong or unsafe results

| Code | Problem | Location | Fix |
|---|---|---|---|
| B1 | **The uploaded file name is used as the save location without checking.** A name such as `..\..\x.bat` leaves the temporary folder. The API uses no token, so another site open in the browser could send uploads to `localhost:8765` | 16 routes in `routes_toolbox.py` that use `mgr.temp_dir / file.filename` | Save under a random name made by the server with an extension from an allow list. The original name is only for display. Require a session token on every `/api/*`. Reject unknown `Host` and `Origin` values |
| B2 | **Merging two files with the same name gives the wrong contents.** The second file overwrites the first, and is then merged twice | `merge_files`, `images_to_pdf_endpoint` | Solved by the random names in B1. Test with two `laporan.pdf` files that have different contents |
| B3 | **The agent only processes the first file** for commands like "all documents in this folder", then reports that it is finished. Applies to watermark, page numbers, compress without merge, rotate, OCR, and others | `orchestrator.py`, `planner.py` | Run a single step for every matching file. The report gives the number of successes and failures per file |
| B17 | **The agent overwrites files that already exist in the folder**, such as `merged.pdf`, or `Laporan.pdf` when converting `Laporan.docx`. If that file is also its input, the report says "The original document is unchanged" although it has been replaced. Found during T4 | `orchestrator.py`, PDF engine, OCR, and Office | Results use a name that is still free (`merged_2.pdf`) and are checked before saving. See ADR-011 |
| B18 | **On rotated pages, common in scans, the page number lands in the middle of the page and the watermark is tilted sideways.** The watermark is also never exactly centered, although its preview is. Found during T5 | `pymupdf_engine.py`, preview in `app.js` | The watermark and number follow the page as the reader sees it. The preview uses the color, position, and size of the result |
| B19 | **A black console window appears when the app calls Tesseract or LibreOffice**, because the release app has no console of its own. Found during T6 | `ocr_engine.py`, `office_converter.py` | Both programs run without a window |
| B20 | **WebView2 contacts Microsoft and Cloudflare servers every time the app opens**, although its page asks for nothing. This breaks the 100% offline rule. The contents of the connections were not examined. Found during T6 | `desktop/main.py` | WebView2 runs without being able to find any address other than `127.0.0.1` |

### Priority 1: wrong information

| Code | Problem | Location | Fix |
|---|---|---|---|
| B4 | The watermark font size is never sent | `app.js`, tool 8 | Send `font_size` from `#watermark-size` and show it in the preview |
| B5 | The result name carries over from the previous file. `b.pdf` is saved as `compressed_a.pdf` | 12 tools in `app.js` | Mark automatic names. Update them when the file changes, unless the user has edited them |
| B6 | The inspector shows "0 B" for a PDF, because the size is read after the temporary file is deleted | `inspect_pdf_endpoint` | Read the size before `cleanup()` |
| B7 | The inspector shows a file from another tool after changing tools | `app.js` | Keep file state per tool (see 3.1 number 4) |
| B8 | Failures never enter the audit log | Every `log_operation` | Record success and failure in one place, with an `error_code` and no document contents |
| B9 | Eight PDF operations are not recorded at all: reorder, delete, extract pages, watermark, page numbers, metadata, PDF to images, images to PDF. Extract text isn't either | `pymupdf_engine.py` | Same as B8 |
| B10 | The time column of the log only shows the time, without a date | `app.js` | "Today 09.41", "Yesterday 14.20", then "24 Dec 14.20" |

### Priority 2: convenience

| Code | Problem | Fix |
|---|---|---|
| B11 | Search and the category filter override each other. The Convert filter shows tools from other categories during a search | The filter is removed (3.1 number 3). Search follows 3.1 number 6 |
| B12 | Backend error messages are in English, such as "Cannot merge: … is unreadable" | Map `error_code` to an Indonesian message that names the cause and what to do |
| B13 | The agent's step descriptions are in English, and its default watermark is "CONFIDENTIAL" | Indonesian. The default is "RAHASIA" |
| B14 | `async` routes run heavy work directly, so the app doesn't respond during a process | Change to `def` or run in a *threadpool* |
| B15 | The agent's progress is not real. All steps change at once at the end | Send progress per step through *streaming* or *polling* |
| B16 | A password-protected PDF only gets a label, then fails when processed | Reject it when it is chosen: "This PDF is locked with a password. Unlock it first, then choose it again." |

## 7. Refinements for each part

| Part | What must exist besides the fixes above |
|---|---|
| Menu bar | Window buttons, active page name, menus with shortcuts, clock. The Window menu becomes **Page** |
| Dock | 7 icons: six pages and Find tool. A colored background and name mark the active page. The Toolbox icon becomes three new icons in the same style: PDF Pages (two sheets), Convert (two arrows circling a sheet), Content (a sheet with a pen) |
| Tool pages | File, field, and result state is kept per tool while the app is open |
| Run button | Five states: inactive, ready, processing, succeeded, failed. Its width is fixed |
| Delete Pages | Page thumbnails that can be selected, in step with the number field. Selected pages dim and get a cross. Deleting all pages is not allowed |
| Extract and Reorder | The same thumbnails. Reorder supports dragging to move |
| Rotate and Watermark | Live preview in the inspector using the real page |
| Agent | Choose folder button, progress per step, Delete plan, report per file |
| Audit Log | Date, failed status with its reason, Clear log, empty state |
| System Status | Honest information. If OCR is not installed, explain which tools are affected |
| Dialogs | Focus is locked inside the dialog, then returns to the original button when it closes |
| Notifications | At most 3 visible. The countdown stops while the cursor is over it |

## 8. Quality requirements

| Area | Target |
|---|---|
| App ready to use | Less than 3 seconds on the second launch, on the user's computer |
| Smooth animation | No main-thread task above 50 ms during an animation. Details in MOTION_SPEC section 7 |
| Accessibility | Every function can be used with a keyboard. Text contrast of at least 4.5:1. Reduced motion is respected. **Exceptions approved by the user (December 27, 2026):** white text on blue, the active page name in the bottom bar, and the `/` mark in the search box use the design's colors, with a contrast of 3.0 to 4.2:1 |
| Security | Without a token, every `/api/*` answers 401. No connections other than `127.0.0.1` |
| Robustness | Damaged, empty, password-protected, and 1,000-page PDFs do not make the app close |

## 9. Work stages

Work in order. One stage is one branch and one tidy commit. Stop at the end of every stage and report the results of the checks before continuing.

| Stage | Contents | Passes when |
|---|---|---|
| **T0 Preparation** | Read the rules and the vault. Connect the folder to the GitHub repo `zeroo-crypto/pdf-agent` without overwriting local files. Run the tests. Add `conftest.py` (5.2) | All old tests pass and the app's log does not grow |
| **T1 Window test** | The simplest `desktop/`: frameless window, move, resize, maximize, drag files, save dialog | R3, R4, R6, R7 are proven on Windows. If resizing without a frame causes problems, report it and suggest the standard frame |
| **T2 P0 bugs** | B1, B2, B3, session token | New tests pass |
| **T3 Pages and cleanup** | Six-page layout (3.1), section 5, B4 to B16 | All fifteen tools are found exactly once. All of E1 to E13 are checked on screen |
| **T4 Animation** | `motion.css`, `motion.js`, all of MOTION_SPEC | Every animation code is ticked in the checklist |
| **T5 Refinement** | Section 7, including page thumbnails | Checked in light and dark mode |
| **T6 Release** | PyInstaller, installer, README | Runs on a Windows computer without Python |

## 10. Checks before calling it finished

```powershell
python -m pytest backend/tests/ -v
node --check backend/app/static/app.js
node --check backend/app/static/macos.js
node --check backend/app/static/motion.js
node --check backend/app/static/pages.js
git status --short
```

Check directly in the app, not only through tests:

1. Run all 15 tools with real PDFs, then open the results.
2. Merge two files with the same name from different folders. Their contents must differ.
3. Choose `a.pdf`, remove it, choose `b.pdf`. The result name must follow `b`.
4. Watermark a folder of 3 PDFs through the agent. All three must change.
5. Delete the app data, then open it. The Audit Log must be empty.
6. Start a process on one page, go to another page, then come back. Files, inputs, and progress must still be there.
7. Repeat the main flow in dark mode, at 960 × 640, and at 150% Windows scaling.
8. Repeat with only the keyboard, then with the Windows "Animation effects" turned off.

## 11. Risks

| Risk | Action |
|---|---|
| A frameless window is hard to resize or doesn't support Snap | Proven in T1 before other work depends on it |
| A program without a digital signature triggers SmartScreen or antivirus | Use *onedir*, not *onefile*. Explain it in the README. A digital signature is the user's decision |
| Glass blur is heavy on integrated GPUs | Follow the limits in MOTION_SPEC section 7 |
| The installer is large because of OpenCV and PyMuPDF | Report the size in T6 before replacing dependencies |
| Tesseract and Word/LibreOffice are not bundled | System Status explains it. Word conversion uses the built-in engine as a fallback |
| PyMuPDF is licensed under the AGPL or commercially | The user makes sure of the license before making the repo public or sharing the app |

## 12. Commands for Claude Code

Open Claude Code in the project folder, then paste:

```
Read CLAUDE.md, docs/PRD_APP_DESKTOP.md, docs/MOTION_SPEC.md, and docs/DECISIONS.md.
Do stage T0 only.
Before changing code, list anything that conflicts between the PRD, the code, and the Obsidian notes.
When finished, run the relevant checks from section 10, report the actual results, then stop.
```

For the next stage:

```
Continue to stage T1 of docs/PRD_APP_DESKTOP.md. The same rules apply.
Stop and ask if a pass criterion cannot be met. Do not lower the criterion.
```

For T4 only, add:

```
Work through MOTION_SPEC group by group (L, W, D, and so on).
After each group, show a table with the code, the status, and how you checked it.
```

## Follow-up stages: ZIKer (approved December 28, 2026)

After T6, the user asked for livelier motion, a new name, features that were still missing compared to iLovePDF, and document apps like Word. The working rules in section 2 still apply.

| Stage | Contents | Done when |
|---|---|---|
| **U1 Animation** | Motion choices Follow Windows, Full, and Reduced. Springs that carry velocity over, and more tangible transitions and click responses (`docs/MOTION_SPEC.md`) | Full motion runs even when Windows animations are off, and the user approves the feel |
| **U2 Name** | The app's name becomes **ZIKer** in the app, icon, and installer | Old settings are still read, and `pdf agent` still works |
| **U3 Security** | Lock and unlock with a password, permanent redaction | Redacted text is really gone from the file |
| **U4 Editing** | Crop margins, image signature, fill in forms, repair PDF | The result matches the preview |
| **U5 Conversion** | PDF to Word and Excel | Tested with the user's real documents |
| **U6 Documents** | Document editor from WordCraft (ArtCraft) | `.docx` files it makes open correctly in Word, without connections outside the device |
| **U7 Spreadsheets and presentations** | GridCraft, then DeckCraft | Its calculations match Excel |

Notes for U6 and U7, read from the repositories `storytold/wordcraft`, `gridcraft`, and `deckcraft` on December 28, 2026: they are licensed under MIT or Apache-2.0, can run in a browser through WebAssembly, and are still in alpha. The ArtCraft name, wordmark, and logo are trademarks and must be removed from modified versions. The license notices must be included. Stage U6 starts with an experiment: building the web version of WordCraft and opening it inside the app. Original files are never overwritten.
