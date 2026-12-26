# ZEROo Local Document Agent — Complete Frontend Source Code

Dokumen ini berisi seluruh kodingan lengkap frontend (HTML, CSS, JS) aplikasi ZEROo untuk keperluan redesign dan perbaikan desain di Gemini.

---

## 1. FILE: backend/app/static/index.html

```html
<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>ZEROo — Local Document Agent</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/styles.css?v=3.0">
</head>
<body>
  <!-- Header Bar -->
  <header class="app-header">
    <div class="brand">
      <div class="brand-badge">ZEROo</div>
      <div class="brand-title">Local Document Agent</div>
      <span class="privacy-pill">
        <span class="dot"></span> Local Air-Gapped
      </span>
    </div>
    <nav class="nav-tabs">
      <button class="nav-tab active" data-tab="toolbox">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
        Document Toolbox
      </button>
      <button class="nav-tab" data-tab="agent">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/></svg>
        Agent Orchestrator
      </button>
      <button class="nav-tab" data-tab="history">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        Audit Log
      </button>
      <button class="nav-tab" data-tab="system">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"/><rect x="2" y="14" width="20" height="8" rx="2" ry="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>
        System Status
      </button>
    </nav>
  </header>

  <main class="app-main">
    <!-- TAB 1: TOOLBOX -->
    <section id="tab-toolbox" class="tab-content active">
      <div class="toolbox-header">
        <h2>Document Toolbox</h2>
        <p class="subtitle">Utilitas pemrosesan dokumen lokal berkecepatan tinggi. 100% luring, tanpa upload ke cloud, aman untuk privasi.</p>
      </div>

      <!-- Category Filter Bar -->
      <div class="tool-category-bar">
        <button type="button" class="cat-filter-btn active" data-category="all">Semua Tool (15)</button>
        <button type="button" class="cat-filter-btn" data-category="pages">Organisasi Halaman (6)</button>
        <button type="button" class="cat-filter-btn" data-category="convert">Konversi & Optimasi (5)</button>
        <button type="button" class="cat-filter-btn" data-category="content">Konten & Metadata (4)</button>
      </div>

      <!-- Toolbox Navigation Grid with Modern SVG Icons -->
      <div class="toolbox-selector">
        <button class="tool-btn active" data-tool="merge" data-category="pages">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>
          Merge PDF
        </button>
        <button class="tool-btn" data-tool="split" data-category="pages">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/></svg>
          Split PDF
        </button>
        <button class="tool-btn" data-tool="compress" data-category="convert">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/></svg>
          Compress PDF
        </button>
        <button class="tool-btn" data-tool="rotate" data-category="pages">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
          Rotate Pages
        </button>
        <button class="tool-btn" data-tool="reorder" data-category="pages">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/></svg>
          Reorder Pages
        </button>
        <button class="tool-btn" data-tool="delete-pages" data-category="pages">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
          Delete Pages
        </button>
        <button class="tool-btn" data-tool="extract-pages" data-category="pages">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          Extract Pages
        </button>
        <button class="tool-btn" data-tool="watermark" data-category="content">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          Watermark
        </button>
        <button class="tool-btn" data-tool="page-numbers" data-category="content">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/></svg>
          Page Numbers
        </button>
        <button class="tool-btn" data-tool="metadata" data-category="content">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
          Metadata
        </button>
        <button class="tool-btn" data-tool="pdf2img" data-category="convert">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
          PDF ke Gambar
        </button>
        <button class="tool-btn" data-tool="img2pdf" data-category="convert">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
          Gambar ke PDF
        </button>
        <button class="tool-btn" data-tool="text" data-category="content">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="21" y1="6" x2="3" y2="6"/><line x1="15" y1="12" x2="3" y2="12"/><line x1="17" y1="18" x2="3" y2="18"/></svg>
          Ekstrak Teks
        </button>
        <button class="tool-btn" data-tool="ocr" data-category="convert">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/></svg>
          Local OCR
        </button>
        <button class="tool-btn" data-tool="office" data-category="convert">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          DOCX ke PDF
        </button>
      </div>

      <div class="tool-workspace card">
        <!-- Reusable Document Inspector / Preview Card -->
        <div id="doc-inspector" class="doc-inspector hidden">
          <div class="inspector-thumb-box">
            <img id="inspector-thumb" src="" alt="Pratinjau Halaman">
          </div>
          <div class="inspector-details">
            <div id="inspector-name" class="inspector-filename">document.pdf</div>
            <div class="inspector-meta-row">
              <span id="inspector-pages" class="meta-tag">0 Halaman</span>
              <span id="inspector-size" class="meta-tag">0 KB</span>
              <span id="inspector-dim" class="meta-tag">0x0 pt</span>
              <span id="inspector-text" class="meta-tag">Text Layer</span>
            </div>
            <div id="inspector-title" class="inspector-subtext"></div>
          </div>
        </div>

        <!-- 1. Merge Pane -->
        <div id="pane-merge" class="tool-pane active">
          <h3>Gabungkan File PDF (Merge)</h3>
          <p class="pane-desc">Satukan beberapa dokumen PDF menjadi satu berkas secara berurutan.</p>
          <div class="dropzone" id="dropzone-merge">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> atau tarik & letakkan beberapa file PDF ke sini</p>
            <input type="file" id="input-merge" multiple accept="application/pdf" class="file-input">
          </div>
          <div id="list-merge" class="file-list"></div>
          <div class="option-row">
            <label for="filename-merge">Nama File Hasil:</label>
            <input type="text" id="filename-merge" class="text-input" placeholder="merged_document.pdf" value="merged_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-merge" class="btn btn-primary" disabled>Gabungkan Dokumen</button>
            <button id="btn-clear-merge" class="btn btn-secondary hidden">Kosongkan Daftar</button>
          </div>
        </div>

        <!-- 2. Split Pane -->
        <div id="pane-split" class="tool-pane">
          <h3>Pisahkan Dokumen (Split)</h3>
          <p class="pane-desc">Ekstrak rentang halaman tertentu atau pisahkan setiap halaman menjadi file terpisah.</p>
          <div class="dropzone" id="dropzone-split">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF yang ingin dipisahkan</p>
            <input type="file" id="input-split" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-split" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="split-ranges">Rentang Halaman:</label>
            <input type="text" id="split-ranges" class="text-input" placeholder="contoh: 1-2, 3-5 (kosongkan untuk memecah per halaman)">
          </div>
          <p id="split-helper" class="helper-text hidden"></p>
          <div class="option-row">
            <label for="filename-split">Nama File ZIP:</label>
            <input type="text" id="filename-split" class="text-input" placeholder="split_document.zip">
          </div>
          <div class="action-bar">
            <button id="btn-run-split" class="btn btn-primary" disabled>Pisahkan & Unduh ZIP</button>
          </div>
        </div>

        <!-- 3. Compress Pane -->
        <div id="pane-compress" class="tool-pane">
          <h3>Kompres PDF (Compress)</h3>
          <p class="pane-desc">Perkecil ukuran dokumen melalui optimasi aliran data dan font tanpa menurunkan keterbacaan.</p>
          <div class="dropzone" id="dropzone-compress">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF untuk dikompresi</p>
            <input type="file" id="input-compress" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-compress" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="compress-quality">Tingkat Optimasi:</label>
            <select id="compress-quality" class="select-input">
              <option value="medium" selected>Standar (Seimbang antara ukuran & kualitas visual)</option>
              <option value="high">Maksimal (Pengurangan ukuran paling agresif)</option>
              <option value="low">Ringan (Optimasi lossless tanpa kompresi visual)</option>
            </select>
          </div>
          <div class="option-row">
            <label for="filename-compress">Nama File Hasil:</label>
            <input type="text" id="filename-compress" class="text-input" placeholder="compressed_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-compress" class="btn btn-primary" disabled>Kompres PDF</button>
          </div>
        </div>

        <!-- 4. Rotate Pane -->
        <div id="pane-rotate" class="tool-pane">
          <h3>Putar Halaman (Rotate)</h3>
          <p class="pane-desc">Putar rotasi orientasi seluruh halaman sebesar 90, 180, atau 270 derajat.</p>
          <div class="dropzone" id="dropzone-rotate">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF yang akan diputar</p>
            <input type="file" id="input-rotate" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-rotate" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label>Sudut Putaran:</label>
            <div class="btn-group">
              <button class="btn btn-secondary active" data-angle="90">90° Searah Jarum Jam</button>
              <button class="btn btn-secondary" data-angle="180">180°</button>
              <button class="btn btn-secondary" data-angle="270">270°</button>
            </div>
          </div>
          <div class="option-row">
            <label for="filename-rotate">Nama File Hasil:</label>
            <input type="text" id="filename-rotate" class="text-input" placeholder="rotated_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-rotate" class="btn btn-primary" disabled>Terapkan Rotasi</button>
          </div>
        </div>

        <!-- 5. Reorder Pane -->
        <div id="pane-reorder" class="tool-pane">
          <h3>Susun Urutan Halaman (Reorder)</h3>
          <p class="pane-desc">Atur ulang urutan halaman dengan menuliskan urutan nomor yang diinginkan.</p>
          <div class="dropzone" id="dropzone-reorder">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF untuk disusun ulang</p>
            <input type="file" id="input-reorder" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-reorder" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="reorder-seq">Urutan Halaman Baru:</label>
            <input type="text" id="reorder-seq" class="text-input" placeholder="contoh: 3, 1, 2, 4">
          </div>
          <p id="reorder-helper" class="helper-text hidden"></p>
          <div class="option-row">
            <label for="filename-reorder">Nama File Hasil:</label>
            <input type="text" id="filename-reorder" class="text-input" placeholder="reordered_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-reorder" class="btn btn-primary" disabled>Simpan Urutan Baru</button>
          </div>
        </div>

        <!-- 6. Delete Pages Pane -->
        <div id="pane-delete-pages" class="tool-pane">
          <h3>Hapus Halaman Tertentu</h3>
          <p class="pane-desc">Buang halaman yang tidak dibutuhkan dari berkas PDF.</p>
          <div class="dropzone" id="dropzone-delete-pages">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF</p>
            <input type="file" id="input-delete-pages" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-delete-pages" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="delete-pages-input">Halaman yang Dihapus:</label>
            <input type="text" id="delete-pages-input" class="text-input" placeholder="contoh: 2, 4 (nomor halaman mulai dari 1)">
          </div>
          <p id="delete-pages-helper" class="helper-text hidden"></p>
          <div class="option-row">
            <label for="filename-delete-pages">Nama File Hasil:</label>
            <input type="text" id="filename-delete-pages" class="text-input" placeholder="modified_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-delete-pages" class="btn btn-primary" disabled>Hapus Halaman Terpilih</button>
          </div>
        </div>

        <!-- 7. Extract Pages Pane -->
        <div id="pane-extract-pages" class="tool-pane">
          <h3>Ekstrak Halaman ke Dokumen Baru</h3>
          <p class="pane-desc">Ambil beberapa halaman tertentu dan simpan ke file PDF baru terpisah.</p>
          <div class="dropzone" id="dropzone-extract-pages">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF</p>
            <input type="file" id="input-extract-pages" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-extract-pages" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="extract-pages-input">Halaman yang Diekstrak:</label>
            <input type="text" id="extract-pages-input" class="text-input" placeholder="contoh: 1, 3, 5">
          </div>
          <p id="extract-pages-helper" class="helper-text hidden"></p>
          <div class="option-row">
            <label for="filename-extract-pages">Nama File Hasil:</label>
            <input type="text" id="filename-extract-pages" class="text-input" placeholder="extracted_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-extract-pages" class="btn btn-primary" disabled>Ekstrak Halaman</button>
          </div>
        </div>

        <!-- 8. Watermark Pane -->
        <div id="pane-watermark" class="tool-pane">
          <h3>Beri Watermark Teks</h3>
          <p class="pane-desc">Sematkan stempel teks semi-transparan di setiap halaman dokumen.</p>
          <div class="dropzone" id="dropzone-watermark">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF untuk diberi watermark</p>
            <input type="file" id="input-watermark" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-watermark" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="watermark-text">Teks Watermark:</label>
            <input type="text" id="watermark-text" class="text-input" placeholder="contoh: RAHASIA / DRAF" value="RAHASIA">
          </div>
          <div class="option-row">
            <label for="watermark-opacity">Tingkat Transparansi:</label>
            <select id="watermark-opacity" class="select-input">
              <option value="0.15">Tipis (15%)</option>
              <option value="0.3" selected>Standar (30%)</option>
              <option value="0.5">Sedang (50%)</option>
              <option value="0.75">Tebal (75%)</option>
            </select>
            <label for="watermark-size" style="min-width: 90px; margin-left: 10px;">Ukuran Font:</label>
            <input type="number" id="watermark-size" class="text-input" style="max-width: 90px;" value="36" min="12" max="100">
          </div>
          <div class="option-row">
            <label for="filename-watermark">Nama File Hasil:</label>
            <input type="text" id="filename-watermark" class="text-input" placeholder="watermarked_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-watermark" class="btn btn-primary" disabled>Terapkan Watermark</button>
          </div>
        </div>

        <!-- 9. Page Numbers Pane -->
        <div id="pane-page-numbers" class="tool-pane">
          <h3>Tambah Nomor Halaman</h3>
          <p class="pane-desc">Sisipkan penomoran halaman otomatis di bagian bawah dokumen.</p>
          <div class="dropzone" id="dropzone-page-numbers">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF</p>
            <input type="file" id="input-page-numbers" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-page-numbers" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="pagenum-fmt">Format Penomoran:</label>
            <input type="text" id="pagenum-fmt" class="text-input" value="Halaman {page} dari {total}">
          </div>
          <div class="preset-chips">
            <span class="preset-chip" data-fmt="Halaman {page} dari {total}">Halaman {page} dari {total}</span>
            <span class="preset-chip" data-fmt="{page} / {total}">{page} / {total}</span>
            <span class="preset-chip" data-fmt="Page {page} of {total}">Page {page} of {total}</span>
            <span class="preset-chip" data-fmt="{page}">Hanya Angka ({page})</span>
          </div>
          <div class="option-row">
            <label for="filename-page-numbers">Nama File Hasil:</label>
            <input type="text" id="filename-page-numbers" class="text-input" placeholder="numbered_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-page-numbers" class="btn btn-primary" disabled>Sisipkan Nomor Halaman</button>
          </div>
        </div>

        <!-- 10. Metadata Pane -->
        <div id="pane-metadata" class="tool-pane">
          <h3>Properti Metadata Dokumen</h3>
          <p class="pane-desc">Periksa dan ubah metadata PDF (Judul, Penulis, Subjek, Kata Kunci).</p>
          <div class="dropzone" id="dropzone-metadata">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF</p>
            <input type="file" id="input-metadata" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-metadata" class="selected-file-card hidden"></div>
          <div class="meta-form-grid">
            <div class="form-group">
              <label for="meta-title">Judul Dokumen:</label>
              <input type="text" id="meta-title" class="text-input" placeholder="Judul Dokumen">
            </div>
            <div class="form-group">
              <label for="meta-author">Penulis / Author:</label>
              <input type="text" id="meta-author" class="text-input" placeholder="Nama Penulis">
            </div>
            <div class="form-group">
              <label for="meta-subject">Subjek / Keterangan:</label>
              <input type="text" id="meta-subject" class="text-input" placeholder="Subjek Dokumen">
            </div>
            <div class="form-group">
              <label for="meta-keywords">Kata Kunci (Keywords):</label>
              <input type="text" id="meta-keywords" class="text-input" placeholder="tag, dokumen, dipisah koma">
            </div>
          </div>
          <div class="option-row">
            <label for="filename-metadata">Nama File Hasil:</label>
            <input type="text" id="filename-metadata" class="text-input" placeholder="updated_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-metadata" class="btn btn-primary" disabled>Simpan Metadata</button>
          </div>
        </div>

        <!-- 11. PDF to Images Pane -->
        <div id="pane-pdf2img" class="tool-pane">
          <h3>Render PDF ke Gambar</h3>
          <p class="pane-desc">Ubah setiap halaman dokumen menjadi berkas gambar PNG beresolusi tinggi dalam arsip ZIP.</p>
          <div class="dropzone" id="dropzone-pdf2img">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF</p>
            <input type="file" id="input-pdf2img" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-pdf2img" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="pdf2img-dpi">Resolusi Render (DPI):</label>
            <select id="pdf2img-dpi" class="select-input">
              <option value="150" selected>150 DPI (Standar Kualitas Seimbang)</option>
              <option value="300">300 DPI (Kualitas Cetak / Print)</option>
              <option value="72">72 DPI (Layar / Ringan)</option>
            </select>
          </div>
          <div class="option-row">
            <label for="filename-pdf2img">Nama File ZIP:</label>
            <input type="text" id="filename-pdf2img" class="text-input" placeholder="document_images.zip">
          </div>
          <div class="action-bar">
            <button id="btn-run-pdf2img" class="btn btn-primary" disabled>Render & Unduh ZIP</button>
          </div>
        </div>

        <!-- 12. Images to PDF Pane -->
        <div id="pane-img2pdf" class="tool-pane">
          <h3>Susun Gambar ke Dokumen PDF</h3>
          <p class="pane-desc">Gabungkan koleksi gambar JPG, PNG, atau WebP menjadi satu dokumen PDF rapi.</p>
          <div class="dropzone" id="dropzone-img2pdf">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih gambar</strong> (bisa pilih beberapa file sekaligus)</p>
            <input type="file" id="input-img2pdf" multiple accept="image/*" class="file-input">
          </div>
          <div id="list-img2pdf" class="file-list"></div>
          <div class="option-row">
            <label for="filename-img2pdf">Nama File Hasil:</label>
            <input type="text" id="filename-img2pdf" class="text-input" placeholder="images_assembled.pdf" value="images_assembled.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-img2pdf" class="btn btn-primary" disabled>Bangun Dokumen PDF</button>
            <button id="btn-clear-img2pdf" class="btn btn-secondary hidden">Kosongkan Daftar</button>
          </div>
        </div>

        <!-- 13. Extract Text Pane -->
        <div id="pane-text" class="tool-pane">
          <h3>Ekstrak Lapisan Teks</h3>
          <p class="pane-desc">Ekstrak teks digital asli dari dokumen PDF langsung di memori lokal.</p>
          <div class="dropzone" id="dropzone-text">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> file PDF</p>
            <input type="file" id="input-text" accept="application/pdf" class="file-input">
          </div>
          <div id="selected-text" class="selected-file-card hidden"></div>
          <div class="action-bar">
            <button id="btn-run-text" class="btn btn-primary" disabled>Ekstrak Teks</button>
            <button id="btn-copy-text" class="btn btn-secondary hidden">Salin ke Clipboard</button>
          </div>
          <textarea id="text-output" class="text-output-area" readonly placeholder="Hasil teks yang diekstrak akan ditampilkan di sini..."></textarea>
        </div>

        <!-- 14. Local OCR Pane -->
        <div id="pane-ocr" class="tool-pane">
          <h3>Local OCR (Searchable PDF)</h3>
          <p class="pane-desc">Kenali teks dari pindaian (scan) atau foto dokumen untuk membuat berkas PDF yang dapat dicari dan disalin teksnya.</p>
          <div class="dropzone" id="dropzone-ocr">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> pindaian PDF atau gambar dokumen</p>
            <input type="file" id="input-ocr" accept="application/pdf,image/*" class="file-input">
          </div>
          <div id="selected-ocr" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="ocr-lang">Bahasa Pengenalan:</label>
            <select id="ocr-lang" class="select-input">
              <option value="eng+ind" selected>Bahasa Indonesia & Inggris (eng+ind)</option>
              <option value="ind">Bahasa Indonesia saja (ind)</option>
              <option value="eng">Bahasa Inggris saja (eng)</option>
            </select>
          </div>
          <div class="option-row">
            <label for="filename-ocr">Nama File Searchable:</label>
            <input type="text" id="filename-ocr" class="text-input" placeholder="searchable_document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-ocr" class="btn btn-primary" disabled>Jalankan Local OCR</button>
          </div>
        </div>

        <!-- 15. Office to PDF Pane -->
        <div id="pane-office" class="tool-pane">
          <h3>Konverter Word ke PDF (DOCX &rarr; PDF)</h3>
          <p class="pane-desc">Konversi berkas Microsoft Word (.docx) menjadi dokumen PDF secara lokal tanpa dependensi cloud.</p>
          <div class="dropzone" id="dropzone-office">
            <div class="drop-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            </div>
            <p><strong>Klik untuk memilih</strong> berkas Word (.docx)</p>
            <input type="file" id="input-office" accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document" class="file-input">
          </div>
          <div id="selected-office" class="selected-file-card hidden"></div>
          <div class="option-row">
            <label for="filename-office">Nama File Hasil:</label>
            <input type="text" id="filename-office" class="text-input" placeholder="document.pdf">
          </div>
          <div class="action-bar">
            <button id="btn-run-office" class="btn btn-primary" disabled>Konversi ke PDF</button>
          </div>
        </div>
      </div>
    </section>

    <!-- TAB 2: AGENT ORCHESTRATOR -->
    <section id="tab-agent" class="tab-content">
      <div class="agent-header">
        <h2>AI Agent Orchestrator</h2>
        <p class="subtitle">Otomasi alur kerja multi-tahap melalui instruksi bahasa alami terstruktur, validasi DAG deterministik, dan eksekusi lokal yang terverifikasi.</p>
      </div>

      <div class="agent-command-box card">
        <div class="option-row" style="margin-bottom: 14px;">
          <label for="agent-working-dir" style="font-size: 13px; font-weight: 500; min-width: 120px;">Direktori Kerja:</label>
          <input type="text" id="agent-working-dir" class="text-input" placeholder="Direktori aktif (.) atau path lengkap (contoh: C:\Users\...)" value=".">
        </div>
        <label for="agent-prompt" class="prompt-label">Instruksi Alur Kerja:</label>
        <div class="input-wrapper">
          <textarea id="agent-prompt" class="prompt-input" rows="3" placeholder="contoh: Gabungkan semua PDF di folder ini, urutkan berdasarkan nama file, kemudian kompres hasilnya."></textarea>
          <button id="btn-generate-plan" class="btn btn-primary btn-plan">
            Susun Rencana
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
          </button>
        </div>
        <div class="prompt-chips">
          <span class="chip" data-prompt="Gabungkan semua PDF di folder ini, urutkan berdasarkan nama file, kemudian kompres hasilnya.">Gabung & Kompres Folder</span>
          <span class="chip" data-prompt="Cari semua PDF lebih dari 20 MB, kompres, dan simpan hasilnya ke folder Compressed.">Filter > 20MB & Kompres</span>
          <span class="chip" data-prompt="Beri watermark 'RAHASIA' ke semua dokumen di folder ini.">Beri Watermark 'RAHASIA'</span>
          <span class="chip" data-prompt="Beri nomor halaman pada semua PDF di folder ini.">Sematkan Nomor Halaman</span>
          <span class="chip" data-prompt="Ubah dokumen document.docx ke PDF.">Konversi DOCX ke PDF</span>
        </div>
      </div>

      <!-- Plan Preview Area -->
      <div id="plan-container" class="plan-card card hidden">
        <div class="plan-header">
          <div>
            <h3>Tahapan Eksekusi Terencana (DAG Pipeline)</h3>
            <p id="plan-summary" class="plan-summary-text"></p>
          </div>
          <div class="plan-actions">
            <button id="btn-execute-plan" class="btn btn-success">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"/></svg>
              Jalankan Rencana
            </button>
          </div>
        </div>

        <div id="plan-steps-list" class="steps-timeline"></div>
        <div id="execution-result-card" class="execution-result-card hidden"></div>
      </div>
    </section>

    <!-- TAB 3: AUDIT LOG -->
    <section id="tab-history" class="tab-content">
      <div class="history-header">
        <h2>Zero-Content Audit History</h2>
        <p class="subtitle">Catatan audit metadata operasional. Isi teks dan konten dokumen tidak pernah dicatat demi menjaga privasi penuh.</p>
      </div>
      <div class="card history-card">
        <table class="audit-table">
          <thead>
            <tr>
              <th>Waktu</th>
              <th>Operasi</th>
              <th>File Input</th>
              <th>File Output</th>
              <th>Durasi</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody id="audit-table-body">
            <tr><td colspan="6" class="text-secondary">Memuat data audit...</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- TAB 4: SYSTEM STATUS -->
    <section id="tab-system" class="tab-content">
      <div class="system-header">
        <h2>Status Sistem & Lingkungan</h2>
        <p class="subtitle">Parameter isolasi air-gap, batas sandbox direktori, dan deteksi mesin pemroses dokumen.</p>
      </div>
      <div class="system-grid">
        <div class="card">
          <h4>Keamanan & Jaringan</h4>
          <div class="status-item"><span class="label">Status Air-Gap:</span> <span id="sys-airgap" class="badge badge-success">AKTIF (100% Offline)</span></div>
          <div class="status-item"><span class="label">Koneksi Cloud AI:</span> <span id="sys-cloud" class="badge badge-neutral">DIBLOKIR (Air-Gap Guard)</span></div>
        </div>
        <div class="card">
          <h4>Mesin Pemroses Deterministic</h4>
          <div class="status-item"><span class="label">Engine PyMuPDF:</span> <span id="sys-pymupdf" class="val">Mendeteksi...</span></div>
          <div class="status-item"><span class="label">Local OCR (Tesseract):</span> <span id="sys-ocr" class="val">Mendeteksi...</span></div>
          <div class="status-item"><span class="label">Konverter Word Lokal:</span> <span id="sys-office" class="val">Mendeteksi...</span></div>
        </div>
        <div class="card full-width">
          <h4>Batas Keamanan Sandbox</h4>
          <div class="status-item"><span class="label">Workspace Root:</span> <code id="sys-workspace" class="val">Mendeteksi...</code></div>
          <div class="status-item"><span class="label">Direktori Izin Akses:</span> <div id="sys-allowed-roots" class="code-list"></div></div>
        </div>
      </div>
    </section>
  </main>

  <!-- Destructive Action Confirmation Modal -->
  <div id="modal-confirm" class="modal-overlay hidden">
    <div class="modal-box">
      <div class="modal-header-row">
        <div class="modal-icon warning">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
        </div>
        <div>
          <h3>Konfirmasi Tindakan Permanen</h3>
          <p class="modal-subtitle">Perubahan pada berkas membutuhkan otorisasi Anda.</p>
        </div>
      </div>
      <p id="modal-desc" style="color: var(--text-secondary); font-size: 13px; margin-bottom: 20px; line-height: 1.5;">Alur kerja ini mengandung tindakan permanen yang memerlukan konfirmasi Anda sebelum dieksekusi.</p>
      <div class="modal-actions">
        <button id="btn-modal-cancel" class="btn btn-secondary">Batal</button>
        <button id="btn-modal-proceed" class="btn btn-danger">Konfirmasi & Eksekusi</button>
      </div>
    </div>
  </div>

  <!-- Universal Save & Download Confirmation Modal -->
  <div id="modal-save-confirm" class="modal-overlay hidden">
    <div class="modal-box modal-save-box">
      <div class="modal-header-row">
        <div class="modal-icon save-icon">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>
        </div>
        <div>
          <h3>Konfirmasi Simpan Dokumen</h3>
          <p class="modal-subtitle">Tinjau dan sesuaikan nama file sebelum disimpan ke penyimpanan lokal Anda.</p>
        </div>
      </div>
      <div class="save-meta-card">
        <div class="save-meta-row">
          <span class="save-meta-label">Ukuran Dokumen:</span>
          <strong id="save-modal-size">0 KB</strong>
        </div>
        <div class="save-meta-row">
          <span class="save-meta-label">Keamanan & Privasi:</span>
          <span class="badge badge-success">Local Air-Gapped (100% Luring)</span>
        </div>
      </div>
      <div class="form-group" style="margin-top: 16px;">
        <label for="save-modal-filename" style="font-weight: 500;">Nama File Simpan:</label>
        <input type="text" id="save-modal-filename" class="text-input text-input-lg" placeholder="nama_dokumen.pdf">
        <p class="helper-text" style="margin-top: 6px; margin-bottom: 0;">Ekstensi file akan dipertahankan secara otomatis.</p>
      </div>
      <div class="modal-actions">
        <button id="btn-save-modal-cancel" class="btn btn-secondary">Batal</button>
        <button id="btn-save-modal-confirm" class="btn btn-primary">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          Simpan & Unduh
        </button>
      </div>
    </div>
  </div>

  <!-- Floating Toast Notification Container -->
  <div id="toast-container" class="toast-container"></div>

  <script src="/static/app.js?v=3.0"></script>
</body>
</html>

```

