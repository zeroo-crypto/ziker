# macOS-style design for ZIKer

The designs show the app's Indonesian interface, so the file and layer names are in Indonesian too.

- `PDF-Agent-macOS.figcraft`: a FigCraft design file with three pages.
  - **Layar & prototipe** (screens and prototype): 16 screens and 6 Dock states, linked together. Start from the frame `01 Desktop`.
  - **Ikon bergerak** (moving icons): 21 icons with two poses that switch automatically.
  - **Komponen** (components): colors, typography, buttons, forms, and notifications for light and dark mode.
- `PDF-Agent-satu-jendela.figcraft` (one window): the design with six pages in one window, approved by the user on December 26, 2026 and in use since stage T3. The bottom bar is inside the window and there is only one set of window buttons. It contains six light pages, six dark pages, and one example of the smallest size, 960 x 640. Screens 08 to 10 were added in stage T5: page images for Delete, Extract, and Reorder (`satu-jendela/pratinjau-halaman.png`).
- `satu-jendela/`: `prototipe.html` opens in a browser without FigCraft; `buat_desain.py` and `susun_figcraft.py` rebuild the design.

The interface the app uses is in `backend/app/static/`. `macos.js` handles the bottom bar, menus, search, shortcuts, and Control Center. `app.js` contains the pages and document processing. `pages.js` handles the small image of each page. `desktop.js` only runs in the desktop app.

The Inter font is included under the SIL Open Font License (`backend/app/static/fonts/LICENSE-Inter.txt`).
All icons were drawn specifically for this project.
