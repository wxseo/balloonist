/**
 * Open-Core Workbench Enhancements (Native ES Module, zero build step).
 *
 * Bridges Phase 0/1 features cleanly onto the existing workbench without
 * adding bundle tooling:
 * - Hides WeChat login UI automatically in OSS zero-auth mode (/api/config)
 * - Semi-transparent bubble toggle
 * - Mode 3: Click-to-Drop Balloon quick entry
 * - Layer 4 Quality Gate bar, crop preview in review modal, Tab red/yellow jump,
 *   and Rotate 90° + Re-run OCR
 */

import {
  jumpToNextFlagged,
  populateEditCropCard,
  rerunHitRegionOcr,
  updateQualityGateBar,
} from "./quality-gate.js?v=20261202-coss-v6";

let clickBalloonMode = false;
const providerKey = "drawingOcrProvider";
const vlmToggleKey = "drawingOcrVlmEnabled";

function initEnginePreferences() {
  const route = document.getElementById("recognition-route");
  const provider = document.getElementById("ocr-provider");
  const toggle = document.getElementById("vlm-crop-reread-toggle");
  // The idle selector forwards changes to the main route. Config refreshes set both together.
  route.addEventListener("change", () => {
    if (route.value === provider.value) return;
    provider.value = route.value;
    localStorage.setItem(providerKey, route.value);
  });
  provider.addEventListener("change", () => {
    route.value = provider.value;
    localStorage.setItem(providerKey, route.value);
    route.dispatchEvent(new Event("change", { bubbles: true }));
  });
  toggle.addEventListener("change", () => localStorage.setItem(vlmToggleKey, String(toggle.checked)));
}

async function syncEditionConfig() {
  try {
    const resp = await fetch("/api/config");
    if (!resp.ok) return;
    const cfg = await resp.json();
    if (cfg.edition === "oss" && !cfg.enable_wechat_auth && !cfg.auth_required) {
      ["auth-login-btn", "auth-user-menu", "auth-gate", "admin-nav-link"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.hidden = true;
      });
    }
    const canConfigure = Boolean(cfg.can_configure_models);
    ["engine-model-settings-wrap", "idle-model-settings-btn"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.hidden = !canConfigure;
    });

    const availableList = Array.isArray(cfg.available_ocr_providers) && cfg.available_ocr_providers.length
      ? cfg.available_ocr_providers
      : ["rapidocr"];
    const preferredProvider = availableList.includes(cfg.default_ocr_provider)
      ? cfg.default_ocr_provider
      : availableList[0];
    const savedProvider = localStorage.getItem(providerKey);
    const selectedProvider = availableList.includes(savedProvider) ? savedProvider : preferredProvider;

    ["ocr-provider", "recognition-route", "coss-idle-route-mirror"].forEach((id) => {
      const select = document.getElementById(id);
      if (!select) return;
      select.replaceChildren();
      availableList.forEach((providerId) => {
        const opt = document.createElement("option");
        opt.value = providerId;
        const labelKey = `provider.${providerId}`;
        if (Object.hasOwn(I18N.zh, labelKey)) {
          opt.dataset.i18n = labelKey;
          opt.textContent = t(labelKey);
        } else {
          opt.textContent = providerId;
        }
        select.appendChild(opt);
      });
      select.value = selectedProvider;
    });
    document.getElementById("recognition-route").dispatchEvent(new Event("change", { bubbles: true }));
    const vlmWrap = document.getElementById("vlm-crop-reread-wrap");
    const toggle = document.getElementById("vlm-crop-reread-toggle");
    const enabled = localStorage.getItem(vlmToggleKey);
    toggle.value = cfg.vlm_crop_reread === "all" ? "all" : "uncertain";
    toggle.checked = enabled === null ? ["uncertain", "all"].includes(cfg.vlm_crop_reread) : enabled === "true";
    const vlmBadge = document.getElementById("local-vlm-status-badge");
    if (vlmWrap) {
      if (cfg.local_vlm?.available) {
        vlmWrap.hidden = false;
        if (vlmBadge) {
          const shortModel = String(cfg.local_vlm.model || "Local VLM").split("/").pop();
          vlmBadge.dataset.model = shortModel;
          vlmBadge.textContent = t("models.vlmOnline", { model: shortModel });
        }
      } else {
        vlmWrap.hidden = true;
      }
    }
  } catch {
    // Ignore transient startup errors
  }
}

