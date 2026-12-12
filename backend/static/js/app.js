const $ = (id) => document.getElementById(id);
const API_BASE = (window.TWIN_CONFIG && window.TWIN_CONFIG.API_BASE_URL) || "";
const apiUrl = (path) => `${API_BASE}${path}`;

let pendingDeleteId = null;

function notify(message, type = "ok") {
  const container = $("toast-container");
  if (!container) return;
  const el = document.createElement("div");
  el.className = `toast ${type === "err" ? "toast-err" : "toast-ok"}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function getKeys() {
  return {
    aes_key_b64: $("aes-key")?.value.trim() || "",
    chacha_key_b64: $("chacha-key")?.value.trim() || "",
  };
}

function updateKeyPill() {
  const pill = $("key-pill");
  const text = $("key-text");
  if (!pill || !text) return;
  const { aes_key_b64, chacha_key_b64 } = getKeys();
  if (aes_key_b64 && chacha_key_b64) {
    pill.className = "status-pill status-ok";
    text.textContent = "Twin Keys Active";
  } else {
    pill.className = "status-pill status-warn";
    text.textContent = "No Active Keys";
  }
}

async function animatePipeline() {
  const nodes = ["pipe-input", "pipe-aes", "pipe-chacha", "pipe-container"];
  if (!$(nodes[0])) return;
  nodes.forEach((id) => $(id).classList.remove("active-step", "verified-step"));
  for (const id of nodes) {
    $(id).classList.add("active-step");
    await new Promise((r) => setTimeout(r, 85));
    $(id).classList.remove("active-step");
    $(id).classList.add("verified-step");
  }
}

async function withLoading(btn, fn) {
  const original = btn.textContent;
  btn.disabled = true;
  btn.textContent = "PROCESSING...";
  try {
    await fn();
  } finally {
    btn.disabled = false;
    btn.textContent = original;
  }
}

/* Global Health Check */
async function checkHealth() {
  const pill = $("health-pill");
  const text = $("health-text");
  if (!pill || !text) return;
  try {
    const res = await fetch(apiUrl("/api/health"));
    const json = await res.json();
    if (res.ok) {
      pill.className = "status-pill status-ok";
      text.textContent = `ONLINE // ${json.data.max_upload_mb}MB`;
    } else {
      throw new Error();
    }
  } catch {
    pill.className = "status-pill status-err";
    text.textContent = "OFFLINE";
  }
}
checkHealth();

/* Tabs (Cipher & Vault page) */
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-selected", "false");
    });
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    btn.setAttribute("aria-selected", "true");
    $(`tab-${btn.dataset.tab}`)?.classList.add("active");
  });
});

document.querySelectorAll("[data-toggle]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const input = $(btn.dataset.toggle);
    if (!input) return;
    const hidden = input.type === "password";
    input.type = hidden ? "text" : "password";
    btn.textContent = hidden ? "Hide" : "Show";
  });
});

document.querySelectorAll("[data-copy]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const val = $(btn.dataset.copy)?.value.trim();
    if (!val) return notify("Nothing to copy.", "err");
    await navigator.clipboard.writeText(val);
    notify("Copied to clipboard.");
  });
});

$("aes-key")?.addEventListener("input", updateKeyPill);
$("chacha-key")?.addEventListener("input", updateKeyPill);

/* Key Vault */
$("btn-gen-keys")?.addEventListener("click", () =>
  withLoading($("btn-gen-keys"), async () => {
    const res = await fetch(apiUrl("/api/keys/generate"), { method: "POST" });
    const json = await res.json();
    if (!res.ok) return notify(json.error?.message || "Key generation failed.", "err");
    $("aes-key").value = json.data.aes_key_b64;
    $("chacha-key").value = json.data.chacha_key_b64;
    updateKeyPill();
    notify("Generated 2 independent 256-bit keys.");
  })
);