---

## 2. FILE: backend/app/static/styles.css

```css
/* ZEROo Local Document Agent — Obsidian Studio Design System */
/* Crafted with strict Anti-AI-Slop principles: Purposeful, High-Craft, Accessible, and Tactile */

:root {
  /* Color Palette — Deep Obsidian & Zinc Studio */
  --bg-canvas: #09090b;
  --bg-surface: #111115;
  --bg-surface-elevated: #18181d;
  --bg-surface-hover: #212127;
  --bg-surface-active: #282830;
  
  --border-subtle: rgba(255, 255, 255, 0.07);
  --border-default: rgba(255, 255, 255, 0.12);
  --border-active: rgba(255, 255, 255, 0.22);
  --border-focus: #3b82f6;

  --text-primary: #f8fafc;
  --text-secondary: #94a3b8;
  --text-tertiary: #64748b;
  --text-inverse: #09090b;

  /* Functional Accents */
  --accent-primary: #2563eb;
  --accent-primary-hover: #1d4ed8;
  --accent-primary-subtle: rgba(37, 99, 235, 0.12);
  
  --accent-success: #10b981;
  --accent-success-hover: #059669;
  --accent-success-subtle: rgba(16, 185, 129, 0.12);

  --accent-warning: #f59e0b;
  --accent-warning-hover: #d97706;
  --accent-warning-subtle: rgba(245, 158, 11, 0.12);

  --accent-danger: #ef4444;
  --accent-danger-hover: #dc2626;
  --accent-danger-subtle: rgba(239, 68, 68, 0.12);

  /* Radius Tokens */
  --radius-xs: 4px;
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-xl: 16px;

  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
  --shadow-card: 0 4px 20px -2px rgba(0, 0, 0, 0.45);
  --shadow-modal: 0 24px 60px -12px rgba(0, 0, 0, 0.75);

  /* Typography */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', "SF Mono", Menlo, Consolas, monospace;
}

/* Base Reset */
*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  background-color: var(--bg-canvas);
  color: var(--text-primary);
  font-family: var(--font-sans);
  line-height: 1.5;
  font-size: 13.5px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  min-height: 100vh;
}

::selection {
  background-color: rgba(37, 99, 235, 0.35);
  color: #ffffff;
}

/* Custom Scrollbar */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.14);
  border-radius: var(--radius-xs);
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.24);
}

/* Header Bar */
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 28px;
  background-color: var(--bg-surface);
  border-bottom: 1px solid var(--border-subtle);
  position: sticky;
  top: 0;
  z-index: 100;
  backdrop-filter: blur(12px);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-badge {
  background: linear-gradient(135deg, #1e293b, #0f172a);
  border: 1px solid var(--border-default);
  color: #ffffff;
  font-family: var(--font-mono);
  font-weight: 700;
  font-size: 12px;
  padding: 3px 8px;
  border-radius: var(--radius-sm);
  letter-spacing: 0.5px;
}

.brand-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.01em;
}

.privacy-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  background-color: var(--accent-success-subtle);
  color: var(--accent-success);
  border: 1px solid rgba(16, 185, 129, 0.25);
  padding: 3px 10px;
  border-radius: 9999px;
  font-weight: 500;
  font-family: var(--font-mono);
}

.privacy-pill .dot {
  width: 6px;
  height: 6px;
  background-color: var(--accent-success);
  border-radius: 50%;
}

/* Nav Tabs */
.nav-tabs {
  display: flex;
  gap: 4px;
  background-color: rgba(255, 255, 255, 0.03);
  padding: 3px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
}

.nav-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: transparent;
  border: none;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 500;
  padding: 6px 14px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}

.nav-tab:hover {
  color: var(--text-primary);
  background-color: rgba(255, 255, 255, 0.05);
}

.nav-tab.active {
  background-color: var(--bg-surface-elevated);
  color: var(--text-primary);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--border-default);
}

.nav-tab svg {
  opacity: 0.75;
}
.nav-tab.active svg {
  opacity: 1;
  color: var(--accent-primary);
}

/* Main Layout */
.app-main {
  max-width: 1040px;
  margin: 32px auto 60px auto;
  padding: 0 24px;
}

.tab-content {
  display: none;
}
.tab-content.active {
  display: block;
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(4px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Headers */
.toolbox-header, .agent-header, .history-header, .system-header {
  margin-bottom: 24px;
}

h2 {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--text-primary);
}

h3 {
  font-size: 16px;
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--text-primary);
  margin-bottom: 4px;
}

h4 {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.subtitle {
  color: var(--text-secondary);
  font-size: 13px;
  margin-top: 4px;
  line-height: 1.5;
}

/* Cards */
.card {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  padding: 24px;
  margin-bottom: 20px;
  box-shadow: var(--shadow-card);
}

/* --- Toolbox Category Filters --- */
.tool-category-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}

.cat-filter-btn {
  background: transparent;
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  padding: 5px 12px;
  border-radius: 9999px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
}

.cat-filter-btn:hover {
  background-color: var(--bg-surface-hover);
  color: var(--text-primary);
  border-color: var(--border-default);
}

.cat-filter-btn.active {
  background-color: var(--bg-surface-elevated);
  border-color: var(--border-active);
  color: var(--text-primary);
  font-weight: 600;
}

/* Toolbox Navigation Grid */
.toolbox-selector {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 8px;
  margin-bottom: 20px;
}

.tool-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  background-color: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  padding: 10px 14px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
  text-align: left;
}

.tool-btn svg {
  color: var(--text-tertiary);
  flex-shrink: 0;
  transition: color 0.15s ease;
}

.tool-btn:hover {
  border-color: var(--border-active);
  background-color: var(--bg-surface-hover);
  color: var(--text-primary);
}

.tool-btn:hover svg {
  color: var(--text-secondary);
}

.tool-btn.active {
  background-color: var(--bg-surface-elevated);
  border-color: var(--accent-primary);
  color: var(--text-primary);
  font-weight: 600;
  box-shadow: 0 0 0 1px var(--accent-primary);
}

.tool-btn.active svg {
  color: var(--accent-primary);
}

.tool-pane {
  display: none;
}
.tool-pane.active {
  display: block;
}

.pane-desc {
  color: var(--text-secondary);
  font-size: 13px;
  margin-bottom: 20px;
}

/* Modern tactile Dropzone */
.dropzone {
  border: 1.5px dashed var(--border-default);
  border-radius: var(--radius-lg);
  padding: 32px 20px;
  text-align: center;
  cursor: pointer;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.015), transparent);
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  position: relative;
  margin-bottom: 20px;
}

.dropzone:hover, .dropzone.dragover {
  border-color: var(--accent-primary);
  background-color: rgba(37, 99, 235, 0.04);
  transform: translateY(-1px);
}

.drop-icon {
  width: 44px;
  height: 44px;
  margin: 0 auto 12px auto;
  border-radius: var(--radius-md);
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-default);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  transition: all 0.2s ease;
}

.dropzone:hover .drop-icon, .dropzone.dragover .drop-icon {
  background-color: var(--accent-primary-subtle);
  border-color: rgba(37, 99, 235, 0.3);
  color: var(--accent-primary);
}

.dropzone p {
  color: var(--text-secondary);
  font-size: 13px;
}

.dropzone p strong {
  color: var(--text-primary);
  font-weight: 600;
}

.file-input {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}

/* File Lists */
.file-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}

.file-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: var(--bg-surface-elevated);
  padding: 10px 14px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  border: 1px solid var(--border-subtle);
  transition: border-color 0.15s ease;
}

.file-item:hover {
  border-color: var(--border-default);
}

.file-item-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.file-move-btn {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.file-move-btn:hover:not(:disabled) {
  border-color: var(--accent-primary);
  color: var(--text-primary);
  background: var(--bg-surface-hover);
}

.file-move-btn:disabled {
  opacity: 0.25;
  cursor: not-allowed;
}

/* Selected File Display Cards */
.selected-file-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-default);
  padding: 12px 16px;
  border-radius: var(--radius-md);
  margin-bottom: 20px;
  font-size: 13px;
}

.selected-file-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.selected-file-meta {
  color: var(--text-secondary);
  font-size: 11.5px;
  font-family: var(--font-mono);
  margin-top: 2px;
}

.file-remove-btn {
  background: transparent;
  border: 1px solid transparent;
  color: var(--text-tertiary);
  cursor: pointer;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s ease;
}

.file-remove-btn:hover {
  color: var(--accent-danger);
  background-color: var(--accent-danger-subtle);
  border-color: rgba(239, 68, 68, 0.25);
}

/* Option Rows & Form Layout */
.option-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 18px;
  flex-wrap: wrap;
}

.option-row label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  min-width: 140px;
}

.select-input, .text-input {
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-default);
  color: var(--text-primary);
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  font-size: 13px;
  font-family: var(--font-sans);
  outline: none;
  transition: all 0.15s ease;
}

.select-input:focus, .text-input:focus {
  border-color: var(--border-focus);
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25);
}

.text-input {
  flex: 1;
}

.text-input-lg {
  font-size: 13.5px;
  padding: 10px 14px;
  width: 100%;
}

.btn-group {
  display: flex;
  gap: 6px;
}

.text-output-area {
  width: 100%;
  height: 160px;
  background-color: var(--bg-canvas);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: 12px;
  padding: 14px;
  margin-top: 16px;
  outline: none;
  resize: vertical;
  line-height: 1.6;
}

.text-output-area:focus {
  border-color: var(--border-focus);
}

/* Buttons */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  border-radius: var(--radius-sm);
  cursor: pointer;
  border: 1px solid transparent;
  transition: all 0.15s ease;
  font-family: var(--font-sans);
  text-decoration: none;
}

.btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.btn-sm {
  padding: 5px 10px;
  font-size: 12px;
  border-radius: var(--radius-xs);
}

.btn-primary {
  background-color: var(--accent-primary);
  color: #ffffff;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.15), var(--shadow-sm);
}

.btn-primary:hover:not(:disabled) {
  background-color: var(--accent-primary-hover);
}

.btn-success {
  background-color: var(--accent-success);
  color: #ffffff;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.15), var(--shadow-sm);
}

.btn-success:hover:not(:disabled) {
  background-color: var(--accent-success-hover);
}

.btn-secondary {
  background-color: var(--bg-surface-elevated);
  border-color: var(--border-default);
  color: var(--text-primary);
}

.btn-secondary:hover:not(:disabled) {
  background-color: var(--bg-surface-hover);
  border-color: var(--border-active);
}

.btn-secondary.active {
  background-color: var(--accent-primary);
  color: #ffffff;
  border-color: var(--accent-primary);
}

.btn-danger {
  background-color: var(--accent-danger);
  color: #ffffff;
}

.btn-danger:hover:not(:disabled) {
  background-color: var(--accent-danger-hover);
}

/* Action Bars */
.action-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--border-subtle);
}

/* Agent Command Box */
.agent-command-box {
  background: var(--bg-surface);
}

.prompt-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.input-wrapper {
  display: flex;
  gap: 12px;
  margin-bottom: 14px;
}

.prompt-input {
  flex: 1;
  background-color: var(--bg-canvas);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  color: var(--text-primary);
  padding: 12px 14px;
  font-family: var(--font-sans);
  font-size: 13.5px;
  resize: vertical;
  min-height: 72px;
  outline: none;
  line-height: 1.5;
  transition: all 0.15s ease;
}

.prompt-input:focus {
  border-color: var(--border-focus);
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25);
}

.btn-plan {
  align-self: flex-end;
  height: 42px;
}

.prompt-chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.chip {
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  padding: 5px 12px;
  border-radius: 9999px;
  font-size: 11.5px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.chip:hover {
  border-color: var(--border-active);
  background-color: var(--bg-surface-hover);
  color: var(--text-primary);
}

/* Plan Preview Card (DAG Pipeline) */
.plan-card {
  margin-top: 20px;
  border-color: var(--border-default);
}

.plan-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--border-subtle);
  padding-bottom: 14px;
  margin-bottom: 18px;
}

.plan-summary-text {
  font-size: 12.5px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.steps-timeline {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.step-card {
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  padding: 12px 16px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  gap: 12px;
  transition: all 0.2s ease;
}

.step-badge {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: var(--radius-xs);
  background-color: rgba(255, 255, 255, 0.06);
  color: var(--text-secondary);
}

.step-card.completed {
  border-color: rgba(16, 185, 129, 0.3);
  background-color: rgba(16, 185, 129, 0.04);
}
.step-card.completed .step-badge {
  background-color: var(--accent-success-subtle);
  color: var(--accent-success);
}

.step-card.destructive .step-badge {
  background-color: var(--accent-warning-subtle);
  color: var(--accent-warning);
}

.step-card.active-running {
  border-color: var(--accent-primary);
  background-color: rgba(37, 99, 235, 0.06);
  box-shadow: 0 0 0 1px var(--accent-primary);
}

.step-card.failed {
  border-color: var(--accent-danger);
  background-color: var(--accent-danger-subtle);
}

.step-desc {
  flex: 1;
  font-size: 13px;
  color: var(--text-primary);
}

.step-status {
  font-size: 12px;
  color: var(--text-secondary);
  font-family: var(--font-mono);
}

.execution-result-card {
  margin-top: 18px;
  background-color: rgba(16, 185, 129, 0.06);
  border: 1px solid rgba(16, 185, 129, 0.3);
  padding: 16px;
  border-radius: var(--radius-md);
  font-size: 13px;
  color: var(--text-primary);
}

.execution-result-card.error-card {
  background-color: rgba(239, 68, 68, 0.06);
  border-color: rgba(239, 68, 68, 0.3);
  color: var(--accent-danger);
}

.agent-text-preview {
  margin-top: 14px;
  background-color: var(--bg-canvas);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  padding: 14px;
  max-height: 240px;
  overflow-y: auto;
  font-family: var(--font-mono);
  font-size: 12px;
  white-space: pre-wrap;
  color: var(--text-primary);
  line-height: 1.6;
}

.agent-output-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 14px;
  flex-wrap: wrap;
}

/* Document Inspector Card */
.doc-inspector {
  display: flex;
  gap: 18px;
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  padding: 16px;
  margin-bottom: 24px;
  align-items: center;
}

.inspector-thumb-box {
  width: 72px;
  height: 96px;
  background-color: #000;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.inspector-thumb-box img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.inspector-details {
  flex: 1;
}

.inspector-filename {
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
  margin-bottom: 8px;
  word-break: break-all;
}

.inspector-meta-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.meta-tag {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  font-family: var(--font-mono);
  font-size: 11px;
  padding: 3px 8px;
  border-radius: var(--radius-xs);
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.inspector-subtext {
  font-size: 12px;
  color: var(--text-tertiary);
}

.encrypted-warning-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: var(--radius-xs);
  background-color: var(--accent-danger-subtle);
  color: var(--accent-danger);
  border: 1px solid rgba(239, 68, 68, 0.3);
  font-weight: 500;
}

/* Metadata Form Grid */
.meta-form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 20px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-group label {
  font-size: 12.5px;
  color: var(--text-secondary);
}

.helper-text {
  font-size: 11.5px;
  color: var(--text-tertiary);
  margin-top: -10px;
  margin-bottom: 16px;
}

.preset-chips {
  display: flex;
  gap: 6px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.preset-chip {
  font-size: 11px;
  padding: 4px 10px;
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--text-secondary);
  transition: all 0.15s ease;
}

.preset-chip:hover {
  border-color: var(--accent-primary);
  color: var(--text-primary);
}

.status-badge-inline {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  background-color: var(--accent-primary-subtle);
  color: var(--accent-primary);
  border: 1px solid rgba(37, 99, 235, 0.25);
  margin-bottom: 16px;
}

/* Audit Table */
.audit-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.audit-table th {
  text-align: left;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-weight: 600;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.audit-table td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--border-subtle);
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--text-secondary);
}

.audit-table tr:hover td {
  background-color: rgba(255, 255, 255, 0.02);
  color: var(--text-primary);
}

/* System Grid */
.system-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.system-grid .full-width {
  grid-column: span 2;
}

.status-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-subtle);
  font-size: 13px;
}

.status-item:last-child {
  border-bottom: none;
}

.status-item .label {
  color: var(--text-secondary);
}

.status-item .val {
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--text-primary);
}

.badge {
  padding: 3px 8px;
  border-radius: 9999px;
  font-size: 11px;
  font-weight: 600;
  font-family: var(--font-mono);
}

.badge-success {
  background-color: var(--accent-success-subtle);
  color: var(--accent-success);
  border: 1px solid rgba(16, 185, 129, 0.25);
}

.badge-neutral {
  background-color: rgba(255, 255, 255, 0.06);
  color: var(--text-secondary);
}

.code-list {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--text-primary);
}

/* --- Modals --- */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.75);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: fadeIn 0.15s ease-out;
}

.modal-box {
  background-color: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xl);
  padding: 28px;
  max-width: 460px;
  width: calc(100% - 32px);
  box-shadow: var(--shadow-modal);
}

.modal-header-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}

.modal-icon {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.modal-icon.warning {
  background-color: var(--accent-warning-subtle);
  border: 1px solid rgba(245, 158, 11, 0.3);
  color: var(--accent-warning);
}

.modal-icon.save-icon {
  background-color: var(--accent-primary-subtle);
  border: 1px solid rgba(37, 99, 235, 0.3);
  color: var(--accent-primary);
}

.modal-subtitle {
  font-size: 12.5px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.save-meta-card {
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 12.5px;
}

.save-meta-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.save-meta-label {
  color: var(--text-secondary);
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 24px;
}

/* --- Floating Toast Notifications (Sonner-Grade) --- */
.toast-container {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-width: 380px;
  width: calc(100% - 40px);
  pointer-events: none;
}

.toast {
  pointer-events: auto;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  background-color: var(--bg-surface-elevated);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  padding: 12px 16px;
  box-shadow: var(--shadow-card);
  animation: toast-in 0.2s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  transition: all 0.2s ease;
}

.toast.toast-hiding {
  opacity: 0;
  transform: translateY(-6px) scale(0.97);
}

@keyframes toast-in {
  from {
    opacity: 0;
    transform: translateY(-8px) scale(0.96);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.toast-icon {
  margin-top: 1px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.toast-body {
  flex: 1;
}

.toast-title {
  font-weight: 600;
  font-size: 13px;
  color: var(--text-primary);
  margin-bottom: 2px;
}

.toast-msg {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.45;
  word-break: break-word;
}

.toast-close {
  background: transparent;
  border: none;
  color: var(--text-tertiary);
  cursor: pointer;
  padding: 0 2px;
  transition: color 0.15s ease;
  display: flex;
  align-items: center;
  justify-content: center;
}

.toast-close:hover {
  color: var(--text-primary);
}

.toast-success {
  border-left: 3px solid var(--accent-success);
}
.toast-success .toast-icon {
  color: var(--accent-success);
}

.toast-error {
  border-left: 3px solid var(--accent-danger);
}
.toast-error .toast-icon {
  color: var(--accent-danger);
}

.toast-warning {
  border-left: 3px solid var(--accent-warning);
}
.toast-warning .toast-icon {
  color: var(--accent-warning);
}

.toast-info {
  border-left: 3px solid var(--accent-primary);
}
.toast-info .toast-icon {
  color: var(--accent-primary);
}

/* Utilities */
.hidden {
  display: none !important;
}

/* Responsive */
@media (max-width: 768px) {
  .app-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
    padding: 12px 16px;
  }
  .toolbox-selector {
    grid-template-columns: 1fr 1fr;
  }
  .system-grid {
    grid-template-columns: 1fr;
  }
  .system-grid .full-width {
    grid-column: span 1;
  }
  .meta-form-grid {
    grid-template-columns: 1fr;
  }
}

```

