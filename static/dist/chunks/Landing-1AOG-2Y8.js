import{a as e,n as t,t as n}from"../islands.js";import{D as r,L as i,O as a,V as o,Z as s,ct as c,g as l,j as u,l as d,n as f,nt as p,o as m,r as h,rt as g,s as _,t as v,tt as y,ut as b,v as x,w as S}from"./Stage-BayBB4ry.js";import{n as C,r as w,t as T}from"./Lightformer-BXi5XPx0.js";import{i as E,n as D,r as O,t as k}from"./ParticleField-DXSLDnLA.js";function A(e,t,n,r){var a=class extends s{constructor(i){super({vertexShader:t,fragmentShader:n,...i});for(let t in e)this.uniforms[t]=new p(e[t]),Object.defineProperty(this,t,{get(){return this.uniforms[t].value},set(e){this.uniforms[t].value=e}});this.uniforms=g.clone(this.uniforms),r?.(this)}};return a.key=i.generateUUID(),a}var j=e(t());function M(e,t,n){let i=d(e=>e.size),o=d(e=>e.viewport),s=typeof e==`number`?e:i.width*o.dpr,c=typeof t==`number`?t:i.height*o.dpr,l=(typeof e==`number`?n:e)||{},{samples:f=0,depth:p,...m}=l,h=p??l.depthBuffer,g=j.useMemo(()=>{let e=new b(s,c,{minFilter:u,magFilter:u,type:a,...m});return h&&(e.depthTexture=new S(s,c,r)),e.samples=f,e},[]);return j.useLayoutEffect(()=>{g.setSize(s,c),f&&(g.samples=f)},[f,g,s,c]),j.useEffect(()=>()=>g.dispose(),[]),g}var N=A({},`void main() { }`,`void main() { gl_FragColor = vec4(0.0, 0.0, 0.0, 0.0); discard;  }`),P=class extends o{constructor(e=6,t=!1){super(),this.uniforms={chromaticAberration:{value:.05},transmission:{value:0},_transmission:{value:1},transmissionMap:{value:null},roughness:{value:0},thickness:{value:0},thicknessMap:{value:null},attenuationDistance:{value:1/0},attenuationColor:{value:new x(`white`)},anisotropicBlur:{value:.1},time:{value:0},distortion:{value:0},distortionScale:{value:.5},temporalDistortion:{value:0},buffer:{value:null}},this.onBeforeCompile=n=>{n.uniforms={...n.uniforms,...this.uniforms},(this.anisotropy??0)>0&&(n.defines.USE_ANISOTROPY=``),t?n.defines.USE_SAMPLER=``:n.defines.USE_TRANSMISSION=``,n.fragmentShader=`
      uniform float chromaticAberration;         
      uniform float anisotropicBlur;      
      uniform float time;
      uniform float distortion;
      uniform float distortionScale;
      uniform float temporalDistortion;
      uniform sampler2D buffer;

      vec3 random3(vec3 c) {
        float j = 4096.0*sin(dot(c,vec3(17.0, 59.4, 15.0)));
        vec3 r;
        r.z = fract(512.0*j);
        j *= .125;
        r.x = fract(512.0*j);
        j *= .125;
        r.y = fract(512.0*j);
        return r-0.5;
      }

      uint hash( uint x ) {
        x += ( x << 10u );
        x ^= ( x >>  6u );
        x += ( x <<  3u );
        x ^= ( x >> 11u );
        x += ( x << 15u );
        return x;
      }

      // Compound versions of the hashing algorithm I whipped together.
      uint hash( uvec2 v ) { return hash( v.x ^ hash(v.y)                         ); }
      uint hash( uvec3 v ) { return hash( v.x ^ hash(v.y) ^ hash(v.z)             ); }
      uint hash( uvec4 v ) { return hash( v.x ^ hash(v.y) ^ hash(v.z) ^ hash(v.w) ); }

      // Construct a float with half-open range [0:1] using low 23 bits.
      // All zeroes yields 0.0, all ones yields the next smallest representable value below 1.0.
      float floatConstruct( uint m ) {
        const uint ieeeMantissa = 0x007FFFFFu; // binary32 mantissa bitmask
        const uint ieeeOne      = 0x3F800000u; // 1.0 in IEEE binary32
        m &= ieeeMantissa;                     // Keep only mantissa bits (fractional part)
        m |= ieeeOne;                          // Add fractional part to 1.0
        float  f = uintBitsToFloat( m );       // Range [1:2]
        return f - 1.0;                        // Range [0:1]
      }

      // Pseudo-random value in half-open range [0:1].
      float randomBase( float x ) { return floatConstruct(hash(floatBitsToUint(x))); }
      float randomBase( vec2  v ) { return floatConstruct(hash(floatBitsToUint(v))); }
      float randomBase( vec3  v ) { return floatConstruct(hash(floatBitsToUint(v))); }
      float randomBase( vec4  v ) { return floatConstruct(hash(floatBitsToUint(v))); }
      float rand(float seed) {
        float result = randomBase(vec3(gl_FragCoord.xy, seed));
        return result;
      }

      const float F3 =  0.3333333;
      const float G3 =  0.1666667;

      float snoise(vec3 p) {
        vec3 s = floor(p + dot(p, vec3(F3)));
        vec3 x = p - s + dot(s, vec3(G3));
        vec3 e = step(vec3(0.0), x - x.yzx);
        vec3 i1 = e*(1.0 - e.zxy);
        vec3 i2 = 1.0 - e.zxy*(1.0 - e);
        vec3 x1 = x - i1 + G3;
        vec3 x2 = x - i2 + 2.0*G3;
        vec3 x3 = x - 1.0 + 3.0*G3;
        vec4 w, d;
        w.x = dot(x, x);
        w.y = dot(x1, x1);
        w.z = dot(x2, x2);
        w.w = dot(x3, x3);
        w = max(0.6 - w, 0.0);
        d.x = dot(random3(s), x);
        d.y = dot(random3(s + i1), x1);
        d.z = dot(random3(s + i2), x2);
        d.w = dot(random3(s + 1.0), x3);
        w *= w;
        w *= w;
        d *= w;
        return dot(d, vec4(52.0));
      }

      float snoiseFractal(vec3 m) {
        return 0.5333333* snoise(m)
              +0.2666667* snoise(2.0*m)
              +0.1333333* snoise(4.0*m)
              +0.0666667* snoise(8.0*m);
      }
`+n.fragmentShader,n.fragmentShader=n.fragmentShader.replace(`#include <transmission_pars_fragment>`,`
        #ifdef USE_TRANSMISSION
          // Transmission code is based on glTF-Sampler-Viewer
          // https://github.com/KhronosGroup/glTF-Sample-Viewer
          uniform float _transmission;
          uniform float thickness;
          uniform float attenuationDistance;
          uniform vec3 attenuationColor;
          #ifdef USE_TRANSMISSIONMAP
            uniform sampler2D transmissionMap;
          #endif
          #ifdef USE_THICKNESSMAP
            uniform sampler2D thicknessMap;
          #endif
          uniform vec2 transmissionSamplerSize;
          uniform sampler2D transmissionSamplerMap;
          uniform mat4 modelMatrix;
          uniform mat4 projectionMatrix;
          varying vec3 vWorldPosition;
          vec3 getVolumeTransmissionRay( const in vec3 n, const in vec3 v, const in float thickness, const in float ior, const in vec3 modelScale ) {
            // Direction of refracted light.
            // n is normalized once when the sample normal is built.
            vec3 refractionVector = refract( - v, n, 1.0 / ior );
            // The thickness is specified in local space.
            return normalize( refractionVector ) * thickness * modelScale;
          }
          float applyIorToRoughness( const in float roughness, const in float ior ) {
            // Scale roughness with IOR so that an IOR of 1.0 results in no microfacet refraction and
            // an IOR of 1.5 results in the default amount of microfacet refraction.
            return roughness * clamp( ior * 2.0 - 2.0, 0.0, 1.0 );
          }
          vec4 getTransmissionSample( const in vec2 fragCoord, const in float roughness, const in float ior ) {
            float framebufferLod = log2( transmissionSamplerSize.x ) * applyIorToRoughness( roughness, ior );            
            #ifdef USE_SAMPLER
              #ifdef texture2DLodEXT
                return texture2DLodEXT(transmissionSamplerMap, fragCoord.xy, framebufferLod);
              #else
                return texture2D(transmissionSamplerMap, fragCoord.xy, framebufferLod);
              #endif
            #else
              return texture2D(buffer, fragCoord.xy);
            #endif
          }
          vec4 getIBLVolumeRefraction( const in vec3 n, const in vec3 v, const in float roughness, const in vec3 diffuseColor,
            const in vec3 position, const in vec3 modelScale, const in vec3 attenuationCoefficient, const in vec3 F,
            const in mat4 viewMatrix, const in mat4 projMatrix, const in float ior, const in float thickness,
            const in float attenuationDistance ) {
            vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, ior, modelScale );
            vec3 refractedRayExit = position + transmissionRay;
            // Project refracted vector on the framebuffer, while mapping to normalized device coordinates.
            vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
            vec2 refractionCoords = ndcPos.xy / ndcPos.w;
            refractionCoords += 1.0;
            refractionCoords /= 2.0;
            // Sample framebuffer to get pixel the refracted ray hits.
            vec4 transmittedLight = getTransmissionSample( refractionCoords, roughness, ior );
            vec3 attenuatedColor = transmittedLight.rgb;
            if ( !isinf( attenuationDistance ) ) {
              // Apply Beer's law.
              attenuatedColor *= exp( - attenuationCoefficient * length( transmissionRay ) );
            }
            return vec4( ( 1.0 - F ) * attenuatedColor * diffuseColor, transmittedLight.a );
          }
        #endif
`),n.fragmentShader=n.fragmentShader.replace(`#include <transmission_fragment>`,`  
        // Improve the refraction to use the world pos
        material.transmission = _transmission;
        material.transmissionAlpha = 1.0;
        material.thickness = thickness;
        material.attenuationDistance = attenuationDistance;
        material.attenuationColor = attenuationColor;
        #ifdef USE_TRANSMISSIONMAP
          material.transmission *= texture2D( transmissionMap, vUv ).r;
        #endif
        #ifdef USE_THICKNESSMAP
          material.thickness *= texture2D( thicknessMap, vUv ).g;
        #endif
        
        if (material.transmission != 0.0) {
          vec3 pos = vWorldPosition;
          float runningSeed = 0.0;
          vec3 v = normalize( cameraPosition - pos );
          vec3 n = inverseTransformDirection( normal, viewMatrix );
          vec3 transmission = vec3(0.0);
          float randomCoords = rand(runningSeed++);
          float thickness_smear = thickness * max(pow(roughnessFactor, 0.33), anisotropicBlur);
          vec3 distortionNormal = vec3(0.0);
          vec3 temporalOffset = vec3(time, -time, -time) * temporalDistortion;

          vec3 modelScale = vec3(
            length( vec3( modelMatrix[ 0 ].xyz ) ),
            length( vec3( modelMatrix[ 1 ].xyz ) ),
            length( vec3( modelMatrix[ 2 ].xyz ) )
          );

          // Beer's-law coefficient
          vec3 attenuationCoefficient = vec3(0.0);
          if ( !isinf( material.attenuationDistance ) ) {
            attenuationCoefficient = -log( material.attenuationColor ) / material.attenuationDistance;
          }

          if (distortion > 0.0) {
            distortionNormal = distortion * vec3(snoiseFractal(vec3((pos * distortionScale + temporalOffset))), snoiseFractal(vec3(pos.zxy * distortionScale - temporalOffset)), snoiseFractal(vec3(pos.yxz * distortionScale + temporalOffset)));
          }
          for (float i = 0.0; i < ${e}.0; i ++) {
            vec3 sampleNorm;
            if (roughnessFactor > 0.0) {
              sampleNorm = normalize(n + roughnessFactor * roughnessFactor * 2.0 * normalize(vec3(rand(runningSeed++) - 0.5, rand(runningSeed++) - 0.5, rand(runningSeed++) - 0.5)) * pow(rand(runningSeed++), 0.33) + distortionNormal);
            } else {
              // Smooth surfaces skip four hashes, a pow, and a normalization per sample
              sampleNorm = normalize(n + distortionNormal);
            }
            float sampleProgress = (i + randomCoords) / float(${e});
            float sampleThickness = material.thickness + thickness_smear * sampleProgress;
            // Fresnel is identical for RGB; only the refracted IOR changes.
            vec3 F = EnvironmentBRDF( sampleNorm, v, material.specularColor, material.specularF90, material.roughness );
            if (chromaticAberration == 0.0) {
              // With one IOR, a single framebuffer sample supplies all RGB channels
              transmission += getIBLVolumeRefraction(
                sampleNorm, v, material.roughness, material.diffuseColor, pos, modelScale, attenuationCoefficient, F,
                viewMatrix, projectionMatrix, material.ior, sampleThickness, material.attenuationDistance
              ).rgb;
            } else {
              float aberration = chromaticAberration * sampleProgress;
              transmission.r += getIBLVolumeRefraction(
                sampleNorm, v, material.roughness, material.diffuseColor, pos, modelScale, attenuationCoefficient, F,
                viewMatrix, projectionMatrix, material.ior, sampleThickness, material.attenuationDistance
              ).r;
              transmission.g += getIBLVolumeRefraction(
                sampleNorm, v, material.roughness, material.diffuseColor, pos, modelScale, attenuationCoefficient, F,
                viewMatrix, projectionMatrix, material.ior * (1.0 + aberration), sampleThickness, material.attenuationDistance
              ).g;
              transmission.b += getIBLVolumeRefraction(
                sampleNorm, v, material.roughness, material.diffuseColor, pos, modelScale, attenuationCoefficient, F,
                viewMatrix, projectionMatrix, material.ior * (1.0 + 2.0 * aberration), sampleThickness, material.attenuationDistance
              ).b;
            }
          }
          transmission /= ${e}.0;
          totalDiffuse = mix( totalDiffuse, transmission, material.transmission );
        }\n`)},Object.keys(this.uniforms).forEach(e=>Object.defineProperty(this,e,{get:()=>this.uniforms[e].value,set:t=>this.uniforms[e].value=t}))}},F=j.forwardRef(({buffer:e,transmissionSampler:t=!1,backside:n=!1,side:r=0,transmission:i=1,thickness:a=0,backsideThickness:o=0,backsideEnvMapIntensity:s=1,samples:c=10,resolution:l,backsideResolution:u,background:d,anisotropy:f,anisotropicBlur:p,...h},g)=>{m({MeshTransmissionMaterial:P});let v=j.useRef(null),[y]=j.useState(()=>new N),b=u??l,x=M(b,b),S=M(l,l),C,T,E,D;return _(e=>{let i=v.current;if(i.uniforms.time.value=e.clock.elapsedTime,i.uniforms.buffer.value===S.texture&&!t){var c;D=(c=i.__r3f)==null||(c=c.parent)==null?void 0:c.object,D&&i.visible&&i.uniforms._transmission.value!==0&&(E=e.gl.toneMapping,C=e.scene.background,T=i.envMapIntensity,e.gl.toneMapping=0,d&&(e.scene.background=d),D.material=y,n&&(e.gl.setRenderTarget(x),e.gl.render(e.scene,e.camera),D.material=i,i.uniforms.buffer.value=x.texture,i.uniforms.thickness.value=o,i.side=1,r!==1&&(i.needsUpdate=!0),i.envMapIntensity=s),e.gl.setRenderTarget(S),e.gl.render(e.scene,e.camera),D.material=i,i.uniforms.thickness.value=a,i.side=r,n&&r!==1&&(i.needsUpdate=!0),i.uniforms.buffer.value=S.texture,i.envMapIntensity=T,e.scene.background=C,e.gl.setRenderTarget(null),e.gl.toneMapping=E)}}),j.useImperativeHandle(g,()=>v.current,[]),j.createElement(`meshTransmissionMaterial`,w({args:[c,t],ref:v},h,{buffer:e||S.texture,_transmission:i,anisotropicBlur:p??f,transmission:t?i:0,thickness:a,side:r}))}),I=j.forwardRef(({children:e,enabled:t=!0,speed:n=1,rotationIntensity:r=1,floatIntensity:a=1,floatingRange:o=[-.1,.1],autoInvalidate:s=!1,...c},l)=>{let u=j.useRef(null);j.useImperativeHandle(l,()=>u.current,[]);let d=j.useRef(Math.random()*1e4);return _(e=>{if(!t||n===0)return;s&&e.invalidate();let c=d.current+e.clock.elapsedTime;u.current.rotation.x=Math.cos(c/4*n)/8*r,u.current.rotation.y=Math.sin(c/4*n)/8*r,u.current.rotation.z=Math.sin(c/4*n)/20*r;let l=Math.sin(c/4*n)/10;l=i.mapLinear(l,-.1,.1,o?.[0]??-.1,o?.[1]??.1),u.current.position.y=l*a,u.current.updateMatrix()}),j.createElement(`group`,c,j.createElement(`group`,{ref:u,matrixAutoUpdate:!1},e))}),L=n(),R=[{name:`Post`,color:`#7fe0cf`,pos:[0,0,-6]},{name:`Review`,color:`#9ec5ff`,pos:[7,2,-24]},{name:`Apply`,color:`#ffd9a8`,pos:[-6,-1,-42]},{name:`Place`,color:`#8ff0b4`,pos:[5,1.5,-60]},{name:`Check in`,color:`#f6b8ff`,pos:[0,0,-78]}];function z(){return(0,j.useMemo)(()=>{let e=[new c(0,0,8),...R.map(e=>new c(e.pos[0],e.pos[1],e.pos[2]+7)),new c(0,0,-90)];return new l(e,!1,`centripetal`)},[])}function B({stage:e,index:t,progressRef:n}){let r=(0,j.useRef)(),a=(0,j.useRef)();return _(e=>{let o=e.clock.elapsedTime,s=i.clamp(n.current*(R.length+.5)-t+.6,0,1);r.current.material.emissiveIntensity=.4+s*3.2+Math.sin(o*2+t)*.25,a.current.rotation.y=o*.25+t,a.current.scale.setScalar(.85+s*.35)}),(0,L.jsxs)(`group`,{position:e.pos,ref:a,children:[(0,L.jsxs)(I,{speed:1.4,rotationIntensity:.6,floatIntensity:.8,children:[(0,L.jsxs)(`mesh`,{children:[(0,L.jsx)(`icosahedronGeometry`,{args:[1.6,+!f]}),f?(0,L.jsx)(`meshPhysicalMaterial`,{color:e.color,roughness:.15,metalness:.1,transmission:.6,thickness:1.2,clearcoat:1}):(0,L.jsx)(F,{samples:6,resolution:256,thickness:1.4,roughness:.08,chromaticAberration:.06,anisotropy:.2,distortion:.25,distortionScale:.4,temporalDistortion:.1,color:e.color,backside:!1})]}),(0,L.jsxs)(`mesh`,{ref:r,children:[(0,L.jsx)(`sphereGeometry`,{args:[.45,32,32]}),(0,L.jsx)(`meshStandardMaterial`,{color:e.color,emissive:e.color,emissiveIntensity:1,toneMapped:!1})]})]}),(0,L.jsx)(`pointLight`,{color:e.color,intensity:6,distance:14})]})}function V({curve:e,progressRef:t}){let n=(0,j.useMemo)(()=>new y(e,400,.045,6,!1),[e]),r=(0,j.useRef)();return(0,j.useEffect)(()=>()=>n.dispose(),[n]),_(()=>{let e=n.index.count;r.current.geometry.setDrawRange(0,Math.floor(e*i.clamp(t.current*1.08,0,1)))}),(0,L.jsxs)(L.Fragment,{children:[(0,L.jsx)(`mesh`,{geometry:n,children:(0,L.jsx)(`meshBasicMaterial`,{color:`#2a3f3b`,transparent:!0,opacity:.6})}),(0,L.jsx)(`mesh`,{geometry:n.clone(),ref:r,children:(0,L.jsx)(`meshBasicMaterial`,{color:`#7fe0cf`,toneMapped:!1})})]})}function H({curve:e,progressRef:t,read:n,assembleRef:r}){let{camera:a,pointer:o}=d(),s=(0,j.useMemo)(()=>new c,[]);return _(()=>{let c=n();t.current+=(c-t.current)*.08;let l=i.clamp(t.current,0,.999),u=e.getPointAt(l);a.position.set(u.x+o.x*1.2,u.y+1.2+o.y*.8,u.z),s.copy(e.getPointAt(Math.min(.999,l+.04))),a.lookAt(s),r.current=+(l>.56&&l<.78)}),null}function U(){let e=z(),t=(0,j.useRef)(0),n=(0,j.useRef)(0),r=(0,j.useMemo)(()=>h(null),[]),i=(0,j.useMemo)(()=>{let[e,t,n]=R[3].pos;return Array.from({length:900},(r,i)=>{let a=i/900*Math.PI*2,o=4+Math.sin(i*12.9)*.4;return[e+Math.cos(a)*o,t+Math.sin(a)*o*.35,n+Math.sin(a)*o]})},[]);return(0,L.jsxs)(v,{className:`scene-canvas`,camera:{position:[0,1,8],fov:55,near:.1,far:200},label:`Animated journey through the five stages: post, review, apply, place, check in`,children:[(0,L.jsx)(`color`,{attach:`background`,args:[`#07110f`]}),(0,L.jsx)(`fog`,{attach:`fog`,args:[`#07110f`,18,70]}),(0,L.jsx)(`ambientLight`,{intensity:.25}),(0,L.jsxs)(C,{resolution:128,children:[(0,L.jsx)(T,{form:`rect`,intensity:3,position:[0,6,-10],scale:[12,2,1],color:`#bff3ea`}),(0,L.jsx)(T,{form:`circle`,intensity:2,position:[-8,0,-30],scale:6,color:`#ffd9a8`}),(0,L.jsx)(T,{form:`ring`,intensity:2,position:[8,2,-50],scale:5,color:`#9ec5ff`})]}),(0,L.jsx)(k,{count:f?2200:7e3,radius:26,depth:110,assembleRef:n,targets:i}),(0,L.jsx)(V,{curve:e,progressRef:t}),R.map((e,n)=>(0,L.jsx)(B,{stage:e,index:n,progressRef:t},e.name)),(0,L.jsx)(H,{curve:e,progressRef:t,read:r,assembleRef:n}),!f&&(0,L.jsxs)(O,{multisampling:0,children:[(0,L.jsx)(D,{intensity:.9,luminanceThreshold:.25,mipmapBlur:!0}),(0,L.jsx)(E,{darkness:.55,offset:.25})]})]})}export{U as default};