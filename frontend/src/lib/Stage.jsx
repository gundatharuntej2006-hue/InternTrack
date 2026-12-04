// Shared canvas with performance guards used by every experience:
// - device pixel ratio capped (lower on phones), and lowered further if frame rate drops;
// - "demand" frame loop when a scene is static, "always" only while something animates;
// - antialias off on phones; WebGL context-loss handled by unmounting to the HTML fallback.
import { Canvas } from "@react-three/fiber";
import { PerformanceMonitor, AdaptiveDpr } from "@react-three/drei";
import { useState } from "react";

export const isPhone = typeof window !== "undefined" && window.matchMedia("(max-width: 820px), (pointer: coarse)").matches;

export function Stage({ children, camera, frameloop = "always", className, style, label }) {
  const [dpr, setDpr] = useState(isPhone ? 1.25 : 1.75);
  return (
    <Canvas
      className={className}
      style={style}
      dpr={[1, dpr]}
      frameloop={frameloop}
      camera={camera}
      gl={{ antialias: !isPhone, powerPreference: "high-performance", alpha: true }}
      aria-label={label}
      role="img"
      onCreated={({ gl }) => {
        gl.domElement.addEventListener("webglcontextlost", (e) => {
          e.preventDefault();
          // A real GPU failure falls back to the HTML page; our own teardown on leaving the page does not.
          if (!window.__itUnmounting) document.documentElement.classList.remove("has-3d");
        });
      }}
    >
      <PerformanceMonitor onDecline={() => setDpr((d) => Math.max(1, d - 0.25))} onIncline={() => setDpr((d) => Math.min(isPhone ? 1.5 : 2, d + 0.25))} />
      <AdaptiveDpr pixelated={false} />
      {children}
    </Canvas>
  );
}

// Scroll progress (0..1) of the whole page or of one element, without re-rendering React.
export function makeScrollReader(target) {
  return () => {
    if (!target) {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      return max > 0 ? window.scrollY / max : 0;
    }
    const r = target.getBoundingClientRect();
    const total = r.height + window.innerHeight;
    return Math.min(1, Math.max(0, (window.innerHeight - r.top) / total));
  };
}