---

## 3. FILE: backend/app/static/app.js

```javascript
// ZEROo Local Document Agent — Workstation Frontend Logic

document.addEventListener("DOMContentLoaded", () => {
  initNavigation();
  initDragAndDrop();
  initToolbox();
  initAgent();
  initAuditLog();
  initSystemHealth();
});

// --- Floating Toast Notifications ---
function showToast(message, type = "info", title = null) {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;

  const icons = {
    success: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`,
    error: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`,
    warning: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
    info: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>`
  };

  const defaultTitles = {
    success: "Berhasil",
    error: "Terjadi Kesalahan",
    warning: "Peringatan",
    info: "Informasi"
  };

  toast.innerHTML = `
    <div class="toast-icon">${icons[type] || icons.info}</div>
    <div class="toast-body">
      <div class="toast-title">${escapeHtml(title || defaultTitles[type] || "Notifikasi")}</div>
      <div class="toast-msg">${escapeHtml(message)}</div>
    </div>
    <button type="button" class="toast-close" title="Tutup">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
  `;

  const closeBtn = toast.querySelector(".toast-close");
  const dismiss = () => {
    toast.classList.add("toast-hiding");
    setTimeout(() => { toast.remove(); }, 200);
  };

  closeBtn.addEventListener("click", dismiss);
  container.appendChild(toast);

  setTimeout(dismiss, 4000);
}

