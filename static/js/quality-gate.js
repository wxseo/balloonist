/**
 * Layer 4 Quality Gate & Review Modal "Three-Piece Suite" (Native ES Module, zero build).
 *
 * Provides:
 * 1. Green / Yellow / Red gate counter bar.
 * 2. Tab / Shift+Tab rapid jump strictly across Red & Yellow items.
 * 3. Side-by-side high-res original crop preview (crop_image_ref) + rule warnings
 *    inside #gdt-edit-modal, plus in-modal "Re-run OCR" & "Rotate 90° Re-run OCR".
 */

let currentRotationDeg = 0;
let lastFlaggedIndex = -1;

export function getGateStatus(hit) {
  const props = hit?.properties || {};
  const reviewStatus = props.review_status || props.review_state?.status;
  if (hit?.manual || reviewStatus === "confirmed" || reviewStatus === "resolved") {
    return "green";
  }
  const gate = props.quality_gate;
  if (gate?.gate_status) return gate.gate_status;
  return "green";
}

export function getFlaggedHits(hits) {
  return (hits || []).filter((hit) => {
    const status = getGateStatus(hit);
    return status === "red" || status === "yellow";
  });
}

export function updateQualityGateBar(hits) {
  const bar = document.getElementById("quality-gate-bar");
  if (!bar) return;
  if (!Array.isArray(hits) || hits.length === 0) {
    bar.hidden = true;
    return;
  }
  let green = 0;
  let yellow = 0;
  let red = 0;
  for (const hit of hits) {
    const s = getGateStatus(hit);
    if (s === "red") red += 1;
    else if (s === "yellow") yellow += 1;
    else green += 1;
  }
  const gEl = document.getElementById("qg-green-count");
  const yEl = document.getElementById("qg-yellow-count");
  const rEl = document.getElementById("qg-red-count");
  if (gEl) gEl.textContent = String(green);
  if (yEl) yEl.textContent = String(yellow);
  if (rEl) rEl.textContent = String(red);
  bar.hidden = false;
}

function renderClientCropDataUrl(hit) {
  if (!hit || !Array.isArray(hit.bbox) || hit.bbox.length !== 4) return null;
  const page = String(hit.page || 1);
  const pageImg =
    document.querySelector(`.preview-item[data-page="${page}"] .drawing-stage img`)
    || document.querySelector(".drawing-stage img");
  if (!pageImg || !pageImg.complete || !pageImg.naturalWidth || !pageImg.naturalHeight) return null;
  const [x1, y1, x2, y2] = hit.bbox.map(Number);
  if (![x1, y1, x2, y2].every(Number.isFinite)) return null;
  const natW = pageImg.naturalWidth;
  const natH = pageImg.naturalHeight;
  const rawW = Math.max(1, x2 - x1);
  const rawH = Math.max(1, y2 - y1);
  const padX = Math.max(24, rawW * 0.45);
  const padY = Math.max(24, rawH * 0.65);
  const sx = Math.max(0, Math.floor(x1 - padX));
  const sy = Math.max(0, Math.floor(y1 - padY));
  const sw = Math.min(natW - sx, Math.ceil(rawW + padX * 2));
  const sh = Math.min(natH - sy, Math.ceil(rawH + padY * 2));
  if (sw <= 1 || sh <= 1) return null;
  try {
    const canvas = document.createElement("canvas");
    canvas.width = sw;
    canvas.height = sh;
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    ctx.drawImage(pageImg, sx, sy, sw, sh, 0, 0, sw, sh);
    // Draw a subtle highlight box around the exact annotation region
    ctx.strokeStyle = "#10b981";
    ctx.lineWidth = Math.max(2, Math.round(Math.min(sw, sh) * 0.015));
    ctx.strokeRect(x1 - sx, y1 - sy, rawW, rawH);
    return canvas.toDataURL("image/png");
  } catch {
    return null;
  }
}