function initModelSettingsModal() {
  const modal = document.getElementById("model-settings-modal");
  const openBtns = [
    document.getElementById("open-model-settings-btn"),
    document.getElementById("idle-model-settings-btn"),
  ].filter(Boolean);
  const closeBtn = document.getElementById("model-settings-close");
  const cancelBtn = document.getElementById("model-settings-cancel");
  const saveBtn = document.getElementById("model-settings-save");
  const testBtn = document.getElementById("ms-vlm-test-btn");
  const enginePopover = document.getElementById("coss-engine-popover");
  if (!modal || !openBtns.length) return;

  const baseUrlInput = document.getElementById("ms-vlm-base-url");
  const modelInput = document.getElementById("ms-vlm-model");
  const apiKeyInput = document.getElementById("ms-vlm-api-key");
  const cropModeSelect = document.getElementById("ms-vlm-crop-mode");
  const vlmLivePill = document.getElementById("ms-vlm-live-pill");
  const vlmKeyHint = document.getElementById("ms-vlm-key-hint");
  const clearVlmWrap = document.getElementById("ms-clear-vlm-key-wrap");
  const clearVlmCheck = document.getElementById("ms-clear-vlm-key");
  const testMsg = document.getElementById("ms-vlm-test-msg");
  const detectedModelsEl = document.getElementById("ms-vlm-detected-models");
  const providerListEl = document.getElementById("ms-ocr-provider-list");
  const sfInput = document.getElementById("ms-sf-api-key");
  const aliyunInput = document.getElementById("ms-aliyun-appcode");
  const baiduKeyInput = document.getElementById("ms-baidu-api-key");
  const baiduSecInput = document.getElementById("ms-baidu-secret-key");
  const saveStatus = document.getElementById("ms-save-status");

  const closeModal = () => {
    modal.hidden = true;
  };

  const renderSettings = (data) => {
    baseUrlInput.value = data.vlm_base_url || "";
    modelInput.value = data.vlm_model || "";
    apiKeyInput.value = "";
    cropModeSelect.value = data.vlm_crop_reread || "off";
    cropModeSelect.dataset.savedMode = cropModeSelect.value;
    clearVlmCheck.checked = false;
    clearVlmWrap.hidden = !data.has_vlm_api_key;
    vlmKeyHint.dataset.i18n = data.has_vlm_api_key ? "models.savedKey" : "models.localKey";
    vlmKeyHint.textContent = t(vlmKeyHint.dataset.i18n);

    if (data.vlm_status?.available) {
      delete vlmLivePill.dataset.i18n;
      const model = String(data.vlm_status.model || "VLM").split("/").pop();
      vlmLivePill.textContent = t("models.vlmOnline", { model });
      vlmLivePill.className = "coss-ms-pill online";
    } else if (data.vlm_base_url && data.vlm_model) {
      vlmLivePill.dataset.i18n = "models.configuredOffline";
      vlmLivePill.textContent = t(vlmLivePill.dataset.i18n);
      vlmLivePill.className = "coss-ms-pill neutral";
    } else {
      vlmLivePill.dataset.i18n = "models.unconfigured";
      vlmLivePill.textContent = t(vlmLivePill.dataset.i18n);
      vlmLivePill.className = "coss-ms-pill neutral";
    }

    if (providerListEl && Array.isArray(data.providers)) {
      providerListEl.replaceChildren();
      data.providers.forEach((p) => {
        const row = document.createElement("div");
        row.className = "coss-ms-provider-item";
        const info = document.createElement("div");
        const title = document.createElement("strong");
        const labelKey = `provider.${p.id}`;
        title.textContent = Object.hasOwn(I18N.zh, labelKey) ? t(labelKey) : p.label;
        const hint = document.createElement("small");
        hint.textContent = p.hint;
        info.append(title, hint);
        const pill = document.createElement("span");
        pill.className = `coss-ms-pill ${p.available ? "online" : "neutral"}`;
        pill.textContent = p.available ? "可用" : "未就绪";
        row.append(info, pill);
        providerListEl.appendChild(row);
      });
    }

    sfInput.value = "";
    aliyunInput.value = "";
    baiduKeyInput.value = "";
    baiduSecInput.value = "";
    document.getElementById("ms-sf-key-status").textContent = data.has_siliconflow_api_key ? "（已配置）" : "";
    document.getElementById("ms-aliyun-key-status").textContent = data.has_aliyun_appcode ? "（已配置）" : "";
    document.getElementById("ms-baidu-key-status").textContent = data.has_baidu_keys ? "（已配置）" : "";
    document.getElementById("ms-clear-sf-wrap").hidden = !data.has_siliconflow_api_key;
    document.getElementById("ms-clear-aliyun-wrap").hidden = !data.has_aliyun_appcode;
    document.getElementById("ms-clear-baidu-wrap").hidden = !data.has_baidu_keys;
    document.getElementById("ms-clear-sf").checked = false;
    document.getElementById("ms-clear-aliyun").checked = false;
    document.getElementById("ms-clear-baidu").checked = false;
  };

  const openModal = async () => {
    if (enginePopover) enginePopover.hidden = true;
    saveStatus.textContent = "";
    saveStatus.className = "coss-ms-save-status";
    testMsg.textContent = "";
    testMsg.className = "coss-ms-test-msg";
    detectedModelsEl.hidden = true;
    modal.hidden = false;
    try {
      const resp = await fetch("/api/settings/models");
      if (!resp.ok) throw new Error(`加载配置失败（${resp.status}）`);
      renderSettings(await resp.json());
    } catch (err) {
      saveStatus.textContent = err.message || "加载配置失败";
      saveStatus.className = "coss-ms-save-status err";
    }
  };

  openBtns.forEach((btn) => btn.addEventListener("click", openModal));
  closeBtn?.addEventListener("click", closeModal);
  cancelBtn?.addEventListener("click", closeModal);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) closeModal();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !modal.hidden) closeModal();
  });

  modal.querySelectorAll("[data-vlm-preset-url]").forEach((btn) => {
    btn.addEventListener("click", () => {
      baseUrlInput.value = btn.dataset.vlmPresetUrl || "";
      if (btn.dataset.vlmPresetModel) {
        modelInput.value = btn.dataset.vlmPresetModel;
      }
      testMsg.textContent = "";
    });
  });

  testBtn?.addEventListener("click", async () => {
    testBtn.disabled = true;
    testMsg.textContent = "正在探测接口…";
    testMsg.className = "coss-ms-test-msg";
    detectedModelsEl.hidden = true;
    try {
      const resp = await fetch("/api/settings/models/test-vlm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          vlm_base_url: baseUrlInput.value.trim(),
          vlm_api_key: apiKeyInput.value.trim(),
          vlm_model: modelInput.value.trim(),
        }),
      });
      const result = await resp.json();
      if (result.ok) {
        testMsg.textContent = result.message || "连接成功";
        testMsg.className = "coss-ms-test-msg ok";
        if (!modelInput.value.trim() && result.suggested_model) {
          modelInput.value = result.suggested_model;
        }
        if (Array.isArray(result.models) && result.models.length) {
          detectedModelsEl.replaceChildren();
          result.models.slice(0, 12).forEach((m) => {
            const chip = document.createElement("button");
            chip.type = "button";
            chip.className = "coss-ms-model-chip";
            chip.textContent = m;
            chip.addEventListener("click", () => { modelInput.value = m; });
            detectedModelsEl.appendChild(chip);
          });
          detectedModelsEl.hidden = false;
        }
      } else {
        testMsg.textContent = result.error || "连接失败";
        testMsg.className = "coss-ms-test-msg err";
      }
    } catch (err) {
      testMsg.textContent = err.message || "连接探测失败";
      testMsg.className = "coss-ms-test-msg err";
    } finally {
      testBtn.disabled = false;
    }
  });

  saveBtn?.addEventListener("click", async () => {
    saveBtn.disabled = true;
    saveStatus.textContent = "正在保存…";
    saveStatus.className = "coss-ms-save-status";
    try {
      const payload = {
        vlm_base_url: baseUrlInput.value.trim(),
        vlm_model: modelInput.value.trim(),
        vlm_api_key: apiKeyInput.value.trim(),
        vlm_crop_reread: cropModeSelect.value,
        clear_vlm_api_key: clearVlmCheck.checked,
        siliconflow_api_key: sfInput.value.trim(),
        clear_siliconflow_api_key: document.getElementById("ms-clear-sf").checked,
        aliyun_appcode: aliyunInput.value.trim(),
        clear_aliyun_appcode: document.getElementById("ms-clear-aliyun").checked,
        baidu_api_key: baiduKeyInput.value.trim(),
        baidu_secret_key: baiduSecInput.value.trim(),
        clear_baidu_keys: document.getElementById("ms-clear-baidu").checked,
      };
      const resp = await fetch("/api/settings/models", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) {
        const errPayload = await resp.json().catch(() => ({}));
        throw new Error(errPayload.detail || `保存失败（${resp.status}）`);
      }
      const updated = await resp.json();
      if (updated.vlm_crop_reread !== cropModeSelect.dataset.savedMode) {
        localStorage.removeItem(vlmToggleKey);
      }
      renderSettings(updated);
      await syncEditionConfig();
      saveStatus.textContent = "已保存并立即生效";
      saveStatus.className = "coss-ms-save-status ok";
    } catch (err) {
      saveStatus.textContent = err.message || "保存失败";
      saveStatus.className = "coss-ms-save-status err";
    } finally {
      saveBtn.disabled = false;
    }
  });
}