// --- Universal Save & Download Confirmation Modal ---
function confirmAndDownloadBlob(blob, defaultFilename) {
  return new Promise((resolve, reject) => {
    const modal = document.getElementById("modal-save-confirm");
    const inputFilename = document.getElementById("save-modal-filename");
    const sizeEl = document.getElementById("save-modal-size");
    const btnCancel = document.getElementById("btn-save-modal-cancel");
    const btnConfirm = document.getElementById("btn-save-modal-confirm");

    if (!modal) {
      downloadBlob(blob, defaultFilename);
      resolve(defaultFilename);
      return;
    }

    inputFilename.value = defaultFilename;
    sizeEl.textContent = formatBytes(blob.size);
    modal.classList.remove("hidden");

    setTimeout(() => {
      inputFilename.focus();
      inputFilename.select();
    }, 50);

    const cleanup = () => {
      modal.classList.add("hidden");
      btnCancel.onclick = null;
      btnConfirm.onclick = null;
      inputFilename.onkeydown = null;
    };

    const handleConfirm = () => {
      let finalName = inputFilename.value.trim();
      if (!finalName) finalName = defaultFilename;

      const defaultExt = defaultFilename.includes(".") ? "." + defaultFilename.split(".").pop().toLowerCase() : "";
      if (defaultExt && !finalName.toLowerCase().endsWith(defaultExt)) {
        finalName += defaultExt;
      }

      cleanup();
      downloadBlob(blob, finalName);
      showToast(`File "${finalName}" berhasil disimpan ke perangkat lokal!`, "success", "Dokumen Tersimpan");
      resolve(finalName);
    };

    const handleCancel = () => {
      cleanup();
      showToast("Penyimpanan file dibatalkan.", "info", "Batal");
      reject(new Error("Canceled by user"));
    };

    btnConfirm.onclick = handleConfirm;
    btnCancel.onclick = handleCancel;

    inputFilename.onkeydown = (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        handleConfirm();
      } else if (e.key === "Escape") {
        e.preventDefault();
        handleCancel();
      }
    };
  });
}

