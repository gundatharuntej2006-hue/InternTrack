// Landing: a scroll-driven flight through the five stages of an internship.
// The camera travels a curve; each stage is a glass crystal with a lit core; the path behind the
// camera lights up as you pass; at "Place" the particle field assembles into a ring around the node;
// the cursor tilts the camera and pushes particles aside. The page's real sections scroll over it.
import { useMemo, useRef, useEffect } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer, Float, MeshTransmissionMaterial } from "@react-three/drei";
import { EffectComposer, Bloom, Vignette } from "@react-three/postprocessing";
import * as THREE from "three";
import { Stage, isPhone, makeScrollReader } from "../lib/Stage.jsx";
import { ParticleField } from "../lib/ParticleField.jsx";

const STAGES = [
  { name: "Post", color: "#7fe0cf", pos: [0, 0, -6] },
  { name: "Review", color: "#9ec5ff", pos: [7, 2, -24] },
  { name: "Apply", color: "#ffd9a8", pos: [-6, -1, -42] },
  { name: "Place", color: "#8ff0b4", pos: [5, 1.5, -60] },
  { name: "Check in", color: "#f6b8ff", pos: [0, 0, -78] },
];

function useCurve() {
  return useMemo(() => {
    const pts = [new THREE.Vector3(0, 0, 8), ...STAGES.map((s) => new THREE.Vector3(s.pos[0], s.pos[1], s.pos[2] + 7)), new THREE.Vector3(0, 0, -90)];
    return new THREE.CatmullRomCurve3(pts, false, "centripetal");
  }, []);
}

function Crystal({ stage, index, progressRef }) {
  const core = useRef();
  const group = useRef();
  useFrame((state) => {
    const t = state.clock.elapsedTime;
    // A stage "switches on" as the camera approaches it.
    const reach = THREE.MathUtils.clamp(progressRef.current * (STAGES.length + 0.5) - index + 0.6, 0, 1);
    core.current.material.emissiveIntensity = 0.4 + reach * 3.2 + Math.sin(t * 2 + index) * 0.25;
    group.current.rotation.y = t * 0.25 + index;
    group.current.scale.setScalar(0.85 + reach * 0.35);
  });
  return (
    <group position={stage.pos} ref={group}>
      <Float speed={1.4} rotationIntensity={0.6} floatIntensity={0.8}>
        <mesh>
          <icosahedronGeometry args={[1.6, isPhone ? 0 : 1]} />
          {isPhone ? (
            <meshPhysicalMaterial color={stage.color} roughness={0.15} metalness={0.1} transmission={0.6} thickness={1.2} clearcoat={1} />
          ) : (
            <MeshTransmissionMaterial samples={6} resolution={256} thickness={1.4} roughness={0.08} chromaticAberration={0.06} anisotropy={0.2} distortion={0.25} distortionScale={0.4} temporalDistortion={0.1} color={stage.color} backside={false} />
          )}
        </mesh>
        <mesh ref={core}>
          <sphereGeometry args={[0.45, 32, 32]} />
          <meshStandardMaterial color={stage.color} emissive={stage.color} emissiveIntensity={1} toneMapped={false} />
        </mesh>
      </Float>
      <pointLight color={stage.color} intensity={6} distance={14} />
    </group>
  );
}

function Path({ curve, progressRef }) {
  const geometry = useMemo(() => new THREE.TubeGeometry(curve, 400, 0.045, 6, false), [curve]);
  const lit = useRef();
  useEffect(() => () => geometry.dispose(), [geometry]);
  useFrame(() => {
    const total = geometry.index.count;
    lit.current.geometry.setDrawRange(0, Math.floor(total * THREE.MathUtils.clamp(progressRef.current * 1.08, 0, 1)));
  });
  return (
    <>
      <mesh geometry={geometry}><meshBasicMaterial color="#2a3f3b" transparent opacity={0.6} /></mesh>
      <mesh geometry={geometry.clone()} ref={lit}><meshBasicMaterial color="#7fe0cf" toneMapped={false} /></mesh>
    </>
  );
}

function Rig({ curve, progressRef, read, assembleRef }) {
  const { camera, pointer } = useThree();
  const look = useMemo(() => new THREE.Vector3(), []);
  useFrame(() => {
    const target = read();
    progressRef.current += (target - progressRef.current) * 0.08; // smooth, velocity-aware follow
    const p = THREE.MathUtils.clamp(progressRef.current, 0, 0.999);
    const pos = curve.getPointAt(p);
    camera.position.set(pos.x + pointer.x * 1.2, pos.y + 1.2 + pointer.y * 0.8, pos.z);
    look.copy(curve.getPointAt(Math.min(0.999, p + 0.04)));
    camera.lookAt(look);
    // "Place" stage: particles assemble into a ring around the fourth crystal.
    assembleRef.current = p > 0.56 && p < 0.78 ? 1 : 0;
  });
  return null;
}

export default function Landing() {
  const curve = useCurve();
  const progressRef = useRef(0);
  const assembleRef = useRef(0);
  const read = useMemo(() => makeScrollReader(null), []);
  const ring = useMemo(() => {
    const [x, y, z] = STAGES[3].pos;
    return Array.from({ length: 900 }, (_, i) => {
      const a = (i / 900) * Math.PI * 2;
      const r = 4 + Math.sin(i * 12.9) * 0.4;
      return [x + Math.cos(a) * r, y + Math.sin(a) * r * 0.35, z + Math.sin(a) * r];
    });
  }, []);

  return (
    <Stage className="scene-canvas" camera={{ position: [0, 1, 8], fov: 55, near: 0.1, far: 200 }} label="Animated journey through the five stages: post, review, apply, place, check in">
      <color attach="background" args={["#07110f"]} />
      <fog attach="fog" args={["#07110f", 18, 70]} />
      <ambientLight intensity={0.25} />
      <Environment resolution={128}>
        <Lightformer form="rect" intensity={3} position={[0, 6, -10]} scale={[12, 2, 1]} color="#bff3ea" />
        <Lightformer form="circle" intensity={2} position={[-8, 0, -30]} scale={6} color="#ffd9a8" />
        <Lightformer form="ring" intensity={2} position={[8, 2, -50]} scale={5} color="#9ec5ff" />
      </Environment>
      <ParticleField count={isPhone ? 2200 : 7000} radius={26} depth={110} assembleRef={assembleRef} targets={ring} />
      <Path curve={curve} progressRef={progressRef} />
      {STAGES.map((s, i) => <Crystal key={s.name} stage={s} index={i} progressRef={progressRef} />)}
      <Rig curve={curve} progressRef={progressRef} read={read} assembleRef={assembleRef} />
      {!isPhone && (
        <EffectComposer multisampling={0}>
          <Bloom intensity={0.9} luminanceThreshold={0.25} mipmapBlur />
          <Vignette darkness={0.55} offset={0.25} />
        </EffectComposer>
      )}
    </Stage>
  );
}