function initTranslucentBubblesToggle() {
  const toggle = document.getElementById("toggle-translucent-bubbles");
  if (!toggle) return;
  toggle.addEventListener("change", () => {
    document.body.classList.toggle("bubbles-translucent", toggle.checked);
  });
}

function initClickToDropBalloonMode() {
  const btn = document.getElementById("click-balloon-toggle");
  if (!btn) return;

  const setActive = (next) => {
    clickBalloonMode = Boolean(next);
    btn.setAttribute("aria-pressed", String(clickBalloonMode));
    btn.classList.toggle("active", clickBalloonMode);
    document.body.classList.toggle("click-balloon-mode", clickBalloonMode);
    window.drawingOcrClickBalloonMode = clickBalloonMode;
  };

  btn.addEventListener("click", () => {
    setActive(!clickBalloonMode);
  });

  // Exit click-balloon mode on Escape when no modal is open
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !clickBalloonMode) return;
    const modal = document.getElementById("gdt-edit-modal");
    if (modal && !modal.hidden) return;
    setActive(false);
  });

  // Track pointerdown position so Space+drag panning never triggers a false drop
  let downPos = null;
  document.addEventListener("pointerdown", (event) => {
    if (!clickBalloonMode || event.button !== 0) {
      downPos = null;
      return;
    }
    downPos = { x: event.clientX, y: event.clientY };
  });

  document.addEventListener("click", (event) => {
    if (!clickBalloonMode) return;
    if (downPos) {
      const moved = Math.hypot(event.clientX - downPos.x, event.clientY - downPos.y);
      downPos = null;
      if (moved > 6) return;
    }
    if (
      event.target?.closest?.(
        ".bubble-callout, .context-menu, .canvas-fixed-controls, .coss-canvas-overlay, .protected-area-box, .modal-overlay, .annotation-resize-handle",
      )
    ) {
      return;
    }
    const figure = event.target?.closest?.(".drawing-figure");
    if (!figure) return;
    const img = figure.querySelector("img");
    if (!img) return;
    const rect = img.getBoundingClientRect();
    if (
      event.clientX < rect.left
      || event.clientX > rect.right
      || event.clientY < rect.top
      || event.clientY > rect.bottom
    ) {
      return;
    }
    const relX = (event.clientX - rect.left) / Math.max(1, rect.width);
    const relY = (event.clientY - rect.top) / Math.max(1, rect.height);
    const natW = img.naturalWidth || rect.width;
    const natH = img.naturalHeight || rect.height;
    const cx = relX * natW;
    const cy = relY * natH;
    const half = Math.max(18, Math.min(natW, natH) * 0.018);

    const detail = {
      figure,
      clientX: event.clientX,
      clientY: event.clientY,
      bbox: [cx - half, cy - half, cx + half, cy + half],
    };
    window.dispatchEvent(new CustomEvent("drawing-ocr:click-drop-balloon", { detail }));
  });
}

