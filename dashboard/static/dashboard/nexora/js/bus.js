import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const staticUrl = path => new URL(`../${path}`, import.meta.url).href;

// Procedural luxury coach inspired by the supplied cinematic sunset reference.
const W = 2.55, BEV = 0.12;
const WS0 = new THREE.Vector2(6.36, 1.7), WS1 = new THREE.Vector2(5.94, 3.2);
const AXLES = [-5.0, -3.3, 4.5];

function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

function bodyShape() {
  const s = new THREE.Shape();
  s.moveTo(-6.2, 0.55);
  AXLES.forEach(zc => { s.lineTo(zc - 0.72, 0.55); s.absarc(zc, 0.5, 0.72, Math.PI - 0.07, 0.07, true); });
  s.lineTo(6.0, 0.55); s.quadraticCurveTo(6.4, 0.55, 6.4, 0.95);
  s.lineTo(6.4, 1.45); s.quadraticCurveTo(6.4, 1.58, WS0.x, WS0.y);
  s.lineTo(WS1.x, WS1.y); s.quadraticCurveTo(5.86, 3.4, 5.5, 3.4);
  s.lineTo(-5.7, 3.4); s.quadraticCurveTo(-6.4, 3.4, -6.4, 2.8);
  s.lineTo(-6.4, 0.95); s.quadraticCurveTo(-6.4, 0.55, -6.2, 0.55);
  // Open the side panels behind the glazing so the cabin and its passengers can be seen.
  const windowZ = [-5.1, -3.9, -2.7, -1.5, -0.3, 0.9, 2.1, 3.3, 4.5];
  windowZ.forEach(z => {
    const hole = new THREE.Path();
    hole.moveTo(z - 0.52, 1.93);
    hole.lineTo(z - 0.52, 3.08);
    hole.lineTo(z + 0.52, 3.08);
    hole.lineTo(z + 0.52, 1.93);
    hole.closePath();
    s.holes.push(hole);
  });
  return s;
}

// Flat caps keep exact side normals, the rounded rim is smoothed, so reflections stay clean.
function bodyGeometries() {
  const g = new THREE.ExtrudeGeometry(bodyShape(), { depth: W - 2 * BEV, bevelEnabled: true, bevelThickness: BEV, bevelSize: BEV, bevelSegments: 7, curveSegments: 24, steps: 1 });
  g.rotateY(-Math.PI / 2); g.computeBoundingBox();
  g.translate(-(g.boundingBox.min.x + g.boundingBox.max.x) / 2, 0, 0);
  const pos = g.attributes.position.array, cap = [], rest = [], half = W / 2 - 1e-3;
  for (let i = 0; i < pos.length; i += 9) {
    const a = pos[i], b = pos[i + 3], c = pos[i + 6];
    const isCap = (a > half && b > half && c > half) || (a < -half && b < -half && c < -half);
    const t = isCap ? cap : rest; for (let k = 0; k < 9; k++) t.push(pos[i + k]);
  }
  const capGeo = new THREE.BufferGeometry();
  capGeo.setAttribute('position', new THREE.Float32BufferAttribute(cap, 3));
  const n = []; for (let i = 0; i < cap.length; i += 3) n.push(Math.sign(cap[i]), 0, 0);
  capGeo.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
  let restGeo = new THREE.BufferGeometry();
  restGeo.setAttribute('position', new THREE.Float32BufferAttribute(rest, 3));
  restGeo = mergeVertices(restGeo, 1e-4); restGeo.computeVertexNormals();
  return [capGeo, restGeo];
}

