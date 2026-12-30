<p align="center"><img src="backend/app/static/icon.svg" width="96" alt=""></p>

<h1 align="center">ZIKer</h1>

<p align="center">
  <b>24 PDF tools in one Windows app.</b><br>
  Merge, compress, sign, redact, and convert documents without sending them over the internet.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.1.0-0a7aff" alt="Version 0.1.0">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0a7aff" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/works-offline-1fa94f" alt="Works offline">
  <img src="https://img.shields.io/badge/license-AGPL--3.0-0a7aff" alt="License: AGPL-3.0">
</p>

<p align="center"><a href="https://github.com/zeroo-crypto/ziker/releases/latest"><b>Download ZIKer for Windows</b></a></p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#results">Results</a> ·
  <a href="#all-tools">All tools</a> ·
  <a href="#install">Install</a> ·
  <a href="docs/GALLERY.md">Gallery</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/ziker-dark.png">
  <img src="docs/images/ziker-light.png" alt="ZIKer showing the six pages of a report, ready to be reordered">
</picture>

- **Your documents stay on your computer.** Nothing is uploaded and no account is needed.
- **See the result before you save.** Pages, signatures, and redacted areas appear right on the screen.
- **One command for a whole folder.** The agent plans the steps, then waits for you to run them.

> [!NOTE]
> The app's interface is currently in Indonesian. [All tools](#all-tools) lists the name each tool has in the app.

## How it works

**1. Drop your files. 2. Adjust. 3. Save.** Every tool follows the same order.

![Three PDFs are dropped into the window, reordered, and merged](docs/video/merge.webp)

### Drag pages into a new order

![Two pages of a report are dragged to new places, then the new order is saved](docs/video/reorder.webp)

### Draw a signature and place it on the page

![A signature is drawn with the cursor, appears on the letter, and is dragged into place](docs/video/signature.webp)

### Give one command for every document in a folder

Write the command, check the plan, then run it. In this example, four PDFs are merged and compressed. Commands work in Indonesian and English.

![The agent makes a three-step plan and ticks off each step](docs/video/agent.webp)

More videos, including dark mode and moving between pages, are in the [gallery](docs/GALLERY.md).

## Results

These images were made from files saved by ZIKer. All names and numbers in them are fictional.

**Redact** removes the text from the file instead of only covering it with a black box.

![A letter before and after the name, ID number, and phone number are redacted](docs/images/result-redact.png)

**Sign** makes the signature part of the page.

![A letter before and after signing](docs/images/result-signature.png)

**PDF to Excel** turns tables into cells, with numbers you can calculate with right away.

![The PDF to Excel page after extracting one table](docs/images/pdf-to-excel.png)

## All tools

The name shown in the app is in italics.

| PDF pages (*Halaman PDF*) | Convert (*Konversi*) | Content (*Konten*) |
|---|---|---|
| Merge PDF · *Gabungkan PDF* | Compress PDF · *Kompres PDF* | Watermark · *Watermark* |
| Split PDF · *Pisahkan PDF* | PDF to images · *PDF ke Gambar* | Page numbers · *Nomor Halaman* |
| Rotate pages · *Putar Halaman* | Images to PDF · *Gambar ke PDF* | Metadata · *Metadata* |
| Reorder pages · *Susun Ulang Halaman* | Local OCR · *OCR Lokal* | Extract text · *Ekstrak Teks* |
| Delete pages · *Hapus Halaman* | Word to PDF · *Word ke PDF* | Sign · *Tanda Tangan* |
| Extract pages · *Ekstrak Halaman* | PDF to Word · *PDF ke Word* | Fill in forms · *Isi Formulir* |
| Crop margins · *Potong Tepi* | PDF to Excel · *PDF ke Excel* | Permanent redaction · *Sensor* |
| | Repair PDF · *Perbaiki PDF* | Lock PDF · *Kunci PDF* |
| | | Unlock PDF · *Buka Kunci* |

There is also an **Agent** (*Agen*) for whole folders, an **Audit Log** (*Log Audit*) that records operations without document contents, and **Settings** (*Pengaturan*) for appearance and motion.

<details>
<summary><b>Good to know before you start</b></summary>

- **OCR** needs Tesseract, which is installed separately.
- **Word to PDF** is closer to the original when LibreOffice is installed. Without it, the app uses a simpler built-in engine.
- **Crop margins** hides the outer area and does not delete it. To remove confidential content, use **Redact**.
- **Sign** adds an image, not a certified electronic signature.
- **PDF to Word and Excel** rebuild the page layout, so check the result when the layout is complex. Charts become images, and scans need OCR first.
- **Fill in forms** only works for PDFs that have form fields, and does not run automatic calculations inside the form. Arabic text is not joined correctly yet.

</details>

## Install

1. Download `ZIKer-<version>-setup.exe` from the [releases page](https://github.com/zeroo-crypto/ziker/releases/latest) and run it. You don't need administrator rights or Python.
2. Open **ZIKer** from the Start menu. A desktop shortcut is optional during setup.

You need Windows 10 version 1809 or later (64-bit) and the Microsoft Edge WebView2 Runtime. WebView2 is included in Windows 11 and in most installations of Windows 10. If it is missing, the app tells you when it opens.

<details>
<summary><b>If you see "Windows protected your PC"</b></summary>

The installer is not digitally signed yet, so SmartScreen or your antivirus may show a warning. The warning means the publisher is not known yet. It does not mean a virus was found. Continue with **More info** and **Run anyway** only if you know where the installer came from. The releases page has a SHA-256 code you can use to check the file.

</details>

<details>
<summary><b>Uninstalling, or moving from ZEROo PDF Agent</b></summary>

Open **Windows Settings > Apps > Installed apps** and uninstall ZIKer. You will be asked whether to delete the settings and audit log too. Your documents are never deleted.

ZIKer used to be called ZEROo PDF Agent. The ZIKer installer removes that older version and keeps its settings and audit log.

</details>

## Privacy and security

- The app's server only accepts connections from this computer (`127.0.0.1`), and every request must carry a session token.
- The audit log records the time, tool name, duration, and status. Document contents are not recorded.
- The agent asks before it moves or deletes files, and never overwrites an existing file. Deleted files go to the Recycle Bin.
- Settings, logs, and the app's temporary files are kept in `%LOCALAPPDATA%\ZIKer\`.

Found a security problem? Read [SECURITY.md](SECURITY.md).

## For developers

You need Windows and Python 3.12:

```powershell
python -m pip install -r requirements.txt
python -m desktop.main
```

The backend uses FastAPI and PyMuPDF, and the window uses pywebview. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run the tests, build the installer, and send changes. Design documents are in [docs](docs/README.md), and the version history is in [CHANGELOG.md](CHANGELOG.md).

## License

ZIKer is free software under the [GNU Affero General Public License v3.0](LICENSE). You may use, change, and share it, as long as the versions you share stay under the same license and come with their source code.

PyMuPDF, the PDF engine ZIKer uses, is available under the AGPL or a commercial license. The Inter font uses the [SIL Open Font License](backend/app/static/fonts/LICENSE-Inter.txt).