$("btn-export-key")?.addEventListener("click", () =>
  withLoading($("btn-export-key"), async () => {
    const { aes_key_b64, chacha_key_b64 } = getKeys();
    const password = $("key-password").value;
    if (!aes_key_b64 || !chacha_key_b64) return notify("Generate or enter keys first.", "err");
    const res = await fetch(apiUrl("/api/keys/export"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ aes_key_b64, chacha_key_b64, password }),
    });
    if (!res.ok) {
      const err = await res.json();
      return notify(err.error?.message || "Export failed.", "err");
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "twin_domain.tdkey";
    a.click();
    URL.revokeObjectURL(url);
    notify("Exported Scrypt-protected .tdkey package.");
  })
);

$("btn-import-key")?.addEventListener("click", () =>
  withLoading($("btn-import-key"), async () => {
    const file = $("import-key-file").files[0];
    const password = $("key-password").value;
    if (!file) return notify("Select a .tdkey file first.", "err");
    const fd = new FormData();
    fd.append("key_package", file);
    fd.append("password", password);
    const res = await fetch(apiUrl("/api/keys/import"), { method: "POST", body: fd });
    const json = await res.json();
    if (!res.ok) return notify(json.error?.message || "Import failed.", "err");
    $("aes-key").value = json.data.aes_key_b64;
    $("chacha-key").value = json.data.chacha_key_b64;
    updateKeyPill();
    notify("Key package unlocked and imported.");
  })
);

/* Message Cipher */
$("btn-encrypt-text")?.addEventListener("click", () =>
  withLoading($("btn-encrypt-text"), async () => {
    const text = $("plain-text").value;
    if (!text) return notify("Enter a message to encrypt.", "err");
    const body = { text };
    const { aes_key_b64, chacha_key_b64 } = getKeys();
    if (aes_key_b64 && chacha_key_b64) Object.assign(body, { aes_key_b64, chacha_key_b64 });

    const res = await fetch(apiUrl("/api/encrypt"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const json = await res.json();
    if (!res.ok) return notify(json.error?.message || "Encryption failed.", "err");

    $("cipher-b64").value = json.data.container_b64;
    if (json.data.generated_keys) {
      $("aes-key").value = json.data.generated_keys.aes_key_b64;
      $("chacha-key").value = json.data.generated_keys.chacha_key_b64;
      updateKeyPill();
    }
    $("msg-enc-meta").textContent = `Encrypted ${json.data.original_size} B -> ${json.data.encrypted_size} B in ${(json.data.processing_duration * 1000).toFixed(2)} ms`;
    await animatePipeline();
    notify("Message encrypted (Domain A -> Domain B).");
  })
);

$("btn-decrypt-text")?.addEventListener("click", () =>
  withLoading($("btn-decrypt-text"), async () => {
    const container_b64 = $("cipher-b64").value.trim();
    const { aes_key_b64, chacha_key_b64 } = getKeys();
    if (!container_b64) return notify("Paste a .tdenc container first.", "err");
    const res = await fetch(apiUrl("/api/decrypt"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ container_b64, aes_key_b64, chacha_key_b64 }),
    });
    const json = await res.json();
    if (!res.ok) {
      $("decrypted-msg-box").classList.add("hidden");
      return notify(json.error?.message || "Authentication failed.", "err");
    }
    $("decrypted-msg-text").textContent = json.data.text ?? "[Binary payload decrypted]";
    $("decrypted-msg-box").classList.remove("hidden");
    await animatePipeline();
    notify("Container verified & decrypted.");
  })
);

$("btn-clear-msg")?.addEventListener("click", () => {
  $("plain-text").value = "";
  $("cipher-b64").value = "";
  $("decrypted-msg-box").classList.add("hidden");
});

