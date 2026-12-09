// Ambient layer behind every signed-in page. Each page has its own scene, drawn from what the page is
// about, in frosted glass at the edges of the screen (behind the sidebar on the left, the margin on the
// right), never under the reading column. Purely atmospheric: aria-hidden, behind the page, not clickable.
import { useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer, RoundedBox } from "@react-three/drei";
import * as THREE from "three";
import { Stage, isPhone } from "../lib/Stage.jsx";

// Which scene and colours each page gets (data-page = "<namespace>-<url name>").
const PAGES = {
  "dashboard-queue": { scene: "conveyor", colors: ["#ffcf9e", "#ffe6c7", "#f6c3b5", "#8fd9cb"] },
  "opportunities-list": { scene: "cards", colors: ["#7fd8c8", "#b6ece2", "#c9dcff", "#ffd9a8"] },
  "opportunities-detail": { scene: "planes", colors: ["#a9cdfb", "#c9dcff", "#b6ece2"] },
  "applications-apply": { scene: "planes", colors: ["#a9cdfb", "#c9dcff", "#b6ece2"] },
  "applications-my_list": { scene: "rail", colors: ["#7fd8c8", "#9fe3b8", "#c9dcff"] },
  "placements-my_placement": { scene: "towers", colors: ["#9fe3b8", "#ffd98f", "#b6ece2"] },
  "placements-checkin": { scene: "towers", colors: ["#9fe3b8", "#ffd98f", "#b6ece2"] },
  "applications-review_list": { scene: "orbits", colors: ["#ffcf8f", "#ffe6c7", "#8fd9cb"] },
  "applications-decide": { scene: "orbits", colors: ["#ffcf8f", "#ffe6c7", "#8fd9cb"] },
  "opportunities-review_list": { scene: "cards", colors: ["#ffcf9e", "#ffe6c7", "#8fd9cb"] },
  "placements-list": { scene: "tiles", colors: ["#8fd9cb", "#f6b3a8", "#ffe6c7"] },
  "placements-detail": { scene: "towers", colors: ["#8fd9cb", "#f6b3a8", "#ffe6c7"] },
  "opportunities-org_list": { scene: "discs", colors: ["#cdbdfd", "#e3dafe", "#8fd9cb"] },
  "opportunities-create": { scene: "cards", colors: ["#cdbdfd", "#e3dafe", "#ffd9a8"] },
  "opportunities-edit": { scene: "cards", colors: ["#cdbdfd", "#e3dafe", "#ffd9a8"] },
  "applications-applicants": { scene: "discs", colors: ["#cdbdfd", "#e3dafe", "#8fd9cb"] },
  "placements-mentor_checkins": { scene: "bubbles", colors: ["#cdbdfd", "#b6ece2", "#e3dafe"] },
  "dashboard-notices": { scene: "rising", colors: ["#c9dcff", "#b6ece2", "#e3dafe"] },
};
const DEFAULT = { scene: "cards", colors: ["#7fd8c8", "#b6ece2", "#ffd9a8", "#c9dcff"] };

function Glass({ color, opacity = 0.75 }) {
  return <meshPhysicalMaterial color={color} roughness={0.16} transmission={isPhone ? 0 : 0.55} thickness={1.1} clearcoat={1} clearcoatRoughness={0.15} transparent opacity={opacity} />;
}

// Edge slots: left column (behind the sidebar) and right column. Returns [x, y] for item i of n.
function edge(i, n, spread = 8) {
  const side = i % 2 ? 1 : -1;
  const row = Math.floor(i / 2) / Math.max(1, Math.ceil(n / 2) - 1);
  return [side * (7.6 + ((i * 0.37) % 1) * 1.8), (0.5 - row) * spread];
}

/* ---------- One component per scene ---------- */