// --- Error Message Parser ---
async function extractErrorMessage(res) {
  try {
    const data = await res.json();
    return data.detail || data.message || data.error || res.statusText || "Operasi gagal.";
  } catch {
    try {
      const txt = await res.text();
      return txt || res.statusText || "Operasi gagal.";
    } catch {
      return "Operasi gagal memproses respons server.";
    }
  }
}

// --- Navigation ---
function initNavigation() {
  const tabs = document.querySelectorAll(".nav-tab");
  const contents = document.querySelectorAll(".tab-content");

  tabs.forEach(tab => {
    tab.addEventListener("click", () => {
      tabs.forEach(t => t.classList.remove("active"));
      contents.forEach(c => c.classList.remove("active"));

      tab.classList.add("active");
      const targetId = `tab-${tab.dataset.tab}`;
      document.getElementById(targetId)?.classList.add("active");

      if (tab.dataset.tab === "history") loadAuditLog();
      if (tab.dataset.tab === "system") loadSystemHealth();
    });
  });
}

// --- Universal Drag & Drop Handlers ---
function initDragAndDrop() {
  const dropzones = document.querySelectorAll(".dropzone");

  dropzones.forEach(zone => {
    const input = zone.querySelector(".file-input");
    if (!input) return;

    zone.addEventListener("dragover", (e) => {
      e.preventDefault();
      zone.classList.add("dragover");
    });

    zone.addEventListener("dragleave", (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
    });

    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        input.files = e.dataTransfer.files;
        input.dispatchEvent(new Event("change"));
      }
    });
  });
}

// --- Selected File Card Helper ---
function renderSelectedFileCard(paneKey, file, meta = null, onClear = null) {
  const card = document.getElementById(`selected-${paneKey}`);
  if (!card) return;

  if (!file) {
    card.classList.add("hidden");
    card.innerHTML = "";
    return;
  }

  let metaText = formatBytes(file.size);
  if (meta && meta.page_count) {
    metaText += ` &bull; ${meta.page_count} Pages`;
  }

  card.innerHTML = `
    <div class="selected-file-info">
      <div style="width: 32px; height: 32px; border-radius: var(--radius-sm); background-color: var(--accent-primary-subtle); display: flex; align-items: center; justify-content: center; color: var(--accent-primary); flex-shrink: 0;">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
      </div>
      <div>
        <strong style="color: var(--text-primary); font-size: 13px;">${escapeHtml(file.name)}</strong>
        <div class="selected-file-meta">${metaText}</div>
      </div>
    </div>
    <button type="button" class="file-remove-btn" title="Hapus atau ganti file">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
  `;
  card.classList.remove("hidden");

  const removeBtn = card.querySelector(".file-remove-btn");
  removeBtn.addEventListener("click", () => {
    card.classList.add("hidden");
    card.innerHTML = "";
    inspectAndPreview(null);
    if (onClear) onClear();
  });
}

// --- Live Document Inspector & Preview ---
async function inspectAndPreview(file) {
  const inspector = document.getElementById("doc-inspector");
  const thumbImg = document.getElementById("inspector-thumb");
  const nameEl = document.getElementById("inspector-name");
  const pagesEl = document.getElementById("inspector-pages");
  const sizeEl = document.getElementById("inspector-size");
  const dimEl = document.getElementById("inspector-dim");
  const textEl = document.getElementById("inspector-text");
  const titleEl = document.getElementById("inspector-title");

  if (!file) {
    if (inspector) inspector.classList.add("hidden");
    if (thumbImg) thumbImg.src = "";
    return null;
  }

  nameEl.textContent = file.name;
  sizeEl.textContent = formatBytes(file.size);

  // Handle non-PDF image files
  if (file.type && file.type.startsWith("image/")) {
    pagesEl.textContent = "Berkas Gambar";
    textEl.textContent = "Bitmap Raster";
    titleEl.textContent = "Siap dirangkai atau diproses OCR";

    const reader = new FileReader();
    reader.onload = (e) => {
      thumbImg.src = e.target.result;
      thumbImg.parentElement.style.display = "flex";
      const img = new Image();
      img.onload = () => {
        dimEl.textContent = `${img.naturalWidth}×${img.naturalHeight} px`;
      };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
    inspector.classList.remove("hidden");
    return null;
  }

  // Handle DOCX files
  if (file.name.toLowerCase().endsWith(".docx")) {
    pagesEl.textContent = "Dokumen Word";
    dimEl.textContent = "Standar A4";
    textEl.textContent = "Formatted Document";
    titleEl.textContent = "Siap untuk konversi presisi tinggi ke PDF";
    thumbImg.parentElement.style.display = "none";
    inspector.classList.remove("hidden");
    return null;
  }

  // Handle PDF inspection via backend
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    inspector.classList.add("hidden");
    return null;
  }

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/toolbox/inspect", { method: "POST", body: formData });
    if (!res.ok) return null;
    const data = await res.json();

    nameEl.textContent = data.filename;
    pagesEl.textContent = `${data.page_count} Halaman`;
    sizeEl.textContent = formatBytes(data.size_bytes);

    if (data.dimensions) {
      dimEl.textContent = `${data.dimensions.width}×${data.dimensions.height} pt`;
    } else {
      dimEl.textContent = `Standar A4`;
    }

    if (data.is_encrypted) {
      textEl.innerHTML = `<span class="encrypted-warning-badge"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg> Terenkripsi Sandi</span>`;
    } else {
      textEl.textContent = data.has_text_layer ? "Text Layer Aktif" : "Raster / Scanned";
    }

    if (data.metadata?.title) {
      titleEl.textContent = `Judul: "${data.metadata.title}" ${data.metadata.author ? 'oleh ' + data.metadata.author : ''}`;
    } else {
      titleEl.textContent = "";
    }

    if (data.thumbnail) {
      thumbImg.src = data.thumbnail;
      thumbImg.parentElement.style.display = "flex";
    } else {
      thumbImg.parentElement.style.display = "none";
    }

    // Pre-fill metadata fields
    const metaTitle = document.getElementById("meta-title");
    const metaAuthor = document.getElementById("meta-author");
    const metaSubject = document.getElementById("meta-subject");
    const metaKeywords = document.getElementById("meta-keywords");
    if (metaTitle && data.metadata?.title) metaTitle.value = data.metadata.title;
    if (metaAuthor && data.metadata?.author) metaAuthor.value = data.metadata.author;
    if (metaSubject && data.metadata?.subject) metaSubject.value = data.metadata.subject;
    if (metaKeywords && data.metadata?.keywords) metaKeywords.value = data.metadata.keywords;

    inspector.classList.remove("hidden");
    return data;
  } catch (err) {
    console.warn("Inspector preview error:", err);
    return null;
  }
}