/* File Vault */
const dropZone = $("drop-zone");
$("upload-file")?.addEventListener("change", () => {
  const f = $("upload-file").files[0];
  $("selected-file-info").textContent = f ? `${f.name} (${formatBytes(f.size)})` : "No file selected.";
});
if (dropZone) {
  dropZone.addEventListener("dragover", (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", () => dropZone.classList.remove("dragover"));
}

$("btn-upload-file")?.addEventListener("click", () =>
  withLoading($("btn-upload-file"), async () => {
    const file = $("upload-file").files[0];
    if (!file) return notify("Select a file first.", "err");
    if (file.size > 20 * 1024 * 1024) return notify("File exceeds 20 MB limit.", "err");

    const fd = new FormData();
    fd.append("file", file);
    const { aes_key_b64, chacha_key_b64 } = getKeys();
    if (aes_key_b64 && chacha_key_b64) {
      fd.append("aes_key_b64", aes_key_b64);
      fd.append("chacha_key_b64", chacha_key_b64);
    }
    const res = await fetch(apiUrl("/api/files/upload"), { method: "POST", body: fd });
    const json = await res.json();
    if (!res.ok) return notify(json.error?.message || "Upload failed.", "err");

    if (json.data.generated_keys) {
      $("aes-key").value = json.data.generated_keys.aes_key_b64;
      $("chacha-key").value = json.data.generated_keys.chacha_key_b64;
      updateKeyPill();
    }
    await animatePipeline();
    notify(`Encrypted & stored ${json.data.file.original_filename}`);
    refreshFiles();
  })
);

$("btn-decrypt-file")?.addEventListener("click", () =>
  withLoading($("btn-decrypt-file"), async () => {
    const file = $("decrypt-file").files[0];
    if (!file) return notify("Select a .tdenc file first.", "err");
    const { aes_key_b64, chacha_key_b64 } = getKeys();
    if (!aes_key_b64 || !chacha_key_b64) return notify("Provide active twin keys first.", "err");

    const fd = new FormData();
    fd.append("file", file);
    fd.append("aes_key_b64", aes_key_b64);
    fd.append("chacha_key_b64", chacha_key_b64);

    const res = await fetch(apiUrl("/api/decrypt"), { method: "POST", body: fd });
    if (!res.ok) {
      const err = await res.json();
      $("file-dec-status").textContent = `Rejected: ${err.error?.message}`;
      return notify(err.error?.message || "Decryption failed.", "err");
    }
    const blob = await res.blob();
    const disp = res.headers.get("Content-Disposition") || "";
    const match = disp.match(/filename="?([^"]+)"?/);
    const name = match ? match[1] : "recovered_file";
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    URL.revokeObjectURL(url);
    $("file-dec-status").textContent = `Verified & recovered: ${name} (${formatBytes(blob.size)})`;
    await animatePipeline();
    notify(`Recovered ${name} byte-for-byte.`);
  })
);

async function refreshFiles() {
  const tbody = $("files-tbody");
  if (!tbody) return;
  const res = await fetch(apiUrl("/api/files"));
  const json = await res.json();
  const files = json.data?.files || [];
  if (!files.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-cell">Vault is empty. Upload a file above to encrypt it.</td></tr>';
    return;
  }
  tbody.innerHTML = "";
  for (const f of files) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${escapeHtml(f.original_filename)}</td>
      <td class="mono">${escapeHtml(f.file_extension || ".bin")}</td>
      <td class="mono">${formatBytes(f.original_size)}</td>
      <td class="mono">${formatBytes(f.encrypted_size)}</td>
      <td class="mono">${new Date(f.created_at).toLocaleString()}</td>
      <td class="action-row"></td>
    `;
    const actions = tr.lastElementChild;
    const dl = document.createElement("a");
    dl.href = apiUrl(`/api/files/${f.id}/download`);
    dl.className = "btn btn-secondary btn-sm";
    dl.textContent = "Download .tdenc";
    actions.appendChild(dl);

    const del = document.createElement("button");
    del.type = "button";
    del.className = "btn btn-danger btn-sm";
    del.textContent = "Delete";
    del.onclick = () => openDeleteModal(f.id, f.original_filename);
    actions.appendChild(del);
    tbody.appendChild(tr);
  }
}
$("btn-refresh-files")?.addEventListener("click", refreshFiles);

/* Delete Modal */
function openDeleteModal(id, name) {
  pendingDeleteId = id;
  $("modal-desc").textContent = `Permanently delete "${name}" (.tdenc) from local storage?`;
  $("confirm-modal").classList.remove("hidden");
  $("modal-cancel").focus();
}
function closeDeleteModal() {
  pendingDeleteId = null;
  $("confirm-modal")?.classList.add("hidden");
}
$("modal-cancel")?.addEventListener("click", closeDeleteModal);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("confirm-modal") && !$("confirm-modal").classList.contains("hidden")) {
    closeDeleteModal();
  }
});
$("modal-confirm")?.addEventListener("click", async () => {
  if (!pendingDeleteId) return;
  const id = pendingDeleteId;
  closeDeleteModal();
  const res = await fetch(apiUrl(`/api/files/${id}`), { method: "DELETE" });
  if (res.ok) {
    notify("Encrypted file deleted.");
    refreshFiles();
  } else {
    notify("Failed to delete file.", "err");
  }
});

/* Benchmarks & Audit Log (Benchmarks page) */
async function loadBenchmarks() {
  const tbody = $("bench-tbody");
  const chart = $("bench-chart");
  if (!tbody || !chart) return;
  const res = await fetch(apiUrl("/api/analytics"));
  const json = await res.json();
  const rows = json.data?.benchmarks || [];
  if (!rows.length) {
    chart.innerHTML = "<small class='hint'>No benchmark data yet. Click a benchmark button above.</small>";
    tbody.innerHTML = '<tr><td colspan="6" class="empty-cell">No benchmarks recorded yet.</td></tr>';
    return;
  }

  const maxThr = Math.max(...rows.map((r) => r.throughput), 1);
  chart.innerHTML = "";
  rows.slice(0, 9).forEach((r) => {
    const cls = r.algorithm_mode.includes("AES") ? "aes" : r.algorithm_mode.includes("ChaCha") ? "chacha" : "twin";
    const pct = Math.max(4, (r.throughput / maxThr) * 100);
    const row = document.createElement("div");
    row.className = "bar-row";

    const label = document.createElement("span");
    label.textContent = `${r.algorithm_mode} (${formatBytes(r.file_size)})`;
    const track = document.createElement("div");
    track.className = "bar-track";
    const fill = document.createElement("div");
    fill.className = `bar-fill ${cls}`;
    fill.style.width = `${pct.toFixed(1)}%`;
    track.appendChild(fill);
    const val = document.createElement("span");
    val.textContent = `${r.throughput.toFixed(1)} MB/s`;

    row.append(label, track, val);
    chart.appendChild(row);
  });

  tbody.innerHTML = rows.map((r) => `
    <tr>
      <td>${escapeHtml(r.algorithm_mode)}</td>
      <td class="mono">${formatBytes(r.file_size)}</td>
      <td class="mono">${(r.encryption_time * 1000).toFixed(3)}</td>
      <td class="mono">${(r.decryption_time * 1000).toFixed(3)}</td>
      <td class="mono">${r.throughput.toFixed(2)}</td>
      <td class="mono">${r.memory_usage.toFixed(2)}</td>
    </tr>
  `).join("");
}

async function runBenchmark(sizes, btn) {
  await withLoading(btn, async () => {
    const res = await fetch(apiUrl("/api/analytics/benchmark"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sizes }),
    });
    if (!res.ok) return notify("Benchmark failed.", "err");
    notify("Benchmark complete.");
    loadBenchmarks();
  });
}

$("btn-bench-quick")?.addEventListener("click", () => runBenchmark([10240, 102400, 1048576], $("btn-bench-quick")));
$("btn-bench-full")?.addEventListener("click", () => runBenchmark([10240, 102400, 1048576, 5242880, 10485760, 20971520], $("btn-bench-full")));

async function loadHistory() {
  const tbody = $("history-tbody");
  if (!tbody) return;
  const res = await fetch(apiUrl("/api/history?limit=25"));
  const json = await res.json();
  const rows = json.data?.history || [];
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-cell">No operations recorded yet.</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map((r) => `
    <tr>
      <td class="mono">${new Date(r.timestamp).toLocaleString()}</td>
      <td class="mono">${escapeHtml(r.operation_type)}</td>
      <td>${escapeHtml(r.algorithm_configuration)}</td>
      <td class="mono">${(r.processing_duration * 1000).toFixed(2)}</td>
      <td class="mono">${escapeHtml(r.operation_status)}</td>
    </tr>
  `).join("");
}
$("btn-refresh-history")?.addEventListener("click", loadHistory);

/* Page-aware Init */
updateKeyPill();
refreshFiles();
loadBenchmarks();
loadHistory();

/* Left-Side Collapsible Navigation Panel (Zero Auto-Shut Bug, Desktop + Mobile Topbar) */
(() => {
  const zone = $("side-nav-zone");
  const toggle = $("side-nav-toggle");
  const mobileToggle = $("nav-mobile-menu");
  const closeBtn = $("side-nav-close");
  const backdrop = $("side-nav-backdrop");
  const nav = $("side-nav");
  if (!zone || !nav) return;

  function setOpen(open) {
    zone.classList.toggle("is-open", open);
    toggle?.setAttribute("aria-expanded", String(open));
    mobileToggle?.setAttribute("aria-expanded", String(open));
    nav.setAttribute("aria-hidden", String(!open));
  }

  toggle?.addEventListener("click", (e) => {
    e.stopPropagation();
    setOpen(!zone.classList.contains("is-open"));
  });

  mobileToggle?.addEventListener("click", (e) => {
    e.stopPropagation();
    setOpen(!zone.classList.contains("is-open"));
  });

  if (toggle && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    toggle.addEventListener("mouseenter", () => setOpen(true));
  }

  backdrop?.addEventListener("click", () => setOpen(false));
  closeBtn?.addEventListener("click", () => setOpen(false));

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && zone.classList.contains("is-open")) {
      setOpen(false);
    }
  });
})();

/* Cybersecurity Route Transition Loader */
(() => {
  const loader = $("route-loader");
  if (!loader) return;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  window.addEventListener("pageshow", () => {
    loader.classList.add("is-hidden");
    loader.classList.remove("is-active");
  });

  if (reducedMotion) return;

  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[href]");
    if (!link) return;
    const href = link.getAttribute("href");
    if (
      !href ||
      href.startsWith("#") ||
      href.startsWith("/api/") ||
      link.target === "_blank" ||
      link.hasAttribute("download") ||
      e.ctrlKey || e.metaKey || e.shiftKey
    ) {
      return;
    }
    if (link.origin === window.location.origin && link.pathname !== window.location.pathname) {
      e.preventDefault();
      const pageNames = {
        "/": "OVERVIEW",
        "/study-guide": "STUDY GUIDE",
        "/encrypt": "CIPHER & VAULT",
        "/architecture": "ARCHITECTURE",
        "/benchmarks": "BENCHMARKS",
      };
      const targetName = pageNames[link.pathname] || link.textContent.trim().toUpperCase();
      const tagEl = $("loader-tag");
      if (tagEl) tagEl.textContent = `[TD_KERNEL] // VERIFYING ${targetName}...`;

      loader.classList.remove("is-hidden");
      requestAnimationFrame(() => loader.classList.add("is-active"));
      setTimeout(() => {
        window.location.href = href;
      }, 600);
    }
  });
})();