// Work flowing through a queue: pebbles stream upward on both edges, looping.
function Conveyor({ colors }) {
  const n = isPhone ? 10 : 22;
  const refs = useRef([]);
  const items = useMemo(() => Array.from({ length: n }, (_, i) => ({ side: i % 2 ? 1 : -1, off: i / n, c: colors[i % colors.length], s: 0.35 + ((i * 0.53) % 1) * 0.35 })), [n, colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    items.forEach((it, i) => {
      const m = refs.current[i]; if (!m) return;
      const p = (it.off + t * 0.03) % 1;
      m.position.set(it.side * (7.8 + Math.sin(p * 6 + i) * 0.5), -6 + p * 12, -5);
      m.rotation.set(t * 0.3 + i, t * 0.2, 0);
    });
  });
  return items.map((it, i) => (
    <RoundedBox key={i} ref={(el) => (refs.current[i] = el)} args={[1, 0.7, 0.7]} radius={0.3} smoothness={5} scale={it.s * 1.4}><Glass color={it.c} /></RoundedBox>
  ));
}

// Openings as floating job cards: thin glass panels drifting and turning.
function Cards({ colors }) {
  const n = isPhone ? 6 : 10;
  const refs = useRef([]);
  const items = useMemo(() => Array.from({ length: n }, (_, i) => ({ pos: edge(i, n), c: colors[i % colors.length], ph: i * 1.7 })), [n, colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    items.forEach((it, i) => {
      const m = refs.current[i]; if (!m) return;
      m.position.set(it.pos[0], it.pos[1] + Math.sin(t * 0.4 + it.ph) * 0.4, -5);
      m.rotation.set(Math.sin(t * 0.3 + it.ph) * 0.4, t * 0.25 + it.ph, Math.sin(t * 0.2 + it.ph) * 0.2);
    });
  });
  return items.map((it, i) => (
    <RoundedBox key={i} ref={(el) => (refs.current[i] = el)} args={[1.6, 1.05, 0.08]} radius={0.06} smoothness={4}><Glass color={it.c} opacity={0.7} /></RoundedBox>
  ));
}

// Applying: glass paper planes gliding diagonally up the edges.
function Planes({ colors }) {
  const n = isPhone ? 4 : 7;
  const refs = useRef([]);
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const v = new Float32Array([0, 0, 1.2, -0.8, 0, -0.6, 0, 0.18, -0.4, 0, 0, 1.2, 0, 0.18, -0.4, 0.8, 0, -0.6, 0, 0, 1.2, 0, -0.25, -0.5, 0, 0.18, -0.4]);
    g.setAttribute("position", new THREE.BufferAttribute(v, 3)); g.computeVertexNormals(); return g;
  }, []);
  const items = useMemo(() => Array.from({ length: n }, (_, i) => ({ side: i % 2 ? 1 : -1, off: i / n, c: colors[i % colors.length] })), [n, colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    items.forEach((it, i) => {
      const m = refs.current[i]; if (!m) return;
      const p = (it.off + t * 0.035) % 1;
      m.position.set(it.side * (6.8 + p * 2.4), -5.5 + p * 11, -4.5);
      m.rotation.set(-0.9, it.side * 0.5, Math.sin(t + i) * 0.15);
    });
  });
  return items.map((it, i) => <mesh key={i} ref={(el) => (refs.current[i] = el)} geometry={geo} scale={1.3}><meshPhysicalMaterial color={it.c} roughness={0.2} clearcoat={1} side={THREE.DoubleSide} transparent opacity={0.8} /></mesh>);
}

// Applications: beads stepping along curved glass rails on each edge.
function Rail({ colors }) {
  const curves = useMemo(() => [-1, 1].map((side) => new THREE.CatmullRomCurve3([
    new THREE.Vector3(side * 8.6, -5, -5), new THREE.Vector3(side * 7.2, -1.5, -5), new THREE.Vector3(side * 8.4, 2, -5), new THREE.Vector3(side * 7.4, 5.5, -5)])), []);
  const tubes = useMemo(() => curves.map((c) => new THREE.TubeGeometry(c, 80, 0.06, 8, false)), [curves]);
  const beads = useRef([]);
  const n = 8;
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    for (let i = 0; i < n; i++) {
      const m = beads.current[i]; if (!m) continue;
      // Step, pause, step: like a status moving from one stage to the next.
      const raw = t * 0.12 + i / n;
      const stepped = Math.floor(raw * 4) / 4 + Math.min(1, (raw * 4) % 1 * 3) / 4;
      m.position.copy(curves[i % 2].getPointAt(stepped % 1));
    }
  });
  return (
    <>
      {tubes.map((g, i) => <mesh key={`t${i}`} geometry={g}><Glass color={colors[2] || colors[0]} opacity={0.5} /></mesh>)}
      {Array.from({ length: n }, (_, i) => <mesh key={i} ref={(el) => (beads.current[i] = el)}><sphereGeometry args={[0.32, 32, 32]} /><Glass color={colors[i % 2]} opacity={0.85} /></mesh>)}
    </>
  );
}