function initQualityGateHooks() {
  const modal = document.getElementById("gdt-edit-modal");
  const jumpBtn = document.getElementById("qg-next-review-btn");
  const nextFlaggedBtn = document.getElementById("edit-next-flagged");
  const rerun0 = document.getElementById("edit-rerun-ocr-0");
  const rerun90 = document.getElementById("edit-rerun-ocr-90");

  const getHits = () => (typeof window.currentGdtDimensions !== "undefined" ? window.currentGdtDimensions : []);
  const getJobId = () => (typeof window.currentJobId !== "undefined" ? window.currentJobId : null);
  const getCurrentBubbleValue = () => {
    const bubbleInput = document.getElementById("edit-bubble-number");
    return bubbleInput ? String(bubbleInput.value).trim() : "";
  };
  const getActiveHit = () => {
    const num = getCurrentBubbleValue();
    return getHits().find((h) => String(h.bubble_number) === num) || null;
  };
  const refreshActiveCropCard = (explicitHit = null) => {
    const hit = explicitHit || getActiveHit();
    populateEditCropCard(getJobId(), hit);
    updateQualityGateBar(getHits());
  };

  if (modal) {
    const observer = new MutationObserver(() => {
      if (!modal.hidden) {
        refreshActiveCropCard();
      } else {
        updateQualityGateBar(getHits());
      }
    });
    observer.observe(modal, { attributes: true, attributeFilter: ["hidden"] });
  }

  const doJump = (reverse = false) => {
    if (typeof window.openEditModalForBubble === "function") {
      const currentNum = modal && !modal.hidden ? getCurrentBubbleValue() : null;
      const target = jumpToNextFlagged(getHits(), window.openEditModalForBubble, reverse, currentNum);
      if (target) {
        refreshActiveCropCard(target);
      }
    }
  };

  jumpBtn?.addEventListener("click", () => doJump(false));
  nextFlaggedBtn?.addEventListener("click", () => doJump(false));
  rerun0?.addEventListener("click", () => rerunHitRegionOcr(getJobId(), getActiveHit(), 0));
  rerun90?.addEventListener("click", () => rerunHitRegionOcr(getJobId(), getActiveHit(), 90));

  // Keyboard Tab rapid jump across Red & Yellow items when not typing in an input
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    const tag = (document.activeElement?.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select") return;
    const hits = getHits();
    if (!hits.length) return;
    const currentNum = modal && !modal.hidden ? getCurrentBubbleValue() : null;
    const target = jumpToNextFlagged(hits, window.openEditModalForBubble, event.shiftKey, currentNum);
    if (target) {
      refreshActiveCropCard(target);
      event.preventDefault();
    }
  });

  // Periodic lightweight sync for gate summary bar when jobs finish polling
  window.setInterval(() => {
    const hits = getHits();
    if (hits.length) updateQualityGateBar(hits);
  }, 1500);
}

document.addEventListener("DOMContentLoaded", () => {
  initEnginePreferences();
  syncEditionConfig();
  initModelSettingsModal();
  initTranslucentBubblesToggle();
  initClickToDropBalloonMode();
  initQualityGateHooks();
});
