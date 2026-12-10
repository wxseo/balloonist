/**
 * coss/ui CAD Workbench Controller (Native ES Module, zero build step)
 *
 * Powers the redesigned /app layout without altering app.js core logic:
 * - Syncs idle vs. active canvas-first mode (body.coss-idle-mode)
 * - Controls coss/ui popovers (Engine, Layers & Bubbles, Advanced Tools)
 * - Syncs idle inline route selector & topbar engine pill with #recognition-route
 * - Wires CAD Tool Rail cursor mode, topbar Excel CTA, Inspector toggle (]),
 *   and Right-Inspector <-> Bottom Wide-Table Dock toggle
 */

const DOCK_STORAGE_KEY = "drawingOcrInspectorDock";
const BOTTOM_HEIGHT_STORAGE_KEY = "drawingOcrBottomPanelHeight";

const ENGINE_SHORT_LABELS = {
  rapidocr: "RapidOCR",
  local_paddle: "PaddleOCR",
  qwen3_vl_30b_a3b: "Qwen3-VL",
};

function setupPopovers() {
  const pairs = [
    { triggerId: "coss-engine-trigger", popoverId: "coss-engine-popover", closeOnItemClick: false },
    { triggerId: "coss-layers-toggle", popoverId: "coss-layers-popover", closeOnItemClick: false },
    { triggerId: "coss-tools-toggle", popoverId: "coss-tools-popover", closeOnItemClick: true },
  ];

  const entries = pairs
    .map(({ triggerId, popoverId, closeOnItemClick }) => ({
      trigger: document.getElementById(triggerId),
      popover: document.getElementById(popoverId),
      closeOnItemClick,
    }))
    .filter((item) => item.trigger && item.popover);

  const closeAll = (exceptPopover = null) => {
    for (const item of entries) {
      if (item.popover !== exceptPopover && !item.popover.hidden) {
        item.popover.hidden = true;
        item.trigger.setAttribute("aria-expanded", "false");
      }
    }
  };

  for (const item of entries) {
    item.trigger.addEventListener("click", (event) => {
      event.stopPropagation();
      const willOpen = item.popover.hidden;
      closeAll(willOpen ? item.popover : null);
      item.popover.hidden = !willOpen;
      item.trigger.setAttribute("aria-expanded", String(willOpen));
    });

    if (item.closeOnItemClick) {
      item.popover.addEventListener("click", (event) => {
        if (event.target.closest("button")) {
          closeAll();
        }
      });
    }
  }

  document.addEventListener("click", (event) => {
    const insideAny = entries.some(
      (item) => item.trigger.contains(event.target) || item.popover.contains(event.target),
    );
    if (!insideAny) closeAll();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeAll();
    }
  });
}

function setupEngineSync() {
  const primaryRoute = document.getElementById("recognition-route");
  const idleMirror = document.getElementById("coss-idle-route-mirror");
  const engineLabel = document.getElementById("coss-engine-label");
  if (!primaryRoute) return;

  const updateLabels = () => {
    const val = primaryRoute.value;
    if (engineLabel) {
      engineLabel.textContent = ENGINE_SHORT_LABELS[val] || primaryRoute.selectedOptions?.[0]?.textContent?.split(" ")[0] || val;
    }
    if (idleMirror && idleMirror.value !== val) {
      idleMirror.value = val;
    }
  };

  primaryRoute.addEventListener("change", updateLabels);

  if (idleMirror) {
    idleMirror.addEventListener("change", () => {
      if (primaryRoute.value !== idleMirror.value) {
        primaryRoute.value = idleMirror.value;
        primaryRoute.dispatchEvent(new Event("change", { bubbles: true }));
      }
      updateLabels();
    });
  }

  // Sync after /api/config updates default_ocr_provider
  updateLabels();
  window.setTimeout(updateLabels, 400);
}