// Placement weeks: towers at the edges slowly growing, then resetting.
function Towers({ colors }) {
  const n = isPhone ? 6 : 10;
  const refs = useRef([]);
  const items = useMemo(() => Array.from({ length: n }, (_, i) => ({ x: (i % 2 ? 1 : -1) * (7 + Math.floor(i / 2) * 0.9), h: 1 + (i % 5) * 0.8, c: colors[i % colors.length], d: i * 0.4 })), [n, colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    items.forEach((it, i) => {
      const m = refs.current[i]; if (!m) return;
      const g = 0.25 + ((t * 0.08 + it.d * 0.1) % 1) * 0.75;
      m.scale.set(1, g, 1);
      m.position.set(it.x, -4.6 + (it.h * g) / 2, -5 - (i % 3));
    });
  });
  return items.map((it, i) => (
    <RoundedBox key={i} ref={(el) => (refs.current[i] = el)} args={[0.75, it.h, 0.75]} radius={0.12} smoothness={4}><Glass color={it.c} opacity={0.7} /></RoundedBox>
  ));
}

// Decisions in progress: tilted rings orbiting a core on each edge.
function Orbits({ colors }) {
  const groups = useRef([]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    groups.current.forEach((g, i) => { if (g) { g.rotation.y = t * (0.2 + i * 0.05); g.rotation.x = 0.6 + Math.sin(t * 0.2 + i) * 0.2; } });
  });
  return [[-8, 2.5], [8.2, -1.5], [-7.6, -3.5]].map(([x, y], k) => (
    <group key={k} position={[x, y, -5]} ref={(el) => (groups.current[k] = el)}>
      <mesh><sphereGeometry args={[0.45, 32, 32]} /><Glass color={colors[k % colors.length]} opacity={0.85} /></mesh>
      {[1.1, 1.6].map((r, j) => <mesh key={j} rotation={[j * 0.9, 0, j * 0.6]}><torusGeometry args={[r, 0.05, 16, 96]} /><Glass color={colors[(k + j + 1) % colors.length]} opacity={0.7} /></mesh>)}
    </group>
  ));
}

// Placements: a tilted calendar floor of tiles bobbing like days.
function Tiles({ colors }) {
  const refs = useRef([]);
  const cells = useMemo(() => { const out = []; [-1, 1].forEach((side) => { for (let r = 0; r < 6; r++) for (let c = 0; c < 2; c++) out.push({ x: side * (7.4 + c * 1.15), y: -4 + r * 1.5, c: colors[(r + c) % colors.length], ph: r * 0.7 + c }); }); return out; }, [colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    cells.forEach((it, i) => { const m = refs.current[i]; if (m) m.position.z = -5 + Math.max(0, Math.sin(t * 0.8 + it.ph)) * 0.6; });
  });
  return cells.map((it, i) => (
    <RoundedBox key={i} ref={(el) => (refs.current[i] = el)} args={[1, 1.2, 0.18]} radius={0.08} smoothness={3} position={[it.x, it.y, -5]} rotation={[0, (it.x > 0 ? -1 : 1) * 0.5, 0]}><Glass color={it.c} opacity={0.65} /></RoundedBox>
  ));
}

// Applicants: stacks of discs settling one by one, looping.
function Discs({ colors }) {
  const stacks = [[-8, -2], [8, -3], [-7.4, 3.2]];
  const refs = useRef([]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    refs.current.forEach((m, i) => {
      if (!m) return;
      const s = Math.floor(i / 6), k = i % 6;
      const cycle = (t * 0.25 + s * 0.3) % 2.2;
      const landed = Math.min(1, Math.max(0, (cycle - k * 0.3) * 2));
      m.position.y = stacks[s][1] + k * 0.32 + (1 - landed) * 4;
      m.rotation.y = t * 0.3 + k;
    });
  });
  return stacks.flatMap(([x], s) => Array.from({ length: 6 }, (_, k) => (
    <mesh key={`${s}-${k}`} ref={(el) => (refs.current[s * 6 + k] = el)} position={[x, 0, -5]}><cylinderGeometry args={[0.8, 0.8, 0.22, 40]} /><Glass color={colors[(s + k) % colors.length]} opacity={0.75} /></mesh>
  )));
}

