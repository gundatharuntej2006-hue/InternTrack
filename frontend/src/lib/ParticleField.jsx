// GPU particle field with a custom GLSL shader: points drift on a curl-like noise flow, twinkle,
// lean away from the cursor, and can be pulled toward "attractor" points (used to assemble shapes).
import { useMemo, useRef, useEffect } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";

const vertex = /* glsl */ `
  uniform float uTime;
  uniform float uSize;
  uniform vec2  uPointer;
  uniform float uAssemble;
  uniform vec3  uColorA;
  uniform vec3  uColorB;
  attribute vec3 aTarget;
  attribute float aSeed;
  varying vec3 vColor;
  varying float vAlpha;

  vec3 flow(vec3 p, float t) {
    return vec3(
      sin(p.y * 0.35 + t * 0.30 + aSeed * 6.28),
      cos(p.z * 0.30 + t * 0.25 + aSeed * 3.14),
      sin(p.x * 0.28 + t * 0.20)
    );
  }

  void main() {
    vec3 p = position + flow(position, uTime) * 0.9;
    p = mix(p, aTarget, smoothstep(0.0, 1.0, uAssemble) * step(0.5, fract(aSeed * 7.31)));
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    vec2 screen = mv.xy / max(0.5, -mv.z);
    vec2 away = screen - uPointer * 2.0;
    mv.xy += normalize(away + 1e-4) * 0.35 * exp(-dot(away, away) * 2.0);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = uSize * (0.6 + aSeed) * (12.0 / -mv.z);
    float tw = 0.55 + 0.45 * sin(uTime * 1.7 + aSeed * 40.0);
    vColor = mix(uColorA, uColorB, aSeed);
    vAlpha = tw * smoothstep(60.0, 8.0, -mv.z);
  }
`;

const fragment = /* glsl */ `
  varying vec3 vColor;
  varying float vAlpha;
  void main() {
    vec2 c = gl_PointCoord - 0.5;
    float d = length(c);
    float glow = smoothstep(0.5, 0.0, d);
    gl_FragColor = vec4(vColor, glow * glow * vAlpha);
  }
`;

export function ParticleField({ count = 6000, radius = 30, depth = 120, colorA = "#7fe0cf", colorB = "#ffd9a8", size = 2.4, assembleRef, targets }) {
  const ref = useRef();
  const pointer = useThree((s) => s.pointer);
  const { geometry, material } = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(count * 3);
    const tgt = new Float32Array(count * 3);
    const seed = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = radius * Math.sqrt(Math.random());
      pos[i * 3] = Math.cos(a) * r;
      pos[i * 3 + 1] = Math.sin(a) * r * 0.6;
      pos[i * 3 + 2] = -Math.random() * depth + 10;
      seed[i] = Math.random();
      const t = targets ? targets[i % targets.length] : [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]];
      tgt[i * 3] = t[0]; tgt[i * 3 + 1] = t[1]; tgt[i * 3 + 2] = t[2];
    }
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("aTarget", new THREE.BufferAttribute(tgt, 3));
    g.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
    const m = new THREE.ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: fragment,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: {
        uTime: { value: 0 },
        uSize: { value: size * Math.min(window.devicePixelRatio || 1, 2) },
        uPointer: { value: new THREE.Vector2() },
        uAssemble: { value: 0 },
        uColorA: { value: new THREE.Color(colorA) },
        uColorB: { value: new THREE.Color(colorB) },
      },
    });
    return { geometry: g, material: m };
  }, [count, radius, depth, colorA, colorB, size, targets]);

  useEffect(() => () => { geometry.dispose(); material.dispose(); }, [geometry, material]);

  useFrame((_, dt) => {
    const u = material.uniforms;
    u.uTime.value += Math.min(dt, 0.05);
    u.uPointer.value.lerp(pointer, 0.06);
    if (assembleRef) u.uAssemble.value += (assembleRef.current - u.uAssemble.value) * 0.05;
  });

  return <points ref={ref} geometry={geometry} material={material} frustumCulled={false} />;
}