export function populateEditCropCard(jobId, hit) {
  const card = document.getElementById("edit-crop-review-card");
  const img = document.getElementById("edit-crop-preview-img");
  const badge = document.getElementById("edit-gate-badge");
  const routeLabel = document.getElementById("edit-source-route-label");
  const warningsList = document.getElementById("edit-validation-warnings");
  if (!card) return;
  if (!hit) {
    if (img) {
      img.removeAttribute("src");
      img.hidden = true;
    }
    card.hidden = true;
    return;
  }

  currentRotationDeg = 0;
  const props = hit.properties || {};
  const cropRef = props.crop_image_ref;
  const gate = props.quality_gate || { gate_status: "green", combined_confidence: 1.0, validation_warnings: [] };
  const rerun90Btn = document.getElementById("edit-rerun-ocr-90");
  if (rerun90Btn) {
    rerun90Btn.textContent = "旋转 90° 重识别";
  }

  let hasImage = false;
  if (img) {
    img.style.transform = "";
    img.onerror = null;
    if (cropRef && jobId) {
      hasImage = true;
      img.hidden = false;
      img.onerror = () => {
        const fallbackUrl = renderClientCropDataUrl(hit);
        if (fallbackUrl) {
          img.onerror = null;
          img.src = fallbackUrl;
          img.hidden = false;
        } else {
          img.hidden = true;
        }
      };
      img.src = `/api/jobs/${encodeURIComponent(jobId)}/${cropRef}`;
    } else {
      const clientCrop = renderClientCropDataUrl(hit);
      if (clientCrop) {
        hasImage = true;
        img.src = clientCrop;
        img.hidden = false;
      } else {
        img.removeAttribute("src");
        img.hidden = true;
      }
    }
  }

  if (badge) {
    const status = gate.gate_status || "green";
    badge.className = `qg-pill qg-${status}`;
    const confPct = Number.isFinite(gate.combined_confidence)
      ? ` ${Math.round(gate.combined_confidence * 100)}%`
      : "";
    badge.textContent = `${status.toUpperCase()}${confPct}`;
  }
  if (routeLabel) {
    routeLabel.textContent = props.source_route ? `来源: ${props.source_route}` : "";
  }
  if (warningsList) {
    const warnings = Array.isArray(gate.validation_warnings) ? gate.validation_warnings : [];
    warningsList.replaceChildren();
    if (warnings.length > 0) {
      for (const w of warnings) {
        const li = document.createElement("li");
        li.textContent = String(w);
        warningsList.appendChild(li);
      }
      warningsList.hidden = false;
    } else {
      warningsList.hidden = true;
    }
  }
  card.hidden = !hasImage && !(gate.validation_warnings?.length) && !props.source_route;
}

export async function rerunHitRegionOcr(jobId, hit, rotationStep = 0) {
  if (!jobId || !hit || !Array.isArray(hit.bbox) || hit.bbox.length !== 4) return null;
  currentRotationDeg = (currentRotationDeg + rotationStep) % 360;
  const img = document.getElementById("edit-crop-preview-img");
  const btn0 = document.getElementById("edit-rerun-ocr-0");
  const btn90 = document.getElementById("edit-rerun-ocr-90");
  if (img) {
    // Match PIL Image.rotate(rotation_deg) which rotates counter-clockwise
    const isQuarterTurn = currentRotationDeg === 90 || currentRotationDeg === 270;
    img.style.transform = currentRotationDeg
      ? `rotate(${-currentRotationDeg}deg)${isQuarterTurn ? " scale(0.86)" : ""}`
      : "";
  }
  const activeBtn = rotationStep ? btn90 : btn0;
  const idleLabel = rotationStep
    ? (currentRotationDeg ? `旋转 90° 重识别 (${currentRotationDeg}°)` : "旋转 90° 重识别")
    : "重跑 OCR";
  if (btn0) btn0.disabled = true;
  if (btn90) btn90.disabled = true;
  if (activeBtn) activeBtn.textContent = "识别中…";

  try {
    const resp = await fetch(`/api/jobs/${encodeURIComponent(jobId)}/region-ocr`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        page: hit.page || 1,
        bbox: hit.bbox,
        rotation_deg: currentRotationDeg,
      }),
    });
    if (!resp.ok) return null;
    const payload = await resp.json();
    const candidate = payload?.gdt_dimensions?.[0];
    const rawText = candidate?.text || payload?.ocr_items?.map((i) => i.text).join(" ") || "";
    if (rawText) {
      const textInput = document.getElementById("edit-dimension-text");
      if (textInput) textInput.value = rawText;
      if (candidate?.nominal) {
        const nomInput = document.getElementById("edit-nominal");
        if (nomInput) nomInput.value = candidate.nominal;
      }
      if (candidate?.upper != null) {
        const upInput = document.getElementById("edit-upper");
        if (upInput) upInput.value = candidate.upper;
      }
      if (candidate?.lower != null) {
        const lowInput = document.getElementById("edit-lower");
        if (lowInput) lowInput.value = candidate.lower;
      }
    }
    return payload;
  } finally {
    if (btn0) {
      btn0.disabled = false;
      btn0.textContent = "重跑 OCR";
    }
    if (btn90) {
      btn90.disabled = false;
      btn90.textContent = currentRotationDeg ? `旋转 90° 重识别 (${currentRotationDeg}°)` : "旋转 90° 重识别";
    }
    if (activeBtn && !rotationStep) {
      activeBtn.textContent = idleLabel;
    }
  }
}

export function jumpToNextFlagged(hits, openModalFn, reverse = false, currentBubbleNumber = null) {
  const flagged = getFlaggedHits(hits);
  if (flagged.length === 0) return null;
  if (currentBubbleNumber !== null && currentBubbleNumber !== undefined && String(currentBubbleNumber).trim() !== "") {
    const currentIdx = flagged.findIndex((item) => String(item.bubble_number) === String(currentBubbleNumber).trim());
    if (currentIdx >= 0) {
      lastFlaggedIndex = currentIdx;
    }
  }
  if (reverse) {
    lastFlaggedIndex = lastFlaggedIndex <= 0 ? flagged.length - 1 : lastFlaggedIndex - 1;
  } else {
    lastFlaggedIndex = (lastFlaggedIndex + 1) % flagged.length;
  }
  const target = flagged[lastFlaggedIndex];
  if (target && typeof openModalFn === "function") {
    openModalFn(target.bubble_number);
    return target;
  }
  return null;
}
