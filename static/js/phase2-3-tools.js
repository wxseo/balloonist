/**
 * Phase 2 & Phase 3 Workbench Tools (Native ES Module, zero build step):
 * - Protected Areas (user exclusion zones sent to backend masking)
 * - Layer 5 ECN Drawing Revision Compare & Balloon Inheritance Modal + 3-color overlay + Excel export
 * - Phase 3.3 Custom Enterprise OCR Symbol Dictionary manager Modal
 * - Phase 3.4 Batch Job Queue & Bulk ZIP Export Modal
 */

const protectedAreas = [];
let nextProtectedAreaSeq = 1;

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function setStatusHint(el, message, isError = false) {
  if (!el) return;
  if (!message) {
    el.hidden = true;
    el.textContent = "";
    el.classList.remove("is-error");
    return;
  }
  el.hidden = false;
  el.textContent = message;
  el.classList.toggle("is-error", Boolean(isError));
}

function initProtectedAreaTool() {
  const btn = document.getElementById("protected-area-toggle");
  const bar = document.getElementById("protected-area-bar");
  const countEl = document.getElementById("protected-area-count");
  const applyBtn = document.getElementById("protected-area-apply");
  const clearBtn = document.getElementById("protected-area-clear");
  if (!btn) return;

  let active = false;

  const syncBar = () => {
    const count = protectedAreas.length;
    if (countEl) countEl.textContent = String(count);
    if (applyBtn) applyBtn.disabled = count === 0;
    if (clearBtn) clearBtn.disabled = count === 0;
    if (bar) bar.hidden = !(active || count > 0);
  };

  const setActive = (next) => {
    active = Boolean(next);
    btn.setAttribute("aria-pressed", String(active));
    btn.classList.toggle("active", active);
    document.body.classList.toggle("protected-area-active", active);
    window.drawingOcrProtectedAreaMode = active;
    syncBar();
  };

  btn.addEventListener("click", () => {
    setActive(!active);
  });

  clearBtn?.addEventListener("click", () => {
    window.clearDrawingOcrProtectedAreas();
  });

  applyBtn?.addEventListener("click", async () => {
    const jobId = typeof window.currentJobId === "string" ? window.currentJobId : null;
    if (!jobId) {
      window.alert("请先加载当前图纸，再应用排除区重识别。");
      return;
    }
    const payloadAreas = protectedAreas.map(({ page, bbox }) => ({ page, bbox }));
    if (!payloadAreas.length) return;
    applyBtn.disabled = true;
    const prevLabel = applyBtn.textContent;
    applyBtn.textContent = "重识别中…";
    try {
      const resp = await fetch(`/api/jobs/${encodeURIComponent(jobId)}/reprocess`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ protected_areas: payloadAreas }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        window.alert(`重识别失败：${data?.detail || resp.status}`);
        return;
      }
      window.clearDrawingOcrProtectedAreas();
      setActive(false);
      if (typeof window.openHistoryJob === "function") {
        await window.openHistoryJob(jobId);
      }
    } catch (err) {
      window.alert(`网络异常：${err?.message || err}`);
    } finally {
      applyBtn.textContent = prevLabel;
      syncBar();
    }
  });

  window.getDrawingOcrProtectedAreas = () => protectedAreas.map(({ page, bbox }) => ({ page, bbox }));
  window.addDrawingOcrProtectedArea = (page, bbox) => {
    const id = nextProtectedAreaSeq++;
    protectedAreas.push({ id, page, bbox });
    syncBar();
    return id;
  };
  window.removeDrawingOcrProtectedArea = (id) => {
    const idx = protectedAreas.findIndex((item) => item.id === id);
    if (idx >= 0) protectedAreas.splice(idx, 1);
    syncBar();
  };
  window.clearDrawingOcrProtectedAreas = () => {
    protectedAreas.length = 0;
    document.querySelectorAll(".protected-area-box").forEach((el) => el.remove());
    syncBar();
  };
}

