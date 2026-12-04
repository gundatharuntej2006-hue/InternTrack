// Sign-in: the InternTrack network. Students (teal), organisations (amber) and the coordinator
// (white, at the heart) sit on a slowly turning globe, linked to their neighbours. Light pulses run
// along the links like applications, decisions and check-ins moving between them.
// The cursor tilts the globe; focusing the form speeds the traffic up; submitting sends a burst.
import { useMemo, useRef, useEffect } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { EffectComposer, Bloom, Vignette } from "@react-three/postprocessing";
import * as THREE from "three";
import { Stage, isPhone } from "../lib/Stage.jsx";
import { ParticleField } from "../lib/ParticleField.jsx";

const R = 2.6;
const NODE_COUNT = isPhone ? 46 : 84;
const ROLE_COLORS = { student: "#7fe0cf", org: "#ffc98a", coordinator: "#ffffff" };

function buildNetwork() {
  // Even spread on a sphere (Fibonacci), one coordinator at the centre, about 1 in 5 nodes an organisation.
  const nodes = [{ pos: new THREE.Vector3(0, 0, 0), role: "coordinator" }];
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < NODE_COUNT; i++) {
    const y = 1 - (i / (NODE_COUNT - 1)) * 2;
    const r = Math.sqrt(1 - y * y);
    const a = golden * i;
    nodes.push({ pos: new THREE.Vector3(Math.cos(a) * r * R, y * R, Math.sin(a) * r * R), role: i % 5 === 0 ? "org" : "student" });
  }
  // Each node links to its 2 nearest neighbours; every organisation also links to the coordinator.
  const edges = [];
  const seen = new Set();
  for (let i = 1; i < nodes.length; i++) {
    const near = nodes
      .map((n, j) => ({ j, d: j === 0 || j === i ? Infinity : n.pos.distanceTo(nodes[i].pos) }))
      .sort((a, b) => a.d - b.d)
      .slice(0, 2);
    near.forEach(({ j }) => {
      const key = i < j ? `${i}-${j}` : `${j}-${i}`;
      if (!seen.has(key)) { seen.add(key); edges.push([i, j]); }
    });
    if (nodes[i].role === "org") edges.push([0, i]);
  }
  return { nodes, edges };
}

function Network() {
  const group = useRef();
  const pulses = useRef();
  const speed = useRef(1);
  const speedTarget = useRef(1);
  const { pointer } = useThree();
  const { nodes, edges } = useMemo(buildNetwork, []);

  const lineGeometry = useMemo(() => {
    const pts = [];
    edges.forEach(([a, b]) => pts.push(nodes[a].pos, nodes[b].pos));
    return new THREE.BufferGeometry().setFromPoints(pts);
  }, [nodes, edges]);

  const pulseList = useMemo(() => {
    const count = isPhone ? 40 : 90;
    return Array.from({ length: count }, () => {
      const e = edges[Math.floor(Math.random() * edges.length)];
      const fromOrg = nodes[e[0]].role !== "student" || nodes[e[1]].role !== "student";
      return { e, t: Math.random(), v: 0.18 + Math.random() * 0.25, color: new THREE.Color(fromOrg ? "#ffc98a" : "#9ff5e6") };
    });
  }, [nodes, edges]);

  const dummy = useMemo(() => new THREE.Object3D(), []);
  const tmp = useMemo(() => new THREE.Vector3(), []);

  useEffect(() => {
    pulseList.forEach((p, i) => pulses.current.setColorAt(i, p.color));
    pulses.current.instanceColor.needsUpdate = true;
    const form = document.querySelector("form.stack");
    if (!form) return;
    const busy = () => (speedTarget.current = 2.4);
    const calm = () => setTimeout(() => (speedTarget.current = form.contains(document.activeElement) ? 2.4 : 1), 0);
    const burst = () => (speedTarget.current = 6);
    form.addEventListener("focusin", busy);
    form.addEventListener("focusout", calm);
    form.addEventListener("submit", burst);
    return () => {
      form.removeEventListener("focusin", busy);
      form.removeEventListener("focusout", calm);
      form.removeEventListener("submit", burst);
    };
  }, [pulseList]);

  useEffect(() => () => lineGeometry.dispose(), [lineGeometry]);

  useFrame((_, dt) => {
    const d = Math.min(dt, 0.05);
    speed.current += (speedTarget.current - speed.current) * d * 2.5;
    const g = group.current;
    g.rotation.y += d * 0.12 * speed.current;
    g.rotation.x += (pointer.y * 0.35 - g.rotation.x) * 0.04;
    g.rotation.z += (-pointer.x * 0.2 - g.rotation.z) * 0.04;
    pulseList.forEach((p, i) => {
      p.t += d * p.v * speed.current;
      if (p.t > 1) { p.t = 0; p.e = edges[Math.floor(Math.random() * edges.length)]; }
      tmp.copy(nodes[p.e[0]].pos).lerp(nodes[p.e[1]].pos, p.t);
      dummy.position.copy(tmp);
      dummy.scale.setScalar(0.035 + Math.sin(p.t * Math.PI) * 0.03);
      dummy.updateMatrix();
      pulses.current.setMatrixAt(i, dummy.matrix);
    });
    pulses.current.instanceMatrix.needsUpdate = true;
  });

  return (
    <group ref={group}>
      <lineSegments geometry={lineGeometry}>
        <lineBasicMaterial color="#3f8c80" transparent opacity={0.35} />
      </lineSegments>
      {nodes.map((n, i) => (
        <mesh key={i} position={n.pos}>
          <sphereGeometry args={[n.role === "coordinator" ? 0.22 : n.role === "org" ? 0.085 : 0.05, 16, 16]} />
          <meshBasicMaterial color={ROLE_COLORS[n.role]} toneMapped={false} />
        </mesh>
      ))}
      <instancedMesh ref={pulses} args={[null, null, pulseList.length]}>
        <sphereGeometry args={[1, 8, 8]} />
        <meshBasicMaterial toneMapped={false} />
      </instancedMesh>
    </group>
  );
}

function Placement() {
  // Wide screens: the network sits in the right half, clear of the card. Narrow: centred and faint.
  const { viewport } = useThree();
  const wide = viewport.aspect > 1.15;
  return (
    <group position={wide ? [viewport.width * 0.2, 0, 0] : [0, -1.2, -3]} scale={wide ? 1 : 0.85}>
      <Network />
    </group>
  );
}

export default function Gate() {
  return (
    <Stage className="scene-canvas" camera={{ position: [0, 0, 8], fov: 50 }} label="A turning network of students, organisations and the coordinator, with pulses moving between them">
      <color attach="background" args={["#07110f"]} />
      <ParticleField count={isPhone ? 1200 : 3000} radius={20} depth={40} size={1.6} />
      <Placement />
      {!isPhone && (
        <EffectComposer multisampling={0}>
          <Bloom intensity={0.7} luminanceThreshold={0.3} mipmapBlur />
          <Vignette darkness={0.55} offset={0.25} />
        </EffectComposer>
      )}
    </Stage>
  );
}
