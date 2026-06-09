<script>
  let selectedFiles = [];
  let usePreset = true;
  let size = "A4";
  let orientation = "portrait";
  let width_mm = 210;
  let height_mm = 297;
  let mode = "fit";
  let margin_mm = 25.4;
  let dpi = 300;
  let compress = false;
  let pageNumber = 0;
  let previewUrl = "";
  let status = "";
  let error = "";
  let loadingPreview = false;
  let loadingResize = false;
  let advancedMode = false;
  let overridesJson = "{}";
  let dragActive = false;

  const sizeOptions = [
    "A3",
    "A4",
    "A5",
    "A6",
    "LETTER",
    "LEGAL",
    "TABLOID",
    "6X9",
    "5X8",
    "4X6",
  ];

  const modeOptions = ["fit", "fill", "stretch"];
  const marginOptions = [
    { label: "None (0 mm)", value: 0 },
    { label: "Tight (12.7 mm)", value: 12.7 },
    { label: "Normal (25.4 mm)", value: 25.4 },
  ];

  $: selectedFile = selectedFiles[0] ?? null;
  $: selectedCount = selectedFiles.length;
  $: totalBytes = selectedFiles.reduce((sum, file) => sum + file.size, 0);
  $: totalSize = formatBytes(totalBytes);

  function formatBytes(bytes) {
    if (bytes === 0) return "0 B";
    const units = ["B", "KB", "MB", "GB"];
    const index = Math.floor(Math.log(bytes) / Math.log(1024));
    return `${(bytes / 1024 ** index).toFixed(1)} ${units[index]}`;
  }

  function resetMessages() {
    status = "";
    error = "";
  }

  function setFiles(files) {
    selectedFiles = Array.from(files);
    previewUrl = "";
    resetMessages();
  }

  function onFileChange(event) {
    setFiles(event.target.files ?? []);
  }

  function onDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    dragActive = false;
    if (event.dataTransfer?.files?.length) {
      setFiles(event.dataTransfer.files);
    }
  }

  function onDragOver(event) {
    event.preventDefault();
    dragActive = true;
  }

  function onDragLeave() {
    dragActive = false;
  }

  async function createPreview() {
    resetMessages();
    previewUrl = "";
    if (!selectedFile) {
      error = "Please select a PDF file first.";
      return;
    }

    loadingPreview = true;
    try {
      const body = new FormData();
      body.append("file", selectedFile);
      body.append("dpi", String(dpi));
      body.append("page_number", String(pageNumber));

      const response = await fetch("/api/preview", {
        method: "POST",
        body,
      });

      if (!response.ok) {
        throw new Error(await response.text() || response.statusText);
      }

      const blob = await response.blob();
      previewUrl = URL.createObjectURL(blob);
      status = "Preview generated successfully.";
    } catch (err) {
      error = err?.message ?? "Unable to generate preview.";
    } finally {
      loadingPreview = false;
    }
  }

  async function downloadResizedPdf() {
    resetMessages();
    if (!selectedFile) {
      error = "Please select a PDF file first.";
      return;
    }

    loadingResize = true;
    try {
      const body = new FormData();
      body.append("file", selectedFile);
      if (usePreset) {
        body.append("size", size);
        body.append("orientation", orientation);
      } else {
        body.append("width_mm", String(width_mm));
        body.append("height_mm", String(height_mm));
      }

      body.append("mode", mode);
      body.append("margin_mm", String(margin_mm));
      body.append("dpi", String(dpi));
      body.append("compress", String(compress));
      if (advancedMode && overridesJson.trim()) {
        body.append("per_page_overrides", overridesJson);
      }

      const response = await fetch("/api/resize", {
        method: "POST",
        body,
      });

      if (!response.ok) {
        throw new Error(await response.text() || response.statusText);
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "resized.pdf";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      status = "Resized PDF downloaded.";
    } catch (err) {
      error = err?.message ?? "Unable to resize PDF.";
    } finally {
      loadingResize = false;
    }
  }
</script>

<div class="page-shell">
  <header class="topbar">
    <div class="brand-row">
      <span class="brand-mark">DQ</span>
      <div class="brand-text">
        <strong>DocuQuiet</strong>
        <span>Secure PDF Workbench</span>
      </div>
    </div>

    <nav class="nav-links">
      <a href="#">Dashboard</a>
      <a href="#">Privacy</a>
      <a href="#">Support</a>
    </nav>

    <div class="top-actions">
      <button type="button" class="icon-button" aria-label="Help">?</button>
      <button type="button" class="icon-button" aria-label="Settings">&#9881;</button>
      <div class="avatar">JD</div>
    </div>
  </header>

  <main class="workspace">
    <section class="workspace-intro">
      <div>
        <p class="eyebrow">Secure PDF Workbench</p>
        <h1>Private, local processing for your most sensitive documents.</h1>
        <p class="intro-copy">Upload a PDF file, choose a target page size, and convert with privacy-first local handling. No uploads, no persistent storage, just secure resizing.</p>
      </div>
      <div class="mode-toggle">
        <button class={advancedMode ? "mode-pill" : "mode-pill active"} on:click={() => advancedMode = false}>Simple Mode</button>
        <button class={advancedMode ? "mode-pill active" : "mode-pill"} on:click={() => advancedMode = true}>Advanced Mode</button>
      </div>
    </section>

    <section class="workspace-grid">
      <div class="panel left-panel">
        <div
          class="drop-zone {dragActive ? 'drag-active' : ''}"
          on:drop={onDrop}
          on:dragover={onDragOver}
          on:dragleave={onDragLeave}
        >
          {#if previewUrl}
            <div class="preview-frame">
              <img src={previewUrl} alt="PDF preview" />
              <div class="preview-footer">Page {pageNumber + 1}</div>
            </div>
          {:else}
            <div class="drop-content">
              <div class="drop-icon">⬆</div>
              <h2>Drop files here to start</h2>
              <p>Drag and drop your PDF files. All processing happens within your browser; nothing is uploaded to our servers.</p>
              <label class="button primary-button">
                Select Files
                <input type="file" accept="application/pdf" multiple on:change={onFileChange} />
              </label>
            </div>
          {/if}
        </div>

        {#if selectedCount > 0}
          <div class="file-summary-card card">
            <div class="file-summary-title">Selected Files</div>
            <div class="file-summary-meta">
              <span>{selectedCount} file{selectedCount === 1 ? '' : 's'}</span>
              <span>{totalSize}</span>
            </div>
            {#if selectedFile}
              <div class="file-name">{selectedFile.name}</div>
            {/if}
          </div>
        {/if}
      </div>

      <aside class="panel right-panel">
        <div class="summary-card card">
          <div class="card-heading">Workflow Summary</div>
          <div class="summary-row"><span>Selected Files</span><strong>{selectedCount}</strong></div>
          <div class="summary-row"><span>Total Size</span><strong>{totalSize}</strong></div>
          <div class="summary-row"><span>Operation</span><strong>Resize & Optimize</strong></div>

          <div class="control-block">
            <div class="control-label">Target Size</div>
            <div class="size-grid">
              {#each ["A4", "LETTER", "CUSTOM"] as option}
                <button
                  type="button"
                  class={option === size || (option === "CUSTOM" && !usePreset) ? "size-pill active" : "size-pill"}
                  on:click={() => {
                    if (option === "CUSTOM") {
                      usePreset = false;
                    } else {
                      usePreset = true;
                      size = option;
                    }
                  }}
                >
                  {option}
                </button>
              {/each}
            </div>
          </div>

          <div class="control-block">
            <div class="control-label">Orientation</div>
            <div class="pill-row">
              <button type="button" class={orientation === 'portrait' ? 'pill active' : 'pill'} on:click={() => orientation = 'portrait'}>Portrait</button>
              <button type="button" class={orientation === 'landscape' ? 'pill active' : 'pill'} on:click={() => orientation = 'landscape'}>Landscape</button>
            </div>
          </div>

          <div class="control-block">
            <label for="margin_mm">Margins</label>
            <select id="margin_mm" bind:value={margin_mm}>
              {#each marginOptions as option}
                <option value={option.value}>{option.label}</option>
              {/each}
            </select>
          </div>

          {#if !usePreset}
            <div class="control-block">
              <div class="grid grid-2 gap-sm">
                <div>
                  <label for="width_mm">Width (mm)</label>
                  <input id="width_mm" type="number" min="1" step="0.1" bind:value={width_mm} />
                </div>
                <div>
                  <label for="height_mm">Height (mm)</label>
                  <input id="height_mm" type="number" min="1" step="0.1" bind:value={height_mm} />
                </div>
              </div>
            </div>
          {/if}

          <button class="button convert-button" type="button" on:click={downloadResizedPdf} disabled={!selectedFile || loadingResize}>
            {loadingResize ? 'Processing…' : 'Convert Document'}
          </button>

          <p class="privacy-note">Processing happens locally in your browser.</p>
        </div>

        <div class="card advanced-card {advancedMode ? 'visible' : ''}">
          <div class="card-heading">Advanced Controls</div>
          <div class="control-block">
            <label for="dpi">DPI</label>
            <input id="dpi" type="number" min="150" step="50" bind:value={dpi} />
          </div>
          <div class="control-block">
            <label for="mode">Scaling Mode</label>
            <select id="mode" bind:value={mode}>
              {#each modeOptions as option}
                <option value={option}>{option}</option>
              {/each}
            </select>
          </div>
          <div class="control-block checkbox-row">
            <label><input type="checkbox" bind:checked={compress} /> Enable compression</label>
          </div>
          <div class="control-block">
            <label for="pageNumber">Preview page</label>
            <input id="pageNumber" type="number" min="0" step="1" bind:value={pageNumber} />
          </div>
          <div class="control-block">
            <label for="overridesJson">Per-page override JSON</label>
            <textarea id="overridesJson" bind:value={overridesJson} rows="5"></textarea>
            <p class="field-help">Use JSON like <code>{`{"0":{"width_mm":210,"height_mm":297,"mode":"fit"}}`}</code>.</p>
          </div>
        </div>

        <div class="card tip-card">
          <div class="card-heading">Pro Tip</div>
          <p>Drag cards in the document queue to reorder them before merging. The order from top to bottom will be the final page order.</p>
        </div>
      </aside>
    </section>

    {#if status || error}
      <div class="status-banner {error ? 'error' : 'success'}">
        {#if status}<span>{status}</span>{/if}
        {#if error}<span>{error}</span>{/if}
      </div>
    {/if}
  </main>
</div>

    <p>Connects to a backend at <code>http://127.0.0.1:8000</code> by default.</p>
  </footer>
</main>