// ---------------------------------------------------------------------------
// ECN Revision Compare Modal
// ---------------------------------------------------------------------------

function initEcnCompareTool() {
  const openBtn = document.getElementById("ecn-compare-open");
  const modal = document.getElementById("ecn-compare-modal");
  if (!openBtn || !modal) return;

  const closeBtn = document.getElementById("ecn-compare-close");
  const cancelBtn = document.getElementById("ecn-compare-cancel");
  const runBtn = document.getElementById("ecn-compare-run");
  const oldSelect = document.getElementById("ecn-old-job-select");
  const policySelect = document.getElementById("ecn-deleted-policy");
  const applyCheckbox = document.getElementById("ecn-apply-inheritance");
  const statusEl = document.getElementById("ecn-compare-status");
  const resultBox = document.getElementById("ecn-compare-result");
  const overlayWrap = document.getElementById("ecn-overlay-wrap");
  const overlayImg = document.getElementById("ecn-overlay-img");
  const tbody = document.getElementById("ecn-diff-tbody");
  const excelBtn = document.getElementById("ecn-download-excel-btn");

  const closeModal = () => {
    modal.hidden = true;
  };

  async function populateOldJobs() {
    if (!oldSelect) return;
    const currentId = typeof window.currentJobId === "string" ? window.currentJobId : null;
    oldSelect.innerHTML = '<option value="">-- 正在加载历史任务 --</option>';
    try {
      const resp = await fetch("/api/jobs");
      const data = await resp.json();
      const jobs = (data.jobs || []).filter(
        (j) => (j.status === "completed" || j.status === "done") && j.job_id !== currentId
      );
      if (!jobs.length) {
        oldSelect.innerHTML = '<option value="">（暂无其他已完成历史图纸可供比对）</option>';
        return;
      }
      oldSelect.innerHTML = jobs
        .map((j) => {
          const name = escapeHtml(j.original_filename || j.job_id);
          const count = Number(j.dimension_count || j.gdt_count || 0);
          return `<option value="${escapeHtml(j.job_id)}">${name} (${j.job_id.slice(0, 8)}${count ? `, ${count}项` : ""})</option>`;
        })
        .join("");
    } catch (err) {
      oldSelect.innerHTML = '<option value="">加载历史任务失败</option>';
    }
  }

  openBtn.addEventListener("click", async () => {
    const newJobId = typeof window.currentJobId === "string" ? window.currentJobId : null;
    if (!newJobId) {
      window.alert("请先上传并加载当前新版图纸任务，再执行版本比对。");
      return;
    }
    modal.hidden = false;
    setStatusHint(statusEl, "");
    if (resultBox) resultBox.hidden = true;
    if (excelBtn) excelBtn.hidden = true;
    await populateOldJobs();
  });

  closeBtn?.addEventListener("click", closeModal);
  cancelBtn?.addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  runBtn?.addEventListener("click", async () => {
    const newJobId = typeof window.currentJobId === "string" ? window.currentJobId : null;
    const oldJobId = oldSelect?.value?.trim();
    if (!newJobId) {
      setStatusHint(statusEl, "当前未加载新版图纸任务。", true);
      return;
    }
    if (!oldJobId) {
      setStatusHint(statusEl, "请选择一张已完成的旧版图纸作为基准。", true);
      return;
    }
    const policy = policySelect?.value || "keep_gap";
    const applyInheritance = Boolean(applyCheckbox?.checked ?? true);

    runBtn.disabled = true;
    setStatusHint(statusEl, "正在进行空间配准与 ECN 差异比对…");
    try {
      const resp = await fetch(
        `/api/jobs/${encodeURIComponent(newJobId)}/compare/${encodeURIComponent(oldJobId)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            deleted_policy: policy,
            apply_inheritance: applyInheritance,
          }),
        }
      );
      const data = await resp.json();
      if (!resp.ok) {
        setStatusHint(statusEl, `版本比对失败：${data?.detail || resp.status}`, true);
        return;
      }

      const s = data.summary || {};
      const setNum = (id, v) => {
        const el = document.getElementById(id);
        if (el) el.textContent = String(v ?? 0);
      };
      setNum("ecn-stat-unchanged", s.unchanged);
      setNum("ecn-stat-modified", s.modified);
      setNum("ecn-stat-added", s.added);
      setNum("ecn-stat-deleted", s.deleted);
      const homoEl = document.getElementById("ecn-stat-homography");
      if (homoEl) {
        homoEl.textContent = s.homography_used ? "ORB 视觉配准" : "坐标直比";
      }

      if (s.overlay_image_url && overlayImg && overlayWrap) {
        overlayImg.src = `${s.overlay_image_url}?t=${Date.now()}`;
        overlayWrap.hidden = false;
      } else if (overlayWrap) {
        overlayWrap.hidden = true;
      }

      if (tbody) {
        const tagMeta = {
          modified: ["已修改", "yellow"],
          added: ["新增", "green"],
          deleted: ["已删除", "red"],
          unchanged: ["未变更", "neutral"],
        };
        const rows = [];
        for (const item of data.updated_characteristics || []) {
          const tag = item?.review_state?.revision_diff_tag || "unchanged";
          const [label, cls] = tagMeta[tag] || [tag, "neutral"];
          const oldText = tag === "modified" ? item.revision_previous_text || "" : tag === "added" ? "—" : item.raw_text || "";
          const newText = item.raw_text || "";
          rows.push({
            prio: tag === "modified" ? 0 : tag === "added" ? 1 : 3,
            html: `<tr class="ecn-row-${cls}">
              <td><strong>#${escapeHtml(item.balloon_number)}</strong></td>
              <td><span class="phase3-pill ${cls}">${label}</span></td>
              <td>${escapeHtml(oldText)}</td>
              <td>${escapeHtml(newText)}</td>
            </tr>`,
          });
        }
        for (const item of data.deleted_characteristics || []) {
          rows.push({
            prio: 2,
            html: `<tr class="ecn-row-red">
              <td><strong>#${escapeHtml(item.balloon_number)}</strong></td>
              <td><span class="phase3-pill red">已删除</span></td>
              <td>${escapeHtml(item.raw_text || "")}</td>
              <td><em>（已删除）</em></td>
            </tr>`,
          });
        }
        rows.sort((a, b) => a.prio - b.prio);
        tbody.innerHTML = rows.length
          ? rows.map((r) => r.html).join("")
          : '<tr><td colspan="4" class="phase3-empty-cell">未检测到特征差异</td></tr>';
      }

      if (resultBox) resultBox.hidden = false;
      if (excelBtn && s.ecn_excel_url) {
        excelBtn.href = s.ecn_excel_url;
        excelBtn.hidden = false;
      }
      setStatusHint(
        statusEl,
        applyInheritance
          ? "ECN 比对完成，继承的气泡编号与变更标记已同步到当前图纸。"
          : "ECN 比对完成（预览模式，未覆盖当前图纸）。"
      );

      if (applyInheritance && typeof window.reloadCurrentJob === "function") {
        await window.reloadCurrentJob();
      }
    } catch (err) {
      setStatusHint(statusEl, `网络异常：${err?.message || err}`, true);
    } finally {
      runBtn.disabled = false;
    }
  });
}

// ---------------------------------------------------------------------------
// Custom OCR Symbol Dictionary Modal
// ---------------------------------------------------------------------------

function initCustomDictionaryTool() {
  const openBtn = document.getElementById("custom-dict-open");
  const modal = document.getElementById("custom-dict-modal");
  if (!openBtn || !modal) return;

  const closeBtn = document.getElementById("custom-dict-close");
  const doneBtn = document.getElementById("custom-dict-done");
  const form = document.getElementById("custom-dict-form");
  const misreadInput = document.getElementById("custom-dict-misread");
  const truthInput = document.getElementById("custom-dict-truth");
  const tbody = document.getElementById("custom-dict-tbody");
  const statusEl = document.getElementById("custom-dict-status");

  const closeModal = () => {
    modal.hidden = true;
  };

  async function loadEntries() {
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="4" class="phase3-empty-cell">加载中…</td></tr>';
    try {
      const resp = await fetch("/api/custom-dictionary");
      const data = await resp.json();
      const entries = data.entries || [];
      if (!entries.length) {
        tbody.innerHTML = '<tr><td colspan="4" class="phase3-empty-cell">暂无自定义字典规则</td></tr>';
        return;
      }
      tbody.innerHTML = entries
        .map(
          (entry) => `<tr>
            <td><code>${escapeHtml(entry.misread_text)}</code></td>
            <td><strong>${escapeHtml(entry.ground_truth)}</strong></td>
            <td>${escapeHtml(entry.project_id || "default")}</td>
            <td><button type="button" class="phase3-link-btn danger" data-delete-dict-id="${escapeHtml(entry.entry_id)}">删除</button></td>
          </tr>`
        )
        .join("");
    } catch (err) {
      tbody.innerHTML = '<tr><td colspan="4" class="phase3-empty-cell">加载字典失败</td></tr>';
    }
  }

  openBtn.addEventListener("click", async () => {
    modal.hidden = false;
    setStatusHint(statusEl, "");
    await loadEntries();
  });

  closeBtn?.addEventListener("click", closeModal);
  doneBtn?.addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const misread = misreadInput?.value?.trim();
    const truth = truthInput?.value?.trim();
    if (!misread || !truth) return;
    setStatusHint(statusEl, "正在保存规则…");
    try {
      const resp = await fetch("/api/custom-dictionary", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          misread_text: misread,
          ground_truth: truth,
          project_id: "default",
        }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        setStatusHint(statusEl, `保存失败：${data?.detail || resp.status}`, true);
        return;
      }
      if (misreadInput) misreadInput.value = "";
      if (truthInput) truthInput.value = "";
      setStatusHint(statusEl, `已保存规则：${misread} → ${truth}`);
      await loadEntries();
    } catch (err) {
      setStatusHint(statusEl, `保存失败：${err?.message || err}`, true);
    }
  });

  tbody?.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-delete-dict-id]");
    if (!btn) return;
    const entryId = btn.getAttribute("data-delete-dict-id");
    if (!entryId) return;
    btn.disabled = true;
    try {
      const resp = await fetch(`/api/custom-dictionary/${encodeURIComponent(entryId)}`, {
        method: "DELETE",
      });
      if (resp.ok) {
        setStatusHint(statusEl, "已删除规则。");
        await loadEntries();
      } else {
        setStatusHint(statusEl, "删除失败，请稍后重试。", true);
      }
    } catch (err) {
      setStatusHint(statusEl, `删除异常：${err?.message || err}`, true);
    }
  });
}

// ---------------------------------------------------------------------------
// Batch Job Queue & Bulk ZIP Export Modal
// ---------------------------------------------------------------------------

function initBatchQueueTool() {
  const openBtn = document.getElementById("batch-queue-open");
  const modal = document.getElementById("batch-queue-modal");
  if (!openBtn || !modal) return;

  const closeBtn = document.getElementById("batch-queue-close");
  const doneBtn = document.getElementById("batch-queue-done");
  const refreshBtn = document.getElementById("batch-queue-refresh");
  const form = document.getElementById("batch-upload-form");
  const nameInput = document.getElementById("batch-name-input");
  const filesInput = document.getElementById("batch-files-input");
  const templateSelect = document.getElementById("batch-export-template");
  const submitBtn = document.getElementById("batch-submit-btn");
  const statusEl = document.getElementById("batch-queue-status");
  const listContainer = document.getElementById("batch-list-container");
  const detailTitle = document.getElementById("batch-detail-title");
  const detailSummary = document.getElementById("batch-detail-summary");
  const jobsTbody = document.getElementById("batch-jobs-tbody");
  const zipBtn = document.getElementById("batch-export-zip-btn");

  let activeBatchId = null;
  let pollTimer = null;

  const stopPolling = () => {
    if (pollTimer) {
      window.clearInterval(pollTimer);
      pollTimer = null;
    }
  };

  const closeModal = () => {
    stopPolling();
    modal.hidden = true;
  };

  function updateZipHref(batch) {
    if (!zipBtn || !batch) return;
    const tpl = templateSelect?.value || "standard";
    zipBtn.href = `/api/batches/${encodeURIComponent(batch.batch_id)}/export-zip?template=${encodeURIComponent(tpl)}`;
    zipBtn.hidden = (batch.completed_jobs || 0) <= 0;
  }

  function renderBatchDetail(batch) {
    if (!batch) return;
    activeBatchId = batch.batch_id;
    if (detailTitle) {
      detailTitle.textContent = `${batch.name} (${batch.completed_jobs}/${batch.total_jobs} 已完成 · ${batch.progress}%)`;
    }
    if (detailSummary) {
      const qg = batch.quality_gate_summary || { green: 0, yellow: 0, red: 0 };
      detailSummary.hidden = false;
      detailSummary.innerHTML = `
        <span class="phase3-pill neutral">总计 <strong>${batch.total_jobs}</strong> 张</span>
        <span class="phase3-pill green">绿灯 <strong>${qg.green || 0}</strong></span>
        <span class="phase3-pill yellow">黄灯 <strong>${qg.yellow || 0}</strong></span>
        <span class="phase3-pill red">红灯 <strong>${qg.red || 0}</strong></span>
      `;
    }
    updateZipHref(batch);
    if (jobsTbody) {
      const jobs = batch.jobs || [];
      jobsTbody.innerHTML = jobs.length
        ? jobs
            .map((j) => {
              const qg = j.quality_gate_summary || { green: 0, yellow: 0, red: 0 };
              const isDone = j.status === "done" || j.status === "completed";
              const statusCls = isDone ? "green" : j.status === "failed" ? "red" : "yellow";
              const statusLabel = isDone ? "已完成" : j.status === "failed" ? "失败" : j.status === "running" ? "识别中" : "排队中";
              const openAction =
                isDone
                  ? `<button type="button" class="phase3-link-btn" data-open-batch-job="${escapeHtml(j.job_id)}">打开复核</button>`
                  : `<span class="phase3-muted">${escapeHtml(j.progress ?? 0)}%</span>`;
              return `<tr>
                <td title="${escapeHtml(j.original_filename)}">${escapeHtml(j.original_filename)}</td>
                <td><span class="phase3-pill ${statusCls}">${statusLabel}</span></td>
                <td>${Number(j.dimension_count || 0)}</td>
                <td>绿${qg.green || 0} / 黄${qg.yellow || 0} / 红${qg.red || 0}</td>
                <td>${openAction}</td>
              </tr>`;
            })
            .join("")
        : '<tr><td colspan="5" class="phase3-empty-cell">暂无子任务</td></tr>';
    }
  }

  async function loadBatches(selectId = null) {
    try {
      const resp = await fetch("/api/batches?limit=20");
      const data = await resp.json();
      const batches = data.batches || [];
      if (listContainer) {
        if (!batches.length) {
          listContainer.innerHTML = '<div class="phase3-empty-cell">暂无批量任务，请在上方选择多张图纸创建。</div>';
          if (jobsTbody) jobsTbody.innerHTML = '<tr><td colspan="5" class="phase3-empty-cell">未选择批次</td></tr>';
          if (detailSummary) detailSummary.hidden = true;
          if (zipBtn) zipBtn.hidden = true;
          return;
        }
        const targetId = selectId || activeBatchId || batches[0].batch_id;
        listContainer.innerHTML = batches
          .map(
            (b) => `<button type="button" class="phase3-batch-item ${b.batch_id === targetId ? "active" : ""}" data-select-batch="${escapeHtml(b.batch_id)}">
              <div class="phase3-batch-item-name">${escapeHtml(b.name)}</div>
              <div class="phase3-batch-item-meta">${b.completed_jobs}/${b.total_jobs} 完成 · ${b.progress}%</div>
            </button>`
          )
          .join("");
        const current = batches.find((b) => b.batch_id === targetId) || batches[0];
        renderBatchDetail(current);
        const hasRunning = batches.some((b) => b.status === "queued" || b.status === "running");
        if (hasRunning && !pollTimer) {
          pollTimer = window.setInterval(() => {
            if (!modal.hidden) loadBatches(activeBatchId);
          }, 2500);
        } else if (!hasRunning) {
          stopPolling();
        }
      }
    } catch (err) {
      setStatusHint(statusEl, `加载批量队列失败：${err?.message || err}`, true);
    }
  }

  openBtn.addEventListener("click", async () => {
    modal.hidden = false;
    setStatusHint(statusEl, "");
    await loadBatches();
  });

  closeBtn?.addEventListener("click", closeModal);
  doneBtn?.addEventListener("click", closeModal);
  refreshBtn?.addEventListener("click", () => loadBatches(activeBatchId));
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  templateSelect?.addEventListener("change", () => {
    if (activeBatchId && zipBtn) {
      const tpl = templateSelect.value || "standard";
      zipBtn.href = `/api/batches/${encodeURIComponent(activeBatchId)}/export-zip?template=${encodeURIComponent(tpl)}`;
    }
  });

  listContainer?.addEventListener("click", async (e) => {
    const item = e.target.closest("[data-select-batch]");
    if (!item) return;
    const bid = item.getAttribute("data-select-batch");
    if (bid) await loadBatches(bid);
  });

  jobsTbody?.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-open-batch-job]");
    if (!btn) return;
    const jid = btn.getAttribute("data-open-batch-job");
    if (!jid) return;
    closeModal();
    if (typeof window.openHistoryJob === "function") {
      await window.openHistoryJob(jid);
    }
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const files = filesInput?.files;
    if (!files || !files.length) {
      setStatusHint(statusEl, "请先选择至少一张图纸文件。", true);
      return;
    }
    const fd = new FormData();
    for (const f of files) {
      fd.append("files", f, f.name);
    }
    if (nameInput?.value?.trim()) {
      fd.append("name", nameInput.value.trim());
    }
    const providerEl = document.getElementById("recognition-route");
    if (providerEl?.value) {
      fd.append("ocr_provider", providerEl.value);
    }
    const vlmToggle = document.getElementById("vlm-crop-reread-toggle");
    if (vlmToggle) {
      fd.append("vlm_crop_reread", vlmToggle.checked ? "uncertain" : "off");
    }

    if (submitBtn) submitBtn.disabled = true;
    setStatusHint(statusEl, `正在提交 ${files.length} 张图纸至批量队列…`);
    try {
      const resp = await fetch("/api/batches", { method: "POST", body: fd });
      const data = await resp.json();
      if (!resp.ok) {
        setStatusHint(statusEl, `批量提交失败：${data?.detail || resp.status}`, true);
        return;
      }
      if (filesInput) filesInput.value = "";
      if (nameInput) nameInput.value = "";
      setStatusHint(statusEl, `已创建批次“${data.name}”，共 ${data.total_jobs} 张图纸正在后台处理。`);
      await loadBatches(data.batch_id);
    } catch (err) {
      setStatusHint(statusEl, `网络异常：${err?.message || err}`, true);
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initProtectedAreaTool();
  initEcnCompareTool();
  initCustomDictionaryTool();
  initBatchQueueTool();
});
