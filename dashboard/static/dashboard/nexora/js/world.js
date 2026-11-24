import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

const staticUrl = path => new URL(`../${path}`, import.meta.url).href;

const TILE = 160, TILES = 4;
const mulberry = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t;
}
const glowTex = () => canvasTex(128, 128, (g, w) => { const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.18, 'rgba(255,255,255,.55)'); r.addColorStop(.5, 'rgba(255,255,255,.12)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, w, w); });

function asphalt(flip) {
  return canvasTex(512, 1024, (g, W, H) => {
    if (flip) { g.translate(W, 0); g.scale(-1, 1); }
    const mx = x => (x + 6.5) / 16 * W, pm = W / 16;
    g.fillStyle = '#16181d'; g.fillRect(0, 0, W, H);
    const r = mulberry(5);
    for (let i = 0; i < 70000; i++) { g.fillStyle = r() > .5 ? `rgba(255,255,255,${r() * .09})` : `rgba(0,0,0,${r() * .25})`; g.fillRect(r() * W, r() * H, 1 + r() * 1.5, 1 + r() * 1.5); }
    [0, 3.7, 7.4].forEach(c => [-0.85, 0.85].forEach(o => { const gr = g.createLinearGradient(mx(c + o) - 14, 0, mx(c + o) + 14, 0); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(.5, 'rgba(0,0,0,.28)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(mx(c + o) - 14, 0, 28, H); }));
    g.fillStyle = 'rgba(214,222,238,.92)';
    [-1.85, 9.25].forEach(x => g.fillRect(mx(x) - pm * .07, 0, pm * .14, H));
    [1.85, 5.55].forEach(x => { for (let k = 0; k < 2; k++) g.fillRect(mx(x) - pm * .07, k * 512, pm * .14, 128); });
    for (let i = 0; i < 1400; i++) { g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(r() * W, r() * H, 1, 1); }
  });
}

function pineGeo() {
  const parts = [new THREE.ConeGeometry(1.55, 3.2, 8).translate(0, 2.3, 0), new THREE.ConeGeometry(1.2, 2.8, 8).translate(0, 4.1, 0), new THREE.ConeGeometry(.8, 2.4, 8).translate(0, 5.8, 0), new THREE.CylinderGeometry(.18, .24, 1.3, 6).translate(0, .65, 0)];
  return mergeGeometries(parts.map(p => p.index ? p.toNonIndexed() : p));
}

export function createMountains() {
  const g = new THREE.Group(); g.name = 'mountains';
  [[430, 95, 0x092b25, 0x153e36, 1], [340, 60, 0x092b25, 0x153e36, 2.7]].forEach(([R, amp, bot, top, seed], k) => {
    const geo = new THREE.CylinderGeometry(R, R, 120, 160, 1, true), p = geo.attributes.position, col = [];
    const cb = new THREE.Color(bot), ct = new THREE.Color(top);
    for (let i = 0; i < p.count; i++) {
      const a = Math.atan2(p.getZ(i), p.getX(i)), up = p.getY(i) > 0;
      if (up) { const n = .5 * Math.sin(3 * a + seed) + .3 * Math.sin(7 * a + 2 * seed) + .2 * Math.sin(13 * a + 4) + .12 * Math.sin(29 * a + seed) + .06 * Math.sin(53 * a); p.setY(i, 20 + (n + .8) * amp * .55); } else p.setY(i, -10);
      const c = up ? ct : cb; col.push(c.r, c.g, c.b);
    }
    geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false })); m.name = 'ridge' + k; g.add(m);
  });
  return g;
}

export function createWorld(scene) {
  const root = new THREE.Group(); root.name = 'world'; scene.add(root);
  const tex1 = asphalt(false), tex2 = asphalt(true);
  tex1.repeat.set(1, 560 / 32); tex2.repeat.set(1, 560 / 32);
  const road1 = new THREE.Mesh(new THREE.PlaneGeometry(16, 560), new THREE.MeshStandardMaterial({ map: tex1, roughness: .6 })); road1.rotation.x = -Math.PI / 2; road1.position.set(1.5, 0, 120); road1.receiveShadow = true; road1.name = 'roadMain';
  const road2 = new THREE.Mesh(new THREE.PlaneGeometry(16, 560), new THREE.MeshStandardMaterial({ map: tex2, roughness: .6 })); road2.rotation.x = -Math.PI / 2; road2.position.set(19.5, 0, 120); road2.name = 'roadOncoming';
  const gtex = canvasTex(256, 256, (g, w) => { const r = mulberry(11); g.fillStyle = '#15151a'; g.fillRect(0, 0, w, w); for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${25 + r() * 22},${25 + r() * 18},${31 + r() * 20},${.25 + r() * .42})`; g.fillRect(r() * w, r() * w, 2, 2); } });
  gtex.repeat.set(90, 140);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(900, 1100), new THREE.MeshStandardMaterial({ map: gtex, roughness: 1 })); ground.rotation.x = -Math.PI / 2; ground.position.set(10, -.04, 120); ground.name = 'ground';
  root.add(ground, road1, road2);

  // shared geometry
  const treeGeo = pineGeo(), treeMat = new THREE.MeshLambertMaterial({ color: 0xffffff });
  const poleG = new THREE.CylinderGeometry(.07, .1, 9, 8).translate(0, 4.5, 0);
  const lampR = mergeGeometries([poleG.clone(), new THREE.BoxGeometry(2.2, .08, .08).translate(1.1, 8.9, 0)]);
  const lampM = mergeGeometries([poleG.clone(), new THREE.BoxGeometry(2.2, .08, .08).translate(-1.1, 8.9, 0), new THREE.BoxGeometry(2.2, .08, .08).translate(1.1, 8.9, 0)]);
  const metal = new THREE.MeshStandardMaterial({ color: 0x4a5262, roughness: .5, metalness: .7 });
  const concrete = new THREE.MeshStandardMaterial({ color: 0x3b4352, roughness: .85 });
  const gl = glowTex();
  const glowMat = new THREE.PointsMaterial({ size: 2.4, map: gl, color: 0xd6b56d, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const coreMat = new THREE.PointsMaterial({ size: .7, map: gl, color: 0xf5f3eb, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const poolMat = new THREE.MeshBasicMaterial({ map: gl, color: 0xd6b56d, transparent: true, opacity: .2, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
  const poolG = new THREE.PlaneGeometry(13, 13).rotateX(-Math.PI / 2);
  const signTex = canvasTex(512, 160, (g, w, h) => { g.fillStyle = '#153E36'; g.fillRect(0, 0, w, h); g.strokeStyle = '#F5F3EB'; g.lineWidth = 6; g.strokeRect(8, 8, w - 16, h - 16); g.fillStyle = '#F5F3EB'; g.font = '600 46px Inter, Arial'; g.textBaseline = 'middle'; g.fillText('Eastvale', 34, 56); g.fillText('Lakeshore', 34, 112); g.textAlign = 'right'; g.font = '500 40px Inter, Arial'; g.fillText('38 km', w - 34, 56); g.fillText('112 km', w - 34, 112); });
  const signMat = new THREE.MeshStandardMaterial({ map: signTex, emissiveMap: signTex, emissive: 0xffffff, emissiveIntensity: .55, roughness: .6 });

  const dummy = new THREE.Object3D();
  function makeTile(seed, withGantry) {
    const r = mulberry(seed), g = new THREE.Group();
    const N = 120, trees = new THREE.InstancedMesh(treeGeo, treeMat, N), c = new THREE.Color();
    for (let i = 0; i < N; i++) {
      const left = i % 2, x = left ? 29 + r() * 75 : -(9.5 + r() * 65), s = .8 + r() * .9;
      dummy.position.set(x, 0, r() * TILE); dummy.rotation.y = r() * 6; dummy.scale.set(s, s * (.9 + r() * .5), s); dummy.updateMatrix(); trees.setMatrixAt(i, dummy.matrix);
      trees.setColorAt(i, c.setHSL(.4 + r() * .1, .35, .05 + r() * .04));
    }
    trees.name = 'trees'; g.add(trees);
    const lamps = [], per = TILE / 32;
    const pR = new THREE.InstancedMesh(lampR, metal, per), pM = new THREE.InstancedMesh(lampM, metal, per), pools = new THREE.InstancedMesh(poolG, poolMat, per * 3);
    for (let i = 0; i < per; i++) {
      const z = 8 + i * 32;
      dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1);
      dummy.position.set(-7.2, 0, z); dummy.updateMatrix(); pR.setMatrixAt(i, dummy.matrix);
      dummy.position.set(10.5, 0, z); dummy.updateMatrix(); pM.setMatrixAt(i, dummy.matrix);
      [[-5.0, z], [8.3, z], [12.7, z]].forEach(([x, zz], k) => { lamps.push(x, 8.8, zz); dummy.position.set(x, .03, zz); dummy.updateMatrix(); pools.setMatrixAt(i * 3 + k, dummy.matrix); });
    }
    g.add(pR, pM, pools);
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lamps, 3));
    g.add(new THREE.Points(lg, glowMat), new THREE.Points(lg, coreMat));
    const rail = new THREE.Mesh(new THREE.BoxGeometry(.07, .32, TILE), metal); rail.position.set(-7.4, .62, TILE / 2); rail.castShadow = false; g.add(rail);
    const posts = new THREE.InstancedMesh(new THREE.BoxGeometry(.1, .8, .1), metal, TILE / 4);
    for (let i = 0; i < TILE / 4; i++) { dummy.position.set(-7.45, .4, i * 4 + 1); dummy.updateMatrix(); posts.setMatrixAt(i, dummy.matrix); }
    g.add(posts);
    const med = new THREE.Mesh(new RoundedBoxGeometry(.6, .85, TILE, 2, .12), concrete); med.position.set(10.5, .42, TILE / 2); g.add(med);
    if (withGantry) {
      const gz = TILE * .55;
      [-7.0, 10.9].forEach(x => { const p = new THREE.Mesh(new THREE.CylinderGeometry(.14, .16, 7, 10), metal); p.position.set(x, 3.5, gz); g.add(p); });
      const beam = new THREE.Mesh(new THREE.BoxGeometry(18.2, .5, .4), metal); beam.position.set(1.95, 6.9, gz); g.add(beam);
      [-1.2, 5.6].forEach(x => { const s = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 1.44), signMat); s.position.set(x, 5.9, gz - .22); s.rotation.y = Math.PI; g.add(s); });
    }
    return g;
  }
  const tiles = [];
  for (let i = 0; i < TILES; i++) { const t = makeTile(100 + i * 17, i % 2 === 0); t.position.z = -TILE * 1.5 + i * TILE; t.name = 'tile' + i; root.add(t); tiles.push(t); }

  // realistic traffic layer
  const traffic = [], carHues = [0x101826, 0x2a3342, 0x5a6270, 0x1b2a45, 0x6b1f2a, 0x1c1f26, 0xe2e6ed];
  const carGlass = new THREE.MeshPhysicalMaterial({ color: 0x070c12, roughness: .08, metalness: .9, clearcoat: 1, clearcoatRoughness: .04 });
  const rubber = new THREE.MeshStandardMaterial({ color: 0x080809, roughness: .88 });
  const chrome = new THREE.MeshStandardMaterial({ color: 0xd8dde6, roughness: .22, metalness: 1 });
  const ptsMat = (color, size) => new THREE.PointsMaterial({ size, map: gl, color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const headGlow = ptsMat(0xe4f4ff, 1.5), tailGlow = ptsMat(0xff2a3a, 1.1);

  function addLights(car, length) {
    const mk = (zz, mat, positions = [-.68, .68]) => {
      const bg = new THREE.BufferGeometry();
      bg.setAttribute('position', new THREE.Float32BufferAttribute(positions.flatMap(x => [x, .72, zz]), 3));
      car.add(new THREE.Points(bg, mat));
    };
    mk(length / 2 + .02, headGlow);
    mk(-length / 2 - .02, tailGlow);
  }

  function addWheel(car, x, y, z, radius, width) {
    const wheel = new THREE.Group();
    const tyre = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, width, 24).rotateZ(Math.PI / 2), rubber);
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(radius * .58, radius * .58, width * 1.03, 20).rotateZ(Math.PI / 2), chrome);
    wheel.add(tyre, rim);
    wheel.position.set(x, y, z);
    wheel.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    car.add(wheel);
    return wheel;
  }

  function makeSedan(hue) {
    const car = new THREE.Group();
    const paint = new THREE.MeshPhysicalMaterial({ color: hue, roughness: .28, metalness: .68, clearcoat: 1, clearcoatRoughness: .055 });
    const body = new THREE.Mesh(new RoundedBoxGeometry(1.92, .68, 4.65, 4, .12), paint);
    body.position.y = .68; car.add(body);
    const cab = new THREE.Mesh(new RoundedBoxGeometry(1.68, .62, 2.18, 4, .16), carGlass); cab.position.set(0, 1.18, -.15); car.add(cab);
    const hood = new THREE.Mesh(new RoundedBoxGeometry(1.82, .08, 1.16, 3, .06), paint); hood.position.set(0, 1.05, 1.62); car.add(hood);
    const wheels = [];
    [[-.82, -.78], [.82, -.78], [-.82, 1.48], [.82, 1.48]].forEach(([x, z]) => wheels.push(addWheel(car, x, .48, z, .43, .18)));
    addLights(car, 4.65); car.userData.wheels = wheels;
    return car;
  }

  function makeSuv(hue) {
    const car = new THREE.Group();
    const paint = new THREE.MeshPhysicalMaterial({ color: hue, roughness: .32, metalness: .62, clearcoat: .9 });
    const body = new THREE.Mesh(new RoundedBoxGeometry(2.05, 1.0, 4.9, 4, .15), paint); body.position.y = .78; car.add(body);
    const cab = new THREE.Mesh(new RoundedBoxGeometry(1.82, .86, 2.65, 4, .16), carGlass); cab.position.set(0, 1.48, -.25); car.add(cab);
    const railMat = new THREE.MeshStandardMaterial({ color: 0x15171b, roughness: .5, metalness: .7 });
    [-.77, .77].forEach(x => { const rail = new THREE.Mesh(new THREE.BoxGeometry(.08, .06, 2.5), railMat); rail.position.set(x, 1.94, -.2); car.add(rail); });
    const wheels = [];
    [[-.98, -1.56], [.98, -1.56], [-.98, 1.58], [.98, 1.58]].forEach(([x, z]) => wheels.push(addWheel(car, x, .58, z, .51, .22)));
    addLights(car, 4.9); car.userData.wheels = wheels;
    return car;
  }

  let ferrariTemplate = null;
  function installFerrariTemplate(gltf) {
    const template = gltf.scene.children[0] || gltf.scene;
    // Keep the GLB's native scale, as in the Three.js car example this model comes from.
    const bodyMaterial = new THREE.MeshPhysicalMaterial({ color: 0xc51218, metalness: 1, roughness: .5, clearcoat: 1, clearcoatRoughness: .03 });
    const detailsMaterial = new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: .5 });
    const glassMaterial = new THREE.MeshPhysicalMaterial({ color: 0xffffff, metalness: .25, roughness: 0, transmission: 1, transparent: true });
    ['body'].forEach(name => { const part = template.getObjectByName(name); if (part) part.material = bodyMaterial; });
    ['rim_fl', 'rim_fr', 'rim_rr', 'rim_rl', 'trim'].forEach(name => { const part = template.getObjectByName(name); if (part) part.material = detailsMaterial; });
    const glass = template.getObjectByName('glass'); if (glass) glass.material = glassMaterial;

    const shadow = new THREE.TextureLoader().load(staticUrl('models/ferrari_ao.png'));
    shadow.colorSpace = THREE.SRGBColorSpace;
    const shadowMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(.655 * 4, 1.3 * 4),
      new THREE.MeshBasicMaterial({ map: shadow, blending: THREE.MultiplyBlending, toneMapped: false, transparent: true, premultipliedAlpha: true })
    );
    shadowMesh.rotation.x = -Math.PI / 2;
    shadowMesh.renderOrder = 2;
    template.add(shadowMesh);

    template.traverse(o => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        if (o.material) { o.material.envMapIntensity = 1.55; o.material.needsUpdate = true; }
      }
    });
    ferrariTemplate = template;
    traffic.forEach(entry => {
      if (entry.type !== 'ferrari') return;
      const old = entry.car;
      const replacement = makeFerrari(entry.hue);
      replacement.position.copy(old.position);
      // The imported GLTF faces the opposite local Z direction from the
      // procedural traffic cars, so invert its heading on replacement.
      replacement.rotation.copy(old.rotation);
      replacement.rotation.y += Math.PI;
      // Keep the traffic simulation state when swapping the temporary sedan
      // for the asynchronously loaded Ferrari model.
      replacement.userData = { ...old.userData, ...replacement.userData };
      root.remove(old);
      root.add(replacement);
      entry.car = replacement;
    });
  }

  const dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath(staticUrl('draco/'));
  const ferrariLoader = new GLTFLoader();
  ferrariLoader.setDRACOLoader(dracoLoader);
  ferrariLoader.load(staticUrl('models/ferrari.glb'), gltf => {
    installFerrariTemplate(gltf);
  }, undefined, error => {
    console.error('Could not load the Ferrari traffic model:', error);
    ferrariTemplate = null;
  });

  function makeFerrari(hue = 0xc51218) {
    if (!ferrariTemplate) return makeSedan(0x7a1018);
    const car = ferrariTemplate.clone(true);
    const body = car.getObjectByName('body');
    if (body?.material) {
      body.material = body.material.clone();
      body.material.color.setHex(hue);
    }
    car.traverse(o => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    car.userData.wheels = ['wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'].map(name => {
      let wheel = null;
      car.traverse(o => { if (o.name === name) wheel = o; });
      return wheel;
    }).filter(Boolean);
    return car;
  }

  function addTrafficCar(x, z, cruise, hue, oncoming, type, laneTarget = x) {
    cruise *= 0.86;
    const ferrariLoaded = type === 'ferrari' && ferrariTemplate;
    const car = type === 'suv' ? makeSuv(hue) : type === 'ferrari' ? makeFerrari(hue) : makeSedan(hue);
    car.position.set(x, 0, z);
    car.rotation.y = (oncoming ? Math.PI : 0) + (ferrariLoaded ? Math.PI : 0);
    car.userData.baseY = 0;
    car.userData.speed = cruise;
    car.userData.oncoming = oncoming;
    car.userData.lane = laneTarget;
    car.userData.laneFrom = x;
    car.userData.lanePhase = mulberry(600 + Math.round(z + x * 100))();
    car.userData.accel = 0;
    car.userData.targetSpeed = cruise;
    root.add(car);
    traffic.push({ car, z, cruise, oncoming, type, hue, lastZ: z });
  }

  const tr = mulberry(31);
  // Main-flow lane traffic, with staggered speeds and an occasional smooth lane change.
  const lane1 = 3.7, lane2 = 7.4, lane3 = 13.6, lane4 = 17.3, lane5 = 21.0;
  [
    [lane1, -18, 27 + tr() * 3, 0x9da5af, false, 'ferrari'],
    [lane2, 38, 30 + tr() * 4, 0x101826, false, 'ferrari'],
    [lane1, 112, 24 + tr() * 3, 0xdce1e7, false, 'ferrari'],
    [lane2, -78, 32 + tr() * 4, 0x6b1f2a, false, 'ferrari'],
    [lane1, 246, 29 + tr() * 3, 0x1b2a45, false, 'ferrari'],
    [lane2, 330, 26 + tr() * 3, 0x101010, false, 'ferrari'],
    [lane2, 46, 34 + tr() * 4, 0xc51218, false, 'ferrari'],
    [lane3, 42, 28 + tr() * 5, 0x5a6270, true, 'ferrari'],
    [lane4, 86, 33 + tr() * 5, 0x101826, true, 'ferrari'],
    [lane5, 132, 30 + tr() * 4, 0xe2e6ed, true, 'ferrari'],
    [lane4, 188, 35 + tr() * 5, 0x1b1f26, true, 'ferrari'],
    [lane3, 244, 31 + tr() * 4, 0x6b1f2a, true, 'ferrari']
  ].forEach(([x, z, v, hue, oncoming, type]) => addTrafficCar(x, z, v, hue, oncoming, type));

  let dist = 0;
  return {
    root,
    update(dt, speed) {
      const d = speed * dt; dist += d;
      const off = -d / 32; tex1.offset.y += off; tex2.offset.y += off;
      tiles.forEach(t => { t.position.z -= d; if (t.position.z + TILE < -TILE * 1.6) t.position.z += TILE * TILES; });
      traffic.forEach(c => {
        const desired = c.cruise + Math.sin(dist * .018 + c.car.userData.lanePhase * 7) * 1.8;
        c.car.userData.targetSpeed = desired;
        c.car.userData.accel += (desired - c.cruise - c.car.userData.accel) * Math.min(1, dt * .25);
        c.v = c.cruise + c.car.userData.accel;
        c.z += (c.oncoming ? -(speed + c.v) : (c.v - speed)) * dt;
        if (c.z < -240) c.z += 520; if (c.z > 280) c.z -= 520;
        c.car.position.z = c.z;
        const phase = c.car.userData.lanePhase;
        if (Math.sin(dist * .006 + phase * 11) > .985) {
          const laneOptions = [3.7, 7.4, 13.6, 17.3, 21.0];
          c.car.userData.lane = laneOptions[Math.floor(phase * laneOptions.length) % laneOptions.length];
        }
        const laneBlend = 1 - Math.exp(-dt * .32);
        c.car.position.x += (c.car.userData.lane - c.car.position.x) * laneBlend;
        const heading = (c.car.userData.lane - c.car.position.x) * .018;
        c.car.rotation.z = THREE.MathUtils.lerp(c.car.rotation.z, -heading, laneBlend);
        c.car.position.y = c.car.userData.baseY + Math.sin(dist * .16 + phase * 9) * .008;
        c.car.userData.wheels?.forEach(wheel => {
          if (wheel) wheel.rotation.x -= c.v * dt / .43;
        });
      });
    }
  };
}