// Mentor check-ins: glass speech bubbles rising at the edges.
function Bubbles({ colors }) {
  const n = isPhone ? 5 : 9;
  const refs = useRef([]);
  const items = useMemo(() => Array.from({ length: n }, (_, i) => ({ side: i % 2 ? 1 : -1, off: i / n, c: colors[i % colors.length] })), [n, colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    items.forEach((it, i) => {
      const m = refs.current[i]; if (!m) return;
      const p = (it.off + t * 0.03) % 1;
      m.position.set(it.side * (7.6 + Math.sin(p * 8 + i) * 0.6), -6 + p * 12, -5);
      m.rotation.set(0, Math.sin(t * 0.5 + i) * 0.5, 0);
    });
  });
  return items.map((it, i) => (
    <group key={i} ref={(el) => (refs.current[i] = el)} scale={0.8}>
      <RoundedBox args={[1.7, 1.05, 0.35]} radius={0.3} smoothness={5}><Glass color={it.c} opacity={0.7} /></RoundedBox>
      <mesh position={[it.side * -0.45, -0.62, 0]} rotation={[0, 0, it.side * 0.6]}><coneGeometry args={[0.22, 0.45, 3]} /><Glass color={it.c} opacity={0.7} /></mesh>
    </group>
  ));
}

// Notices: soft spheres rising like bubbles, popping back to the bottom.
function Rising({ colors }) {
  const n = isPhone ? 8 : 16;
  const refs = useRef([]);
  const items = useMemo(() => Array.from({ length: n }, (_, i) => ({ side: i % 2 ? 1 : -1, off: i / n, c: colors[i % colors.length], s: 0.25 + ((i * 0.61) % 1) * 0.45 })), [n, colors]);
  useFrame((st) => {
    const t = st.clock.elapsedTime;
    items.forEach((it, i) => {
      const m = refs.current[i]; if (!m) return;
      const p = (it.off + t * 0.045 * (1 + it.s)) % 1;
      m.position.set(it.side * (7.3 + Math.sin(p * 10 + i) * 0.9), -6 + p * 12, -5);
    });
  });
  return items.map((it, i) => <mesh key={i} ref={(el) => (refs.current[i] = el)} scale={it.s * 1.6}><sphereGeometry args={[0.6, 32, 32]} /><Glass color={it.c} opacity={0.6} /></mesh>);
}

const SCENES = { conveyor: Conveyor, cards: Cards, planes: Planes, rail: Rail, towers: Towers, orbits: Orbits, tiles: Tiles, discs: Discs, bubbles: Bubbles, rising: Rising };

function Rig() {
  const { camera, pointer } = useThree();
  useFrame(() => {
    camera.position.x += (pointer.x * 0.4 - camera.position.x) * 0.03;
    camera.position.y += (pointer.y * 0.4 - camera.position.y + -window.scrollY * 0.001) * 0.03;
    camera.lookAt(0, camera.position.y * 0.5, -5);
  });
  return null;
}

export default function Ambient() {
  const page = PAGES[document.body.dataset.page] || DEFAULT;
  const Scene = SCENES[page.scene] || Cards;
  return (
    <Stage className="scene-canvas" camera={{ position: [0, 0, 8], fov: 45 }} label="Decorative background">
      <ambientLight intensity={0.9} />
      <directionalLight position={[5, 6, 6]} intensity={1.6} />
      <Environment resolution={64}>
        <Lightformer form="rect" intensity={3} position={[0, 5, 6]} scale={[14, 4, 1]} color="#ffffff" />
        <Lightformer form="circle" intensity={1.5} position={[-6, -2, 3]} scale={5} color={page.colors[0]} />
        <Lightformer form="circle" intensity={1.5} position={[6, 2, 3]} scale={5} color={page.colors[1]} />
      </Environment>
      <Scene colors={page.colors} />
      <Rig />
    </Stage>
  );
}