// --- Toolbox Panes & Operations ---
function initToolbox() {
  const toolBtns = document.querySelectorAll(".tool-btn");
  const panes = document.querySelectorAll(".tool-pane");
  const catBtns = document.querySelectorAll(".cat-filter-btn");

  // Category Filtering
  catBtns.forEach(cBtn => {
    cBtn.addEventListener("click", () => {
      catBtns.forEach(b => b.classList.remove("active"));
      cBtn.classList.add("active");
      const selectedCat = cBtn.dataset.category;

      toolBtns.forEach(btn => {
        if (selectedCat === "all" || btn.dataset.category === selectedCat) {
          btn.style.display = "flex";
        } else {
          btn.style.display = "none";
        }
      });
    });
  });

  toolBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      toolBtns.forEach(b => b.classList.remove("active"));
      panes.forEach(p => p.classList.remove("active"));

      btn.classList.add("active");
      const targetPane = document.getElementById(`pane-${btn.dataset.tool}`);
      targetPane?.classList.add("active");
    });
  });

  // 1. Merge
  const inputMerge = document.getElementById("input-merge");
  const listMerge = document.getElementById("list-merge");
  const btnRunMerge = document.getElementById("btn-run-merge");
  const btnClearMerge = document.getElementById("btn-clear-merge");
  const filenameMerge = document.getElementById("filename-merge");
  let mergeFiles = [];

  function updateMergeUI() {
    renderMultiFileList(
      mergeFiles,
      listMerge,
      (idx) => {
        mergeFiles.splice(idx, 1);
        updateMergeUI();
      },
      (idx) => {
        if (idx > 0) {
          const t = mergeFiles[idx];
          mergeFiles[idx] = mergeFiles[idx - 1];
          mergeFiles[idx - 1] = t;
          updateMergeUI();
        }
      },
      (idx) => {
        if (idx < mergeFiles.length - 1) {
          const t = mergeFiles[idx];
          mergeFiles[idx] = mergeFiles[idx + 1];
          mergeFiles[idx + 1] = t;
          updateMergeUI();
        }
      }
    );
    btnRunMerge.disabled = mergeFiles.length < 2;
    btnClearMerge.classList.toggle("hidden", mergeFiles.length === 0);
    if (mergeFiles[0]) inspectAndPreview(mergeFiles[0]);
    else inspectAndPreview(null);
  }

  inputMerge.addEventListener("change", (e) => {
    const newFiles = Array.from(e.target.files);
    mergeFiles = mergeFiles.concat(newFiles);
    inputMerge.value = "";
    updateMergeUI();
  });

  btnClearMerge.addEventListener("click", () => {
    mergeFiles = [];
    updateMergeUI();
    inspectAndPreview(null);
  });

  btnRunMerge.addEventListener("click", async () => {
    btnRunMerge.disabled = true;
    btnRunMerge.textContent = "Menggabungkan PDF...";
    const targetName = (filenameMerge?.value.trim()) || "merged_document.pdf";
    const formData = new FormData();
    mergeFiles.forEach(f => formData.append("files", f));

    try {
      const res = await fetch("/api/toolbox/merge", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Gagal menggabungkan: ${err.message}`, "error", "Merge Gagal");
      }
    } finally {
      btnRunMerge.disabled = false;
      btnRunMerge.textContent = "Merge Documents";
    }
  });

  // 2. Split
  const inputSplit = document.getElementById("input-split");
  const btnRunSplit = document.getElementById("btn-run-split");
  const splitHelper = document.getElementById("split-helper");
  const filenameSplit = document.getElementById("filename-split");
  let splitFile = null;

  inputSplit.addEventListener("change", async (e) => {
    splitFile = e.target.files[0];
    btnRunSplit.disabled = !splitFile;
    if (splitFile) {
      const meta = await inspectAndPreview(splitFile);
      renderSelectedFileCard("split", splitFile, meta, () => {
        splitFile = null;
        inputSplit.value = "";
        btnRunSplit.disabled = true;
        splitHelper.classList.add("hidden");
      });
      if (meta && meta.page_count) {
        splitHelper.textContent = `Dokumen memiliki ${meta.page_count} halaman. Kosongkan untuk memecah tiap halaman, atau masukkan range (contoh: 1-${Math.min(2, meta.page_count)}).`;
        splitHelper.classList.remove("hidden");
      }
      if (filenameSplit && !filenameSplit.value) {
        filenameSplit.value = `split_${splitFile.name.replace('.pdf', '')}.zip`;
      }
    }
  });

  btnRunSplit.addEventListener("click", async () => {
    btnRunSplit.disabled = true;
    btnRunSplit.textContent = "Memproses Pemisahan...";
    const ranges = document.getElementById("split-ranges").value.trim();
    const targetName = (filenameSplit?.value.trim()) || `split_${splitFile.name.replace('.pdf', '')}.zip`;
    const formData = new FormData();
    formData.append("file", splitFile);
    if (ranges) formData.append("ranges", ranges);

    try {
      const res = await fetch("/api/toolbox/split", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Gagal memisahkan: ${err.message}`, "error", "Split Gagal");
      }
    } finally {
      btnRunSplit.disabled = false;
      btnRunSplit.textContent = "Split & Download ZIP";
    }
  });

  // 3. Compress
  const inputCompress = document.getElementById("input-compress");
  const btnRunCompress = document.getElementById("btn-run-compress");
  const filenameCompress = document.getElementById("filename-compress");
  let compressFile = null;

  inputCompress.addEventListener("change", async (e) => {
    compressFile = e.target.files[0];
    btnRunCompress.disabled = !compressFile;
    if (compressFile) {
      const meta = await inspectAndPreview(compressFile);
      renderSelectedFileCard("compress", compressFile, meta, () => {
        compressFile = null;
        inputCompress.value = "";
        btnRunCompress.disabled = true;
      });
      if (filenameCompress && !filenameCompress.value) {
        filenameCompress.value = `compressed_${compressFile.name}`;
      }
    }
  });

  btnRunCompress.addEventListener("click", async () => {
    btnRunCompress.disabled = true;
    btnRunCompress.textContent = "Mengompresi PDF...";
    const quality = document.getElementById("compress-quality").value;
    const targetName = (filenameCompress?.value.trim()) || `compressed_${compressFile.name}`;
    const formData = new FormData();
    formData.append("file", compressFile);
    formData.append("quality", quality);

    try {
      const res = await fetch("/api/toolbox/compress", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const bytesSaved = res.headers.get("X-Bytes-Saved");
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
      if (bytesSaved && Number(bytesSaved) > 0) {
        showToast(`Optimasi selesai! Ruang dihemat: ${formatBytes(Number(bytesSaved))}`, "success", "Hasil Kompresi");
      }
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Kompresi gagal: ${err.message}`, "error", "Gagal Kompresi");
      }
    } finally {
      btnRunCompress.disabled = false;
      btnRunCompress.textContent = "Compress PDF";
    }
  });

  // 4. Rotate
  const inputRotate = document.getElementById("input-rotate");
  const btnRunRotate = document.getElementById("btn-run-rotate");
  const filenameRotate = document.getElementById("filename-rotate");
  let rotateFile = null;
  let selectedAngle = 90;

  document.querySelectorAll("[data-angle]").forEach(btn => {
    btn.addEventListener("click", (e) => {
      document.querySelectorAll("[data-angle]").forEach(b => b.classList.remove("active"));
      e.target.classList.add("active");
      selectedAngle = parseInt(e.target.dataset.angle);
    });
  });

  inputRotate.addEventListener("change", async (e) => {
    rotateFile = e.target.files[0];
    btnRunRotate.disabled = !rotateFile;
    if (rotateFile) {
      const meta = await inspectAndPreview(rotateFile);
      renderSelectedFileCard("rotate", rotateFile, meta, () => {
        rotateFile = null;
        inputRotate.value = "";
        btnRunRotate.disabled = true;
      });
      if (filenameRotate && !filenameRotate.value) {
        filenameRotate.value = `rotated_${rotateFile.name}`;
      }
    }
  });

  btnRunRotate.addEventListener("click", async () => {
    btnRunRotate.disabled = true;
    btnRunRotate.textContent = "Memutar Halaman...";
    const targetName = (filenameRotate?.value.trim()) || `rotated_${rotateFile.name}`;
    const formData = new FormData();
    formData.append("file", rotateFile);
    formData.append("degrees", selectedAngle);

    try {
      const res = await fetch("/api/toolbox/rotate", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Rotasi gagal: ${err.message}`, "error", "Rotasi Gagal");
      }
    } finally {
      btnRunRotate.disabled = false;
      btnRunRotate.textContent = "Rotate & Download";
    }
  });

  // 5. Reorder
  const inputReorder = document.getElementById("input-reorder");
  const btnRunReorder = document.getElementById("btn-run-reorder");
  const reorderSeqInput = document.getElementById("reorder-seq");
  const reorderHelper = document.getElementById("reorder-helper");
  const filenameReorder = document.getElementById("filename-reorder");
  let reorderFile = null;

  inputReorder.addEventListener("change", async (e) => {
    reorderFile = e.target.files[0];
    btnRunReorder.disabled = !reorderFile;
    if (reorderFile) {
      const meta = await inspectAndPreview(reorderFile);
      renderSelectedFileCard("reorder", reorderFile, meta, () => {
        reorderFile = null;
        inputReorder.value = "";
        btnRunReorder.disabled = true;
        reorderHelper.classList.add("hidden");
      });
      if (meta && meta.page_count) {
        const defaultSeq = Array.from({ length: meta.page_count }, (_, i) => i + 1).join(", ");
        reorderSeqInput.value = defaultSeq;
        reorderHelper.textContent = `Dokumen memiliki ${meta.page_count} halaman. Sesuaikan angka di atas untuk urutan baru.`;
        reorderHelper.classList.remove("hidden");
      }
      if (filenameReorder && !filenameReorder.value) {
        filenameReorder.value = `reordered_${reorderFile.name}`;
      }
    }
  });

  btnRunReorder.addEventListener("click", async () => {
    const seq = reorderSeqInput.value.trim();
    if (!seq) {
      showToast("Harap masukkan urutan nomor halaman (misal: 3, 1, 2).", "warning", "Input Diperlukan");
      return;
    }
    btnRunReorder.disabled = true;
    btnRunReorder.textContent = "Menyusun Halaman...";
    const targetName = (filenameReorder?.value.trim()) || `reordered_${reorderFile.name}`;
    const formData = new FormData();
    formData.append("file", reorderFile);
    formData.append("new_order", seq);

    try {
      const res = await fetch("/api/toolbox/reorder", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Penyusunan ulang gagal: ${err.message}`, "error", "Reorder Gagal");
      }
    } finally {
      btnRunReorder.disabled = false;
      btnRunReorder.textContent = "Reorder Pages";
    }
  });

  // 6. Delete Pages
  const inputDeletePages = document.getElementById("input-delete-pages");
  const btnRunDeletePages = document.getElementById("btn-run-delete-pages");
  const deleteHelper = document.getElementById("delete-pages-helper");
  const filenameDeletePages = document.getElementById("filename-delete-pages");
  let deleteFile = null;

  inputDeletePages.addEventListener("change", async (e) => {
    deleteFile = e.target.files[0];
    btnRunDeletePages.disabled = !deleteFile;
    if (deleteFile) {
      const meta = await inspectAndPreview(deleteFile);
      renderSelectedFileCard("delete-pages", deleteFile, meta, () => {
        deleteFile = null;
        inputDeletePages.value = "";
        btnRunDeletePages.disabled = true;
        deleteHelper.classList.add("hidden");
      });
      if (meta && meta.page_count) {
        deleteHelper.textContent = `Dokumen memiliki ${meta.page_count} halaman. Tentukan nomor halaman yang ingin dibuang (contoh: 2, 4).`;
        deleteHelper.classList.remove("hidden");
      }
      if (filenameDeletePages && !filenameDeletePages.value) {
        filenameDeletePages.value = `modified_${deleteFile.name}`;
      }
    }
  });

  btnRunDeletePages.addEventListener("click", async () => {
    const pages = document.getElementById("delete-pages-input").value.trim();
    if (!pages) {
      showToast("Harap masukkan nomor halaman yang ingin dihapus (contoh: 2, 4).", "warning", "Input Diperlukan");
      return;
    }
    btnRunDeletePages.disabled = true;
    btnRunDeletePages.textContent = "Menghapus Halaman...";
    const targetName = (filenameDeletePages?.value.trim()) || `modified_${deleteFile.name}`;
    const formData = new FormData();
    formData.append("file", deleteFile);
    formData.append("pages", pages);

    try {
      const res = await fetch("/api/toolbox/delete-pages", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Penghapusan halaman gagal: ${err.message}`, "error", "Gagal Hapus Halaman");
      }
    } finally {
      btnRunDeletePages.disabled = false;
      btnRunDeletePages.textContent = "Delete Pages";
    }
  });

  // 7. Extract Pages
  const inputExtractPages = document.getElementById("input-extract-pages");
  const btnRunExtractPages = document.getElementById("btn-run-extract-pages");
  const extractHelper = document.getElementById("extract-pages-helper");
  const filenameExtractPages = document.getElementById("filename-extract-pages");
  let extractFile = null;

  inputExtractPages.addEventListener("change", async (e) => {
    extractFile = e.target.files[0];
    btnRunExtractPages.disabled = !extractFile;
    if (extractFile) {
      const meta = await inspectAndPreview(extractFile);
      renderSelectedFileCard("extract-pages", extractFile, meta, () => {
        extractFile = null;
        inputExtractPages.value = "";
        btnRunExtractPages.disabled = true;
        extractHelper.classList.add("hidden");
      });
      if (meta && meta.page_count) {
        extractHelper.textContent = `Dokumen memiliki ${meta.page_count} halaman. Tentukan halaman untuk diekstrak (contoh: 1, 3).`;
        extractHelper.classList.remove("hidden");
      }
      if (filenameExtractPages && !filenameExtractPages.value) {
        filenameExtractPages.value = `extracted_${extractFile.name}`;
      }
    }
  });

  btnRunExtractPages.addEventListener("click", async () => {
    const pages = document.getElementById("extract-pages-input").value.trim();
    if (!pages) {
      showToast("Harap masukkan nomor halaman yang ingin diekstrak (contoh: 1, 3).", "warning", "Input Diperlukan");
      return;
    }
    btnRunExtractPages.disabled = true;
    btnRunExtractPages.textContent = "Mengekstrak Halaman...";
    const targetName = (filenameExtractPages?.value.trim()) || `extracted_${extractFile.name}`;
    const formData = new FormData();
    formData.append("file", extractFile);
    formData.append("pages", pages);

    try {
      const res = await fetch("/api/toolbox/extract-pages", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Ekstraksi gagal: ${err.message}`, "error", "Ekstraksi Halaman Gagal");
      }
    } finally {
      btnRunExtractPages.disabled = false;
      btnRunExtractPages.textContent = "Extract to New PDF";
    }
  });

  // 8. Watermark
  const inputWm = document.getElementById("input-watermark");
  const btnRunWm = document.getElementById("btn-run-watermark");
  const filenameWatermark = document.getElementById("filename-watermark");
  let wmFile = null;

  inputWm.addEventListener("change", async (e) => {
    wmFile = e.target.files[0];
    btnRunWm.disabled = !wmFile;
    if (wmFile) {
      const meta = await inspectAndPreview(wmFile);
      renderSelectedFileCard("watermark", wmFile, meta, () => {
        wmFile = null;
        inputWm.value = "";
        btnRunWm.disabled = true;
      });
      if (filenameWatermark && !filenameWatermark.value) {
        filenameWatermark.value = `watermarked_${wmFile.name}`;
      }
    }
  });

  btnRunWm.addEventListener("click", async () => {
    btnRunWm.disabled = true;
    btnRunWm.textContent = "Menerapkan Cap Air...";
    const text = document.getElementById("watermark-text").value || "CONFIDENTIAL";
    const opacity = document.getElementById("watermark-opacity")?.value || "0.3";
    const fontSize = document.getElementById("watermark-size")?.value || "36";
    const targetName = (filenameWatermark?.value.trim()) || `watermarked_${wmFile.name}`;
    const formData = new FormData();
    formData.append("file", wmFile);
    formData.append("text", text);
    formData.append("opacity", opacity);
    formData.append("font_size", fontSize);

    try {
      const res = await fetch("/api/toolbox/watermark", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Watermark gagal: ${err.message}`, "error", "Gagal Watermark");
      }
    } finally {
      btnRunWm.disabled = false;
      btnRunWm.textContent = "Apply Watermark";
    }
  });

  // 9. Page Numbers
  const inputPageNums = document.getElementById("input-page-numbers");
  const btnRunPageNums = document.getElementById("btn-run-page-numbers");
  const pageNumFmtInput = document.getElementById("pagenum-fmt");
  const filenamePageNumbers = document.getElementById("filename-page-numbers");
  let pageNumsFile = null;

  document.querySelectorAll(".preset-chip[data-fmt]").forEach(chip => {
    chip.addEventListener("click", () => {
      pageNumFmtInput.value = chip.dataset.fmt;
      showToast(`Format penomoran: ${chip.dataset.fmt}`, "info");
    });
  });

  inputPageNums.addEventListener("change", async (e) => {
    pageNumsFile = e.target.files[0];
    btnRunPageNums.disabled = !pageNumsFile;
    if (pageNumsFile) {
      const meta = await inspectAndPreview(pageNumsFile);
      renderSelectedFileCard("page-numbers", pageNumsFile, meta, () => {
        pageNumsFile = null;
        inputPageNums.value = "";
        btnRunPageNums.disabled = true;
      });
      if (filenamePageNumbers && !filenamePageNumbers.value) {
        filenamePageNumbers.value = `numbered_${pageNumsFile.name}`;
      }
    }
  });

  btnRunPageNums.addEventListener("click", async () => {
    btnRunPageNums.disabled = true;
    btnRunPageNums.textContent = "Menambahkan Nomor Halaman...";
    const fmt = pageNumFmtInput.value.trim() || "Page {page} of {total}";
    const targetName = (filenamePageNumbers?.value.trim()) || `numbered_${pageNumsFile.name}`;
    const formData = new FormData();
    formData.append("file", pageNumsFile);
    formData.append("format_str", fmt);

    try {
      const res = await fetch("/api/toolbox/page-numbers", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Penomoran gagal: ${err.message}`, "error", "Gagal Beri Nomor");
      }
    } finally {
      btnRunPageNums.disabled = false;
      btnRunPageNums.textContent = "Add Page Numbers";
    }
  });

  // 10. Metadata
  const inputMeta = document.getElementById("input-metadata");
  const btnRunMeta = document.getElementById("btn-run-metadata");
  const filenameMeta = document.getElementById("filename-metadata");
  let metaFile = null;

  inputMeta.addEventListener("change", async (e) => {
    metaFile = e.target.files[0];
    btnRunMeta.disabled = !metaFile;
    if (metaFile) {
      const meta = await inspectAndPreview(metaFile);
      renderSelectedFileCard("metadata", metaFile, meta, () => {
        metaFile = null;
        inputMeta.value = "";
        btnRunMeta.disabled = true;
      });
      if (filenameMeta && !filenameMeta.value) {
        filenameMeta.value = `updated_${metaFile.name}`;
      }
    }
  });

  btnRunMeta.addEventListener("click", async () => {
    btnRunMeta.disabled = true;
    btnRunMeta.textContent = "Menyimpan Metadata...";
    const targetName = (filenameMeta?.value.trim()) || `updated_${metaFile.name}`;
    const formData = new FormData();
    formData.append("file", metaFile);
    formData.append("title", document.getElementById("meta-title").value.trim());
    formData.append("author", document.getElementById("meta-author").value.trim());
    formData.append("subject", document.getElementById("meta-subject").value.trim());
    formData.append("keywords", document.getElementById("meta-keywords").value.trim());

    try {
      const res = await fetch("/api/toolbox/metadata", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Gagal memperbarui metadata: ${err.message}`, "error", "Metadata Gagal");
      }
    } finally {
      btnRunMeta.disabled = false;
      btnRunMeta.textContent = "Save Metadata";
    }
  });

  // 11. PDF to Images
  const inputPdf2Img = document.getElementById("input-pdf2img");
  const btnRunPdf2Img = document.getElementById("btn-run-pdf2img");
  const filenamePdf2Img = document.getElementById("filename-pdf2img");
  let pdf2ImgFile = null;

  inputPdf2Img.addEventListener("change", async (e) => {
    pdf2ImgFile = e.target.files[0];
    btnRunPdf2Img.disabled = !pdf2ImgFile;
    if (pdf2ImgFile) {
      const meta = await inspectAndPreview(pdf2ImgFile);
      renderSelectedFileCard("pdf2img", pdf2ImgFile, meta, () => {
        pdf2ImgFile = null;
        inputPdf2Img.value = "";
        btnRunPdf2Img.disabled = true;
      });
      if (filenamePdf2Img && !filenamePdf2Img.value) {
        filenamePdf2Img.value = `${pdf2ImgFile.name.replace('.pdf', '')}_images.zip`;
      }
    }
  });

  btnRunPdf2Img.addEventListener("click", async () => {
    btnRunPdf2Img.disabled = true;
    btnRunPdf2Img.textContent = "Merender Gambar...";
    const dpi = document.getElementById("pdf2img-dpi").value;
    const targetName = (filenamePdf2Img?.value.trim()) || `${pdf2ImgFile.name.replace('.pdf', '')}_images.zip`;
    const formData = new FormData();
    formData.append("file", pdf2ImgFile);
    formData.append("dpi", dpi);

    try {
      const res = await fetch("/api/toolbox/pdf-to-images", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Render gambar gagal: ${err.message}`, "error", "Gagal Render");
      }
    } finally {
      btnRunPdf2Img.disabled = false;
      btnRunPdf2Img.textContent = "Render & Download ZIP";
    }
  });

  // 12. Images to PDF
  const inputImg2Pdf = document.getElementById("input-img2pdf");
  const listImg2Pdf = document.getElementById("list-img2pdf");
  const btnRunImg2Pdf = document.getElementById("btn-run-img2pdf");
  const btnClearImg2Pdf = document.getElementById("btn-clear-img2pdf");
  const filenameImg2Pdf = document.getElementById("filename-img2pdf");
  let imgFiles = [];

  function updateImg2PdfUI() {
    renderMultiFileList(
      imgFiles,
      listImg2Pdf,
      (idx) => {
        imgFiles.splice(idx, 1);
        updateImg2PdfUI();
      },
      (idx) => {
        if (idx > 0) {
          const t = imgFiles[idx];
          imgFiles[idx] = imgFiles[idx - 1];
          imgFiles[idx - 1] = t;
          updateImg2PdfUI();
        }
      },
      (idx) => {
        if (idx < imgFiles.length - 1) {
          const t = imgFiles[idx];
          imgFiles[idx] = imgFiles[idx + 1];
          imgFiles[idx + 1] = t;
          updateImg2PdfUI();
        }
      }
    );
    btnRunImg2Pdf.disabled = imgFiles.length === 0;
    btnClearImg2Pdf.classList.toggle("hidden", imgFiles.length === 0);
    if (imgFiles[0]) inspectAndPreview(imgFiles[0]);
    else inspectAndPreview(null);
  }

  inputImg2Pdf.addEventListener("change", (e) => {
    const newFiles = Array.from(e.target.files);
    imgFiles = imgFiles.concat(newFiles);
    inputImg2Pdf.value = "";
    updateImg2PdfUI();
  });

  btnClearImg2Pdf.addEventListener("click", () => {
    imgFiles = [];
    updateImg2PdfUI();
    inspectAndPreview(null);
  });

  btnRunImg2Pdf.addEventListener("click", async () => {
    btnRunImg2Pdf.disabled = true;
    btnRunImg2Pdf.textContent = "Membangun PDF...";
    const targetName = (filenameImg2Pdf?.value.trim()) || "images_assembled.pdf";
    const formData = new FormData();
    imgFiles.forEach(f => formData.append("files", f));

    try {
      const res = await fetch("/api/toolbox/images-to-pdf", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Konversi gambar gagal: ${err.message}`, "error", "Gagal Assemble");
      }
    } finally {
      btnRunImg2Pdf.disabled = false;
      btnRunImg2Pdf.textContent = "Build PDF";
    }
  });

  // 13. Extract Text
  const inputText = document.getElementById("input-text");
  const btnRunText = document.getElementById("btn-run-text");
  const btnCopyText = document.getElementById("btn-copy-text");
  const textOutput = document.getElementById("text-output");
  let textFile = null;

  inputText.addEventListener("change", async (e) => {
    textFile = e.target.files[0];
    btnRunText.disabled = !textFile;
    if (textFile) {
      const meta = await inspectAndPreview(textFile);
      renderSelectedFileCard("text", textFile, meta, () => {
        textFile = null;
        inputText.value = "";
        btnRunText.disabled = true;
        btnCopyText.classList.add("hidden");
        textOutput.value = "";
      });
    }
  });

  btnRunText.addEventListener("click", async () => {
    btnRunText.disabled = true;
    btnRunText.textContent = "Mengekstrak Teks...";
    const formData = new FormData();
    formData.append("file", textFile);

    try {
      const res = await fetch("/api/toolbox/extract-text", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const data = await res.json();
      textOutput.value = data.text || "(Tidak ada lapisan teks terbaca pada dokumen ini)";
      btnCopyText.classList.remove("hidden");
      showToast("Teks berhasil diekstrak!", "success");
    } catch (err) {
      showToast(`Ekstraksi teks gagal: ${err.message}`, "error", "Gagal Ekstrak");
    } finally {
      btnRunText.disabled = false;
      btnRunText.textContent = "Ekstrak Teks";
    }
  });

  btnCopyText.addEventListener("click", () => {
    if (!textOutput.value) return;
    navigator.clipboard.writeText(textOutput.value).then(() => {
      showToast("Teks berhasil disalin ke clipboard!", "success");
      const orig = btnCopyText.textContent;
      btnCopyText.textContent = "Tersalin ke Clipboard";
      setTimeout(() => { btnCopyText.textContent = orig; }, 2000);
    });
  });

  // 14. Local OCR
  const inputOcr = document.getElementById("input-ocr");
  const btnRunOcr = document.getElementById("btn-run-ocr");
  const filenameOcr = document.getElementById("filename-ocr");
  let ocrFile = null;

  inputOcr.addEventListener("change", async (e) => {
    ocrFile = e.target.files[0];
    btnRunOcr.disabled = !ocrFile;
    if (ocrFile) {
      const meta = await inspectAndPreview(ocrFile);
      renderSelectedFileCard("ocr", ocrFile, meta, () => {
        ocrFile = null;
        inputOcr.value = "";
        btnRunOcr.disabled = true;
      });
      if (filenameOcr && !filenameOcr.value) {
        filenameOcr.value = `searchable_${ocrFile.name.replace('.png','.pdf').replace('.jpg','.pdf')}`;
      }
    }
  });

  btnRunOcr.addEventListener("click", async () => {
    btnRunOcr.disabled = true;
    btnRunOcr.textContent = "Menjalankan OCR Luring...";
    const lang = document.getElementById("ocr-lang").value;
    const targetName = (filenameOcr?.value.trim()) || `searchable_${ocrFile.name.replace('.png','.pdf').replace('.jpg','.pdf')}`;
    const formData = new FormData();
    formData.append("file", ocrFile);
    formData.append("language", lang);

    try {
      const res = await fetch("/api/toolbox/ocr", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`OCR gagal: ${err.message}`, "error", "Gagal OCR");
      }
    } finally {
      btnRunOcr.disabled = false;
      btnRunOcr.textContent = "Process OCR";
    }
  });

  // 15. Office to PDF
  const inputOffice = document.getElementById("input-office");
  const btnRunOffice = document.getElementById("btn-run-office");
  const filenameOffice = document.getElementById("filename-office");
  let officeFile = null;

  inputOffice.addEventListener("change", async (e) => {
    officeFile = e.target.files[0];
    btnRunOffice.disabled = !officeFile;
    if (officeFile) {
      inspectAndPreview(officeFile);
      renderSelectedFileCard("office", officeFile, null, () => {
        officeFile = null;
        inputOffice.value = "";
        btnRunOffice.disabled = true;
      });
      if (filenameOffice && !filenameOffice.value) {
        filenameOffice.value = `${officeFile.name.replace(/\.[^/.]+$/, '')}.pdf`;
      }
    }
  });

  btnRunOffice.addEventListener("click", async () => {
    btnRunOffice.disabled = true;
    btnRunOffice.textContent = "Mengonversi ke PDF...";
    const targetName = (filenameOffice?.value.trim()) || `${officeFile.name.replace(/\.[^/.]+$/, '')}.pdf`;
    const formData = new FormData();
    formData.append("file", officeFile);

    try {
      const res = await fetch("/api/toolbox/convert-office", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") {
        showToast(`Konversi DOCX gagal: ${err.message}`, "error", "Gagal Konversi");
      }
    } finally {
      btnRunOffice.disabled = false;
      btnRunOffice.textContent = "Convert to PDF";
    }
  });
}