function makeWheel(mats) {
  const w = new THREE.Group();
  const prof = [[0.3, -0.16], [0.44, -0.165], [0.49, -0.14], [0.505, -0.08], [0.505, 0.08], [0.49, 0.14], [0.44, 0.165], [0.3, 0.16]].map(p => new THREE.Vector2(p[0], p[1]));
  const tyreG = new THREE.LatheGeometry(prof, 48); tyreG.rotateZ(Math.PI / 2);
  w.add(new THREE.Mesh(tyreG, mats.rubber));
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.31, 0.26, 40).rotateZ(Math.PI / 2), mats.alu); w.add(rim);
  const dish = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.02, 32).rotateZ(Math.PI / 2), mats.dark); dish.position.x = 0.135; w.add(dish);
  const lip = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.02, 10, 48).rotateY(Math.PI / 2), mats.chrome); lip.position.x = 0.13; w.add(lip);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.06, 24).rotateZ(Math.PI / 2), mats.chrome); hub.position.x = 0.15; w.add(hub);
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2;
    const nut = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.03, 8).rotateZ(Math.PI / 2), mats.chrome);
    nut.position.set(0.145, Math.cos(a) * 0.16, Math.sin(a) * 0.16); w.add(nut);
  }
  for (let i = 0; i < 5; i++) {
    const sp = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.2, 0.05), mats.alu); sp.position.x = 0.14;
    const pivot = new THREE.Group(); pivot.rotation.x = (i / 5) * Math.PI * 2; sp.position.y = 0.17; pivot.add(sp); w.add(pivot);
  }
  return w;
}

