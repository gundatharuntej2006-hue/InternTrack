// Island loader. A template marks a mount point with
//   <div data-island="landing" data-props-id="landing-data"></div>
// and (optionally) {{ data|json_script:"landing-data" }}. This file decides whether 3D can run,
// then lazy-loads only that page's experience. Without WebGL, with reduced motion, or if anything
// fails, the server-rendered page underneath is untouched and fully usable.
import { createRoot } from "react-dom/client";
import { lazy, Suspense } from "react";

const experiences = {
  landing: lazy(() => import("./experiences/Landing.jsx")),
  gate: lazy(() => import("./experiences/Gate.jsx")),
  ambient: lazy(() => import("./experiences/Ambient.jsx")),
};

function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGL2RenderingContext && c.getContext("webgl2")) || !!c.getContext("webgl");
  } catch {
    return false;
  }
}

const reduceMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
const canRun = webglAvailable() && !reduceMotion;
document.documentElement.classList.toggle("has-3d", canRun);

// Set while we tear scenes down on purpose, so the resulting context loss is not read as a failure.
window.__itUnmounting = false;

function readProps(el) {
  const id = el.dataset.propsId;
  if (!id) return {};
  try {
    return JSON.parse(document.getElementById(id)?.textContent || "{}");
  } catch {
    return {};
  }
}

let roots = [];

function mountAll() {
  document.querySelectorAll("[data-island]").forEach((el) => {
    const Experience = experiences[el.dataset.island];
    if (!Experience) return;
    const root = createRoot(el);
    root.render(
      <Suspense fallback={null}>
        <Experience {...readProps(el)} host={el} />
      </Suspense>
    );
    el.classList.add("is-live");
    roots.push(root);
  });
}

if (canRun) {
  mountAll();
  // Leaving the page: free GPU memory. Coming back with the Back button (bfcache): build the scenes again.
  window.addEventListener("pagehide", () => {
    window.__itUnmounting = true;
    roots.forEach((r) => r.unmount());
    roots = [];
  });
  window.addEventListener("pageshow", (e) => {
    if (!e.persisted) return;
    window.__itUnmounting = false;
    document.documentElement.classList.add("has-3d");
    mountAll();
  });
}