// --- Agent Orchestrator Tab ---
function initAgent() {
  const promptInput = document.getElementById("agent-prompt");
  const btnPlan = document.getElementById("btn-generate-plan");
  const planContainer = document.getElementById("plan-container");
  const planSummary = document.getElementById("plan-summary");
  const stepsList = document.getElementById("plan-steps-list");
  const btnExecute = document.getElementById("btn-execute-plan");
  const resultCard = document.getElementById("execution-result-card");

  let currentPlan = null;
  let currentPrompt = "";

  // Prompt chips
  document.querySelectorAll(".chip").forEach(chip => {
    chip.addEventListener("click", () => {
      promptInput.value = chip.dataset.prompt;
    });
  });

  btnPlan.addEventListener("click", async () => {
    currentPrompt = promptInput.value.trim();
    if (!currentPrompt) {
      showToast("Silakan tuliskan instruksi terlebih dahulu.", "warning");
      return;
    }

    const workingDir = (document.getElementById("agent-working-dir")?.value || ".").trim() || ".";

    btnPlan.disabled = true;
    btnPlan.textContent = "Menganalisis Rencana...";

    try {
      const res = await fetch("/api/agent/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: currentPrompt, source_dir: workingDir })
      });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const data = await res.json();
      currentPlan = data.plan;

      renderPlan(currentPlan, planSummary, stepsList, btnExecute);
      planContainer.classList.remove("hidden");
      resultCard.classList.add("hidden");
      showToast("Rencana kerja berhasil disusun!", "success");
    } catch (err) {
      showToast(`Gagal menyusun rencana: ${err.message}`, "error", "Perencanaan Gagal");
    } finally {
      btnPlan.disabled = false;
      btnPlan.textContent = "Create Plan →";
    }
  });

  btnExecute.addEventListener("click", async () => {
    if (!currentPlan || !currentPlan.steps || currentPlan.steps.length === 0) {
      showToast("Tidak ada langkah yang dapat dieksekusi.", "warning");
      return;
    }

    // Check if destructive
    if (currentPlan.requires_confirmation) {
      showConfirmationModal(currentPlan, () => executePlanRequest(true));
    } else {
      executePlanRequest(false);
    }
  });

  async function executePlanRequest(confirmed) {
    btnExecute.disabled = true;
    btnExecute.textContent = "Mengeksekusi Langkah...";

    // Mark steps as running
    const stepCards = document.querySelectorAll(".step-card");
    stepCards.forEach((c, i) => {
      c.classList.remove("completed", "failed");
      const statusEl = c.querySelector(".step-status");
      if (statusEl) statusEl.textContent = "Menunggu...";
    });

    if (stepCards[0]) {
      stepCards[0].classList.add("active-running");
      const status0 = stepCards[0].querySelector(".step-status");
      if (status0) status0.textContent = "Sedang Memproses...";
    }

    try {
      const res = await fetch("/api/agent/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          plan: currentPlan,
          prompt: currentPrompt,
          confirmed: confirmed
        })
      });
      const report = await res.json();

      stepCards.forEach(c => c.classList.remove("active-running"));

      if (report.status === "COMPLETED") {
        stepCards.forEach(c => {
          c.classList.add("completed");
          const s = c.querySelector(".step-status");
          if (s) s.textContent = "Selesai";
        });

        resultCard.className = "execution-result-card";

        let resultHtml = `
          <div style="display: flex; align-items: center; justify-content: space-between;">
            <strong style="color: var(--accent-success); display: inline-flex; align-items: center; gap: 6px;">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
              Alur Kerja Selesai & Terverifikasi
            </strong>
            <span class="badge badge-success">Status: PASSED</span>
          </div>
          <p style="margin-top: 10px; font-size: 13px; color: var(--text-primary);">
            Berkas Hasil: <code style="font-family: var(--font-mono); font-size: 12px; background: rgba(255,255,255,0.06); padding: 2px 6px; border-radius: 4px;">${escapeHtml(report.final_output || "Operasi selesai di direktori kerja")}</code>
          </p>
          <p style="font-size: 11.5px; color: var(--text-secondary); margin-top: 6px; font-family: var(--font-mono);">
            Waktu Pemrosesan: ${(report.duration_ms || 0).toFixed(1)}ms &bull; Eksekusi Luring Terisolasi
          </p>
        `;

        // If final_output exists, provide a button to save/download it with custom filename
        if (report.final_output) {
          resultHtml += `
            <div class="agent-output-bar">
              <button type="button" id="btn-agent-download-file" class="btn btn-primary btn-sm">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                Simpan & Unduh Berkas Hasil
              </button>
            </div>
          `;
        }

        // If extracted_text exists, render rich text preview card
        if (report.extracted_text) {
          resultHtml += `
            <div style="margin-top: 16px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <label style="font-weight: 500; font-size: 12px; color: var(--text-secondary);">Pratinjau Teks Terekstrak:</label>
                <div style="display: flex; gap: 8px;">
                  <button type="button" id="btn-agent-copy-text" class="btn btn-secondary btn-sm">Salin Teks</button>
                  <button type="button" id="btn-agent-save-txt" class="btn btn-secondary btn-sm">Unduh .TXT</button>
                </div>
              </div>
              <pre id="agent-extracted-pre" class="agent-text-preview">${escapeHtml(report.extracted_text)}</pre>
            </div>
          `;
        }

        resultCard.innerHTML = resultHtml;
        resultCard.classList.remove("hidden");

        // Wire agent result buttons
        const btnAgentDownload = document.getElementById("btn-agent-download-file");
        if (btnAgentDownload && report.final_output) {
          btnAgentDownload.addEventListener("click", async () => {
            try {
              btnAgentDownload.disabled = true;
              btnAgentDownload.textContent = "Mengambil Berkas...";
              const fileRes = await fetch(`/api/system/download-file?path=${encodeURIComponent(report.final_output)}`);
              if (!fileRes.ok) throw new Error(await extractErrorMessage(fileRes));
              const blob = await fileRes.blob();
              const defaultName = report.final_output.split(/[/\\]/).pop() || "hasil_dokumen.pdf";
              await confirmAndDownloadBlob(blob, defaultName);
            } catch (dlErr) {
              if (dlErr.message !== "Canceled by user") {
                showToast(`Gagal mengunduh berkas: ${dlErr.message}`, "error");
              }
            } finally {
              btnAgentDownload.disabled = false;
              btnAgentDownload.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg> Simpan & Unduh Berkas Hasil`;
            }
          });
        }

        const btnCopyAgentText = document.getElementById("btn-agent-copy-text");
        if (btnCopyAgentText && report.extracted_text) {
          btnCopyAgentText.addEventListener("click", () => {
            navigator.clipboard.writeText(report.extracted_text).then(() => {
              showToast("Teks hasil agen berhasil disalin!", "success");
            });
          });
        }

        const btnSaveTxt = document.getElementById("btn-agent-save-txt");
        if (btnSaveTxt && report.extracted_text) {
          btnSaveTxt.addEventListener("click", async () => {
            const blob = new Blob([report.extracted_text], { type: "text/plain;charset=utf-8" });
            await confirmAndDownloadBlob(blob, "hasil_ekstraksi.txt");
          });
        }

        showToast("Alur kerja agen berhasil diselesaikan!", "success", "Workflow Berhasil");
      } else {
        resultCard.className = "execution-result-card error-card";
        resultCard.innerHTML = `
          <strong style="color: var(--accent-danger); display: inline-flex; align-items: center; gap: 6px;">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            Alur Kerja Terhenti di Langkah ${report.failed_step || '?'}
          </strong>
          <p style="margin-top: 8px; font-size: 13px; color: var(--text-primary);">
            ${escapeHtml(report.error_report?.user_message || report.message || "Eksekusi mengalami kesalahan.")}
          </p>
          <p style="font-size: 11.5px; color: var(--text-secondary); margin-top: 6px; font-family: var(--font-mono);">
            Tindakan Disarankan: <code>${escapeHtml(report.error_report?.recommended_action || "ABORT_STEP")}</code> &bull; Kategori: ${escapeHtml(report.error_report?.category || "ERROR")}
          </p>
        `;
        resultCard.classList.remove("hidden");

        if (report.failed_step && stepCards[report.failed_step - 1]) {
          stepCards[report.failed_step - 1].classList.add("failed");
          const s = stepCards[report.failed_step - 1].querySelector(".step-status");
          if (s) s.textContent = "Gagal";
        }
        showToast("Eksekusi alur kerja agen terhenti karena kesalahan.", "error", "Eksekusi Gagal");
      }
    } catch (err) {
      showToast(`Gagal mengeksekusi rencana: ${err.message}`, "error", "Eksekusi Gagal");
    } finally {
      btnExecute.disabled = false;
      btnExecute.textContent = "Jalankan Rencana";
    }
  }
}

function renderPlan(plan, summaryEl, stepsEl, btnExecute) {
  summaryEl.textContent = plan.summary;
  stepsEl.innerHTML = "";

  if (!plan.steps || plan.steps.length === 0) {
    const emptyNotice = document.createElement("div");
    emptyNotice.style.padding = "16px";
    emptyNotice.style.color = "var(--accent-warning)";
    emptyNotice.style.backgroundColor = "var(--accent-warning-subtle)";
    emptyNotice.style.border = "1px solid rgba(245, 158, 11, 0.3)";
    emptyNotice.style.borderRadius = "var(--radius-md)";
    emptyNotice.style.fontSize = "13px";
    emptyNotice.innerHTML = `
      <strong style="display: flex; align-items: center; gap: 8px;">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
        Instruksi Belum Memiliki Langkah Kerja Otomatis
      </strong>
      <p style="margin-top: 6px; color: var(--text-secondary); line-height: 1.5;">
        Sistem tidak mendeteksi aksi yang dapat dijalankan secara luring. Pastikan instruksi menggunakan kata kerja dokumen yang jelas (contoh: "Gabungkan semua PDF...", "Kompres file...", "Beri watermark RAHASIA...").
      </p>
    `;
    stepsEl.appendChild(emptyNotice);
    if (btnExecute) btnExecute.disabled = true;
    return;
  }

  if (btnExecute) btnExecute.disabled = false;

  plan.steps.forEach(step => {
    const card = document.createElement("div");
    card.className = `step-card ${step.is_destructive ? 'destructive' : ''}`;
    card.innerHTML = `
      <div class="step-badge">Tahap 0${step.step_id}</div>
      <div class="step-desc">
        <strong style="font-family: var(--font-mono); font-size: 12px; color: var(--accent-primary);">${escapeHtml(step.tool_name)}</strong> &mdash; ${escapeHtml(step.description)}
      </div>
      <div class="step-status">${step.is_destructive ? '<span style="color: var(--accent-warning);">Otorisasi Diperlukan</span>' : '<span style="color: var(--accent-success);">Terverifikasi</span>'}</div>
    `;
    stepsEl.appendChild(card);
  });
}

function showConfirmationModal(plan, onConfirm) {
  const modal = document.getElementById("modal-confirm");
  const btnCancel = document.getElementById("btn-modal-cancel");
  const btnProceed = document.getElementById("btn-modal-proceed");

  modal.classList.remove("hidden");

  const cleanup = () => {
    modal.classList.add("hidden");
    btnCancel.onclick = null;
    btnProceed.onclick = null;
  };

  btnCancel.onclick = () => {
    cleanup();
    showToast("Eksekusi dibatalkan oleh pengguna.", "info");
  };

  btnProceed.onclick = () => {
    cleanup();
    onConfirm();
  };
}

// --- Audit History Tab ---
async function loadAuditLog() {
  const tbody = document.getElementById("audit-table-body");
  tbody.innerHTML = `<tr><td colspan="6" class="text-muted">Memuat rekaman operasional...</td></tr>`;

  try {
    const res = await fetch("/api/system/history?limit=25");
    const data = await res.json();
    const records = data.records || [];

    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-muted">Belum ada aktivitas dokumen tercatat.</td></tr>`;
      return;
    }

    tbody.innerHTML = records.map(r => `
      <tr>
        <td>${new Date(r.timestamp).toLocaleTimeString()}</td>
        <td><strong>${escapeHtml(r.tool_name)}</strong></td>
        <td>${r.input_file_count}</td>
        <td>${r.output_file_count}</td>
        <td>${r.duration_ms} ms</td>
        <td><span class="badge ${r.success ? 'badge-success' : 'badge-neutral'}">${r.success ? 'SUCCESS' : 'FAILED'}</span></td>
      </tr>
    `).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" style="color: var(--accent-danger);">Gagal memuat riwayat operasional</td></tr>`;
  }
}

// --- System Status Tab ---
async function loadSystemHealth() {
  try {
    const res = await fetch("/api/system/health");
    const data = await res.json();

    document.getElementById("sys-pymupdf").textContent = `v${data.engines.pymupdf_version}`;
    document.getElementById("sys-ocr").textContent = data.engines.ocr_available ? "Installed & Ready (Tesseract)" : "Bypass teks native aktif (Pasang Tesseract untuk OCR gambar)";
    document.getElementById("sys-office").textContent = data.engines.office_conversion.can_convert_office_to_pdf ? "Native PyMuPDF + docx Engine Ready" : "Headless Not Configured";
    document.getElementById("sys-workspace").textContent = data.sandbox.workspace_root;

    const rootsEl = document.getElementById("sys-allowed-roots");
    rootsEl.innerHTML = data.sandbox.allowed_roots.map(r => `<div>&bull; ${escapeHtml(r)}</div>`).join("");
  } catch (err) {
    console.error("Failed to load system health:", err);
  }
}

// --- Utility Helpers ---
function renderMultiFileList(files, container, onRemove, onMoveUp = null, onMoveDown = null) {
  container.innerHTML = "";
  files.forEach((f, idx) => {
    const item = document.createElement("div");
    item.className = "file-item";
    item.innerHTML = `
      <div style="display: flex; align-items: center; gap: 8px;">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color: var(--text-tertiary);"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
        <span style="font-weight: 500; font-size: 13px;">${escapeHtml(f.name)}</span>
      </div>
      <div class="file-item-actions">
        <span style="color: var(--text-tertiary); font-family: var(--font-mono); font-size: 11px; margin-right: 6px;">${formatBytes(f.size)}</span>
        <button type="button" class="file-move-btn btn-up" title="Pindah Ke Atas" ${idx === 0 ? 'disabled' : ''}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>
        </button>
        <button type="button" class="file-move-btn btn-down" title="Pindah Ke Bawah" ${idx === files.length - 1 ? 'disabled' : ''}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>
        </button>
        <button type="button" class="file-remove-btn" title="Hapus">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
    `;

    if (onMoveUp) {
      item.querySelector(".btn-up").addEventListener("click", () => onMoveUp(idx));
    }
    if (onMoveDown) {
      item.querySelector(".btn-down").addEventListener("click", () => onMoveDown(idx));
    }
    item.querySelector(".file-remove-btn").addEventListener("click", () => onRemove(idx));
    container.appendChild(item);
  });
}

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function downloadBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

```