function setupIdleActiveModeSync() {
  const idleState = document.getElementById("idle-state");
  const topbarExportBtn = document.getElementById("coss-topbar-export-btn");
  const inspectorToggleBtn = document.getElementById("coss-inspector-toggle");
  const workspace = document.querySelector(".workspace");
  const toggleSidePanelBtn = document.getElementById("toggle-side-panel");
  const annotationExportBtn = document.getElementById("annotation-export-excel");

  const syncIdleClass = () => {
    const isIdle = Boolean(idleState && !idleState.hidden);
    document.body.classList.toggle("coss-idle-mode", isIdle);
    if (topbarExportBtn) topbarExportBtn.hidden = isIdle;
    if (inspectorToggleBtn) inspectorToggleBtn.hidden = isIdle;
  };

  const syncInspectorBtnState = () => {
    if (!inspectorToggleBtn || !workspace) return;
    const isOpen = !workspace.classList.contains("side-collapsed");
    inspectorToggleBtn.setAttribute("aria-pressed", String(isOpen));
  };

  if (idleState) {
    const idleObserver = new MutationObserver(syncIdleClass);
    idleObserver.observe(idleState, { attributes: true, attributeFilter: ["hidden"] });
  }

  if (workspace) {
    const wsObserver = new MutationObserver(syncInspectorBtnState);
    wsObserver.observe(workspace, { attributes: true, attributeFilter: ["class"] });
  }

  topbarExportBtn?.addEventListener("click", () => {
    annotationExportBtn?.click();
  });

  inspectorToggleBtn?.addEventListener("click", () => {
    toggleSidePanelBtn?.click();
  });

  // Keyboard shortcut `]` to toggle inspector open/collapsed
  document.addEventListener("keydown", (event) => {
    if (event.key !== "]" || event.metaKey || event.ctrlKey || event.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || document.activeElement?.isContentEditable) {
      return;
    }
    if (document.body.classList.contains("coss-idle-mode")) return;
    event.preventDefault();
    toggleSidePanelBtn?.click();
  });

  syncIdleClass();
  syncInspectorBtnState();
}

function setupDockPositionToggle() {
  const dockToggleBtn = document.getElementById("coss-dock-position-toggle");
  const sideResizer = document.getElementById("side-resizer");
  const toggleSidePanelBtn = document.getElementById("toggle-side-panel");
  const workspace = document.querySelector(".workspace");
  if (!dockToggleBtn) return;

  const savedHeight = Number(window.localStorage.getItem(BOTTOM_HEIGHT_STORAGE_KEY));
  if (savedHeight >= 180 && savedHeight <= 640) {
    document.documentElement.style.setProperty("--bottom-panel-height", `${savedHeight}px`);
  }

  const applyDockMode = (mode) => {
    const isBottom = mode === "bottom";
    document.body.classList.toggle("coss-dock-bottom", isBottom);
    dockToggleBtn.setAttribute("aria-pressed", String(isBottom));
    dockToggleBtn.title = isBottom ? "切换到右侧检验面板" : "切换到底部宽表模式（完整展开8列）";
    if (sideResizer) {
      sideResizer.setAttribute("aria-orientation", isBottom ? "horizontal" : "vertical");
    }
    if (toggleSidePanelBtn && workspace) {
      const collapsed = workspace.classList.contains("side-collapsed");
      toggleSidePanelBtn.textContent = isBottom ? (collapsed ? "⌃" : "⌄") : (collapsed ? "‹" : "›");
    }
    window.dispatchEvent(new Event("resize"));
  };

  const initialMode = window.localStorage.getItem(DOCK_STORAGE_KEY) === "bottom" ? "bottom" : "right";
  applyDockMode(initialMode);

  dockToggleBtn.addEventListener("click", () => {
    const nextMode = document.body.classList.contains("coss-dock-bottom") ? "right" : "bottom";
    window.localStorage.setItem(DOCK_STORAGE_KEY, nextMode);
    applyDockMode(nextMode);
  });
}

function setupCadToolRail() {
  const cursorBtn = document.getElementById("coss-cursor-mode");
  const toolButtons = [
    document.getElementById("manual-annotation-toggle"),
    document.getElementById("click-balloon-toggle"),
    document.getElementById("protected-area-toggle"),
  ].filter(Boolean);

  if (!cursorBtn || !toolButtons.length) return;

  const isToolActive = (btn) =>
    btn.getAttribute("aria-pressed") === "true" || btn.classList.contains("active");

  const syncCursorActive = () => {
    const anyToolActive = toolButtons.some(isToolActive);
    cursorBtn.classList.toggle("active", !anyToolActive);
    cursorBtn.setAttribute("aria-pressed", String(!anyToolActive));
  };

  // Mutually exclude the 3 drawing tools so switching modes takes a single click
  for (const btn of toolButtons) {
    btn.addEventListener(
      "click",
      () => {
        const willActivate = !isToolActive(btn);
        if (!willActivate) return;
        for (const other of toolButtons) {
          if (other !== btn && isToolActive(other)) {
            other.click();
          }
        }
      },
      { capture: true },
    );
  }

  cursorBtn.addEventListener("click", () => {
    for (const btn of toolButtons) {
      if (isToolActive(btn)) {
        btn.click();
      }
    }
    syncCursorActive();
  });

  const observer = new MutationObserver(syncCursorActive);
  for (const btn of toolButtons) {
    observer.observe(btn, { attributes: true, attributeFilter: ["aria-pressed", "class"] });
  }
  syncCursorActive();
}

function boot() {
  setupPopovers();
  setupEngineSync();
  setupIdleActiveModeSync();
  setupDockPositionToggle();
  setupCadToolRail();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", boot, { once: true });
} else {
  boot();
}