export function createBus() {
  const bus = new THREE.Group(); bus.name = 'coach';
  const body = new THREE.Group(); body.name = 'coachBody'; bus.add(body);
  const mats = {
    paint: new THREE.MeshPhysicalMaterial({ color: 0xf5f3eb, metalness: 0.42, roughness: 0.27, clearcoat: 1, clearcoatRoughness: 0.045 }),
    glass: new THREE.MeshPhysicalMaterial({ color: 0x334254, metalness: 0.18, roughness: 0.12, transmission: 0.16, transparent: true, opacity: 0.72, depthWrite: false, clearcoat: 1, clearcoatRoughness: 0.03 }),
    black: new THREE.MeshStandardMaterial({ color: 0x07080b, roughness: 0.6, metalness: 0.25 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x0b0d12, roughness: 0.5, metalness: 0.6 }),
    chrome: new THREE.MeshStandardMaterial({ color: 0xc9d3e0, roughness: 0.2, metalness: 1 }),
    alu: new THREE.MeshStandardMaterial({ color: 0x9aa4b4, roughness: 0.3, metalness: 1 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x0c0c0e, roughness: 0.92 }),
    roof: new THREE.MeshStandardMaterial({ color: 0xb8c2d2, roughness: 0.45, metalness: 0.5 }),
    accent: new THREE.MeshStandardMaterial({ color: 0x16a085, emissive: 0x16a085, emissiveIntensity: 1.15, roughness: 0.22 }),
    head: new THREE.MeshStandardMaterial({ color: 0xf5f3eb, emissive: 0xf5f3eb, emissiveIntensity: 3.4, roughness: 0.2 }),
    tail: new THREE.MeshStandardMaterial({ color: 0x400008, emissive: 0xff1e32, emissiveIntensity: 2.6, roughness: 0.3 })
  };
  bus.userData.mats = mats;
  const box = (w, h, d, m, x, y, z, r = 0.02, parent = body) => {
    const me = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.1, h / 2.1, d / 2.1)), m);
    me.position.set(x, y, z); me.castShadow = true; parent.add(me); return me;
  };

  const [capG, restG] = bodyGeometries();
  const bodyCap = new THREE.Mesh(capG, mats.paint), bodyRim = new THREE.Mesh(restG, mats.paint);
  bodyCap.name = 'bodyCaps'; bodyRim.name = 'bodyRim';
  [bodyCap, bodyRim].forEach(m => { m.castShadow = true; m.receiveShadow = true; body.add(m); });

  // Shared seat and passenger geometry keeps the cabin detailed without a large draw-call cost.
  const seatMat = new THREE.MeshStandardMaterial({ color: 0x151d2b, roughness: 0.82 });
  const seatBackGeo = new RoundedBoxGeometry(0.48, 0.68, 0.18, 3, 0.07);
  const seatBaseGeo = new RoundedBoxGeometry(0.48, 0.14, 0.42, 3, 0.05);
  const torsoGeo = new THREE.CapsuleGeometry(0.19, 0.36, 4, 8);
  const headGeo = new THREE.SphereGeometry(0.17, 12, 10);
  const hairGeo = new THREE.SphereGeometry(0.175, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.48);
  const shirtMats = [0x3478c7, 0xb84438, 0x41916a, 0x8b5eb8, 0xc28a31, 0x3b7180].map(color => new THREE.MeshStandardMaterial({ color, roughness: 0.78 }));
  const skinMats = [0x8e573f, 0xb87554, 0xd69b72, 0x70452f].map(color => new THREE.MeshStandardMaterial({ color, roughness: 0.85 }));
  const hairMats = [0x191513, 0x38291f, 0x5a4130].map(color => new THREE.MeshStandardMaterial({ color, roughness: 0.9 }));
  const passengerZ = [-5.1, -3.9, -2.7, -1.5, -0.3, 0.9, 2.1, 3.3, 4.5];
  passengerZ.forEach((z, row) => {
    [-0.38, 0.38].forEach((x, seat) => {
      const passenger = new THREE.Group();
      passenger.position.set(x, 0, z + (seat ? 0.16 : -0.16));
      const back = new THREE.Mesh(seatBackGeo, seatMat); back.position.set(0, 1.78, -0.1); passenger.add(back);
      const base = new THREE.Mesh(seatBaseGeo, seatMat); base.position.set(0, 1.48, 0.08); passenger.add(base);
      const shirt = new THREE.Mesh(torsoGeo, shirtMats[(row * 2 + seat) % shirtMats.length]); shirt.position.set(0, 2.22, 0); passenger.add(shirt);
      const skin = new THREE.Mesh(headGeo, skinMats[(row + seat) % skinMats.length]); skin.position.set(0, 2.72, 0.04); passenger.add(skin);
      const hair = new THREE.Mesh(hairGeo, hairMats[(row + seat * 2) % hairMats.length]); hair.position.set(0, 2.77, 0.04); passenger.add(hair);
      passenger.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
      body.add(passenger);
    });
  });

  // side glazing
  const gx = W / 2 + 0.006;
  box(0.03, 1.24, 11.7, mats.glass, gx, 2.5, 0.15, 0.012);
  box(0.03, 1.24, 10.8, mats.glass, -gx, 2.5, -0.3, 0.012);
  box(0.03, 2.1, 0.85, mats.glass, -gx, 2.05, 5.72, 0.02);
  [-4.6, -3.4, -2.2, -1.0, 0.2, 1.4, 2.6, 3.8].forEach(z => { box(0.045, 1.27, 0.07, mats.paint, gx + 0.012, 2.5, z, 0.01); box(0.045, 1.27, 0.07, mats.paint, -gx - 0.012, 2.5, z, 0.01); });
  box(0.045, 2.1, 0.07, mats.paint, -gx - 0.012, 2.05, 5.2, 0.01); box(0.045, 2.1, 0.07, mats.paint, -gx - 0.012, 2.05, 6.18, 0.01);
  box(0.045, 1.27, 0.07, mats.paint, gx + 0.012, 2.5, 5.0, 0.01); box(0.045, 1.27, 0.07, mats.paint, gx + 0.012, 2.5, 6.0, 0.01);
  [3.14, 1.86].forEach(y => { box(0.012, 0.014, 11.6, mats.chrome, gx + 0.02, y, 0.15, 0.005); box(0.012, 0.014, 11.6, mats.chrome, -gx - 0.02, y, 0.15, 0.005); });
  // accent belt line
  box(0.014, 0.035, 11.6, mats.accent, gx + 0.003, 1.5, 0.15, 0.006); box(0.014, 0.035, 11.6, mats.accent, -gx - 0.003, 1.5, 0.15, 0.006);
  // Graphic white shoulder sweep inspired by the luxury coach reference
  [-1, 1].forEach(s => {
    box(0.018, 0.09, 8.8, mats.chrome, s * (W / 2 + 0.012), 1.18, -0.2, 0.01);
    box(0.018, 0.055, 4.2, mats.chrome, s * (W / 2 + 0.012), 1.42, 4.15, 0.008);
  });

  // livery wordmark
  const wm = canvasTex(2048, 240, (g, w, h) => {
    g.clearRect(0, 0, w, h); g.fillStyle = '#F5F3EB'; g.font = '600 150px Inter, Arial'; g.textBaseline = 'middle'; g.textAlign = 'left';
    if ('letterSpacing' in g) g.letterSpacing = '26px'; g.fillText('WAKAPOINT', 40, h / 2 - 6);
    g.fillStyle = '#16A085'; g.fillRect(40, h - 30, 220, 6);
  });
  const wmMat = new THREE.MeshStandardMaterial({ map: wm, transparent: true, roughness: 0.4, metalness: 0.2, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
  const wmL = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 0.66), wmMat); wmL.position.set(W / 2 + 0.004, 0.92, 0.5); wmL.rotation.y = Math.PI / 2; body.add(wmL);
  const wmR = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 0.66), wmMat); wmR.position.set(-W / 2 - 0.004, 0.92, 0.5); wmR.rotation.y = -Math.PI / 2; body.add(wmR);

  // windshield
  const dir = WS1.clone().sub(WS0), len = dir.length(); dir.normalize();
  const nrm = new THREE.Vector2(dir.y, -dir.x), rake = Math.atan2(-dir.x, dir.y);
  const wsAt = (t0, t1, off) => { const tm = (t0 + t1) / 2, p = WS0.clone().addScaledVector(dir, len * tm).addScaledVector(nrm, BEV + off); return { z: p.x, y: p.y, h: len * (t1 - t0) }; };
  const f = wsAt(0.03, 0.8, 0.008), fr = box(2.26, f.h + 0.08, 0.02, mats.black, 0, f.y, f.z, 0.05); fr.rotation.x = -rake;
  const gp = wsAt(0.03, 0.8, 0.02), gl = box(2.16, gp.h, 0.03, mats.glass, 0, gp.y, gp.z, 0.06); gl.rotation.x = -rake;
  const ds = wsAt(0.9, 0.99, 0.02);
  const signTex = canvasTex(1024, 128, (g, w, h) => { g.fillStyle = '#092B25'; g.fillRect(0, 0, w, h); g.fillStyle = '#D6B56D'; g.font = '600 64px Inter, Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('WAKAPOINT EXPRESS', w / 2, h / 2 + 3); });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.2), new THREE.MeshBasicMaterial({ map: signTex, toneMapped: false })); sign.position.set(0, ds.y, ds.z + 0.01); sign.rotation.x = -rake; body.add(sign);
  [-0.55, 0.55].forEach(x => { const wp = box(0.012, 0.9, 0.012, mats.black, x, gp.y, gp.z + 0.02, 0.004); wp.rotation.x = -rake; wp.rotation.z = x > 0 ? 0.9 : -0.9; wp.position.y -= 0.12; });

  // front fascia
  [-1, 1].forEach(s => {
    box(0.64, 0.26, 0.08, mats.black, s * 0.74, 1.2, 6.53, 0.05);
    box(0.54, 0.12, 0.04, mats.head, s * 0.74, 1.2, 6.565, 0.04);
    box(0.5, 0.022, 0.03, mats.accent, s * 0.74, 1.05, 6.56, 0.01);
    box(0.4, 0.14, 0.05, mats.tail, s * 0.9, 1.3, -6.54, 0.03);
    box(0.4, 0.14, 0.05, mats.tail, s * 0.9, 2.95, -6.5, 0.03);
  });
  box(0.5, 0.24, 0.04, mats.dark, 0, 1.2, 6.54, 0.03);
  for (let i = 0; i < 4; i++) box(0.46, 0.012, 0.01, mats.chrome, 0, 1.12 + i * 0.05, 6.565, 0.004);
  box(1.15, 0.025, 0.018, mats.accent, 0, 1.02, 6.58, 0.008);
  [-1, 1].forEach(s => {
    box(0.42, 0.045, 0.018, mats.accent, s * 0.92, 1.72, 6.49, 0.008);
  });
  box(2.2, 0.08, 0.34, mats.black, 0, 0.5, 6.35, 0.03);
  const plateTexture = new THREE.TextureLoader().load(staticUrl('pictures/platenumber.png'));
  plateTexture.colorSpace = THREE.SRGBColorSpace;
  plateTexture.anisotropy = 8;
  const plateMat = new THREE.MeshBasicMaterial({ map: plateTexture, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2 });
  const frontPlate = new THREE.Mesh(new THREE.PlaneGeometry(0.58, 0.29), plateMat);
  frontPlate.name = 'frontLicensePlate';
  frontPlate.position.set(0, 0.66, 6.585);
  body.add(frontPlate);
  const rearPlate = new THREE.Mesh(new THREE.PlaneGeometry(0.58, 0.29), plateMat.clone());
  rearPlate.name = 'rearLicensePlate';
  rearPlate.position.set(0, 0.66, -6.585);
  rearPlate.rotation.y = Math.PI;
  body.add(rearPlate);
  box(1.9, 0.7, 0.03, mats.glass, 0, 2.5, -6.54, 0.05);
  box(0.52, 0.14, 0.02, new THREE.MeshStandardMaterial({ color: 0xe8edf5, roughness: 0.5 }), 0, 1.0, -6.54, 0.01);
  for (let i = 0; i < 6; i++) box(1.5, 0.02, 0.02, mats.black, 0, 1.55 + i * 0.07, -6.53, 0.005);

  // mirrors, roof gear, underbody
  [-1, 1].forEach(s => {
    box(0.34, 0.04, 0.05, mats.black, s * 1.42, 2.35, 5.95, 0.015);
    box(0.1, 0.52, 0.24, mats.black, s * 1.58, 2.3, 5.95, 0.04);
    box(0.012, 0.44, 0.19, mats.glass, s * 1.635, 2.3, 5.95, 0.005);
  });
  box(1.7, 0.2, 2.8, mats.roof, 0, 3.62, -3.4, 0.08); box(0.95, 0.06, 0.95, mats.roof, 0, 3.55, 1.4, 0.03);
  box(1.55, 0.035, 2.2, mats.accent, 0, 3.68, -3.4, 0.015);
  box(1.1, 0.08, 0.65, mats.black, 0, 3.62, 4.65, 0.025);
  box(0.3, 0.1, 0.5, mats.black, 0.6, 3.6, 4.0, 0.03);
  box(2.2, 0.14, 11.6, mats.black, 0, 0.42, 0, 0.04);

  // wheel wells and wheels
  const wheels = [];
  AXLES.forEach(zc => {
    const liner = new THREE.Mesh(new THREE.CylinderGeometry(0.565, 0.565, W - 0.3, 28, 1, true, 0, Math.PI).rotateZ(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x050607, roughness: 0.9, side: THREE.DoubleSide }));
    liner.position.set(0, 0.5, zc); body.add(liner);
    [1, -1].forEach(s => {
      const outer = new THREE.Group(); outer.position.set(s * 0.97, 0.5, zc); outer.rotation.y = s === 1 ? 0 : Math.PI;
      const spin = makeWheel(mats); outer.add(spin); outer.traverse(o => { if (o.isMesh) o.castShadow = true; });
      body.add(outer); wheels.push({ spin, dir: s });
    });
  });

  // headlamp spotlights and faint beam cones
  const spots = [];
  [-1, 1].forEach(s => {
    const sp = new THREE.SpotLight(0xf5f3eb, 2200, 80, 0.46, 0.75, 2);
    sp.position.set(s * 0.74, 1.2, 6.6); sp.target.position.set(s * 0.9, -0.3, 32);
    bus.add(sp, sp.target); spots.push(sp);
  });
  const coneGeo = new THREE.ConeGeometry(2.8, 26, 28, 1, true); coneGeo.translate(0, -13, 0); coneGeo.rotateX(-Math.PI / 2);
  const coneMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    uniforms: { c: { value: new THREE.Color(0xd6b56d) } },
    vertexShader: 'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
    fragmentShader: 'varying vec2 vUv;uniform vec3 c;void main(){float a=pow(vUv.y,2.2)*0.15;gl_FragColor=vec4(c*a,a);}'
  });
  [-1, 1].forEach(s => { const cone = new THREE.Mesh(coneGeo, coneMat); cone.position.set(s * 0.74, 1.2, 6.6); cone.rotation.x = 0.05; cone.name = 'beam' + s; bus.add(cone); });

  bus.traverse(o => { if (o.isMesh && !o.material.isShaderMaterial) { o.receiveShadow = false; } });
  bodyCap.receiveShadow = bodyRim.receiveShadow = true;

  return {
    bus,
    setEnv(tex) { Object.values(mats).forEach(m => { m.envMap = tex; m.envMapIntensity = m === mats.paint ? 1.35 : m === mats.glass ? 1.7 : 1.0; m.needsUpdate = true; }); },
    update(dt, speed, t) {
      wheels.forEach(w => { w.spin.rotation.x += w.dir * speed * dt / 0.505; });
      body.position.y = Math.sin(t * 9.3) * 0.0035 + Math.sin(t * 2.1) * 0.006;
      body.rotation.z = Math.sin(t * 1.7) * 0.0016; body.rotation.x = Math.sin(t * 2.6) * 0.0012;
    }
  };
}
