import * as THREE from 'three';
import { createBus } from './bus.js';
import { createWorld, createMountains } from './world.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const KEYS = [
  { t: 0, p: V(-4.6, 0.95, 14.8), l: V(0.1, 2.75, 4.0) },
  { t: 0.25, p: V(-14.5, 1.8, 7.5), l: V(0, 1.9, 0.5) },
  { t: 0.5, p: V(-3.8, 0.75, 8.0), l: V(-0.9, 0.95, 5.0) },
  { t: 0.75, p: V(2.9, 0.8, 12.8), l: V(0.3, 1.4, 6.3) },
  { t: 1, p: V(7.5, 3.4, -15), l: V(0, 1.9, -3) }
];
const ease = t => t * t * t * (t * (t * 6 - 15) + 10);

function skyMaterial(boost = 1) {
  const col = h => new THREE.Color(h);
  return new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: col(0x092b25) }, mid: { value: col(0x153e36) }, hor: { value: col(0xd6b56d) }, bot: { value: col(0x092b25) }, k: { value: boost } },
    vertexShader: 'varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
    fragmentShader: `varying vec3 vP;uniform vec3 top,mid,hor,bot;uniform float k;
      void main(){float h=normalize(vP).y;vec3 c=mix(hor,mid,smoothstep(0.0,.28,h));c=mix(c,top,smoothstep(.22,.85,h));c=mix(c,bot,smoothstep(0.0,-.18,h));
      gl_FragColor=vec4(c*k,1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }`
  });
}

function buildEnv(renderer) {
  const es = new THREE.Scene();
  es.add(new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), skyMaterial(1.35)));
  const panel = (w, h, pos, c) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.set(...pos); m.lookAt(0, 0, 0); es.add(m); };
  panel(40, 10, [0, 30, 0], new THREE.Color(6, 7, 9));
  panel(8, 30, [-30, 12, 0], new THREE.Color(1.4, 3, 5));
  panel(8, 30, [30, 10, -5], new THREE.Color(3, 3.4, 4));
  panel(30, 4, [0, 4, -35], new THREE.Color(8, 3.2, 1.2));
  panel(24, 3, [0, 3, 35], new THREE.Color(2, 3, 4));
  const pm = new THREE.PMREMGenerator(renderer);
  const rt = pm.fromScene(es, 0.03); pm.dispose();
  return rt.texture;
}

export function createScene(container, { reduceMotion = false } = {}) {
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); } catch (e) { return null; }
  if (!renderer.getContext()) return null;
  const mobile = matchMedia('(max-width:800px)').matches || 'ontouchstart' in window;
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.25 : 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene(); scene.name = 'highwayScene';
  scene.fog = new THREE.FogExp2(0x153e36, 0.0085);
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 900); camera.name = 'heroCamera';

  const dome = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), skyMaterial(1.18)); dome.name = 'sunsetSky'; dome.renderOrder = -2; scene.add(dome);
  const sp = [], rs = (() => { let a = 9; return () => (a = (a * 16807) % 2147483647) / 2147483647; })();
  for (let i = 0; i < 700; i++) { const th = rs() * Math.PI * 2, ph = Math.acos(0.08 + rs() * 0.92); sp.push(580 * Math.sin(ph) * Math.cos(th), 580 * Math.cos(ph), 580 * Math.sin(ph) * Math.sin(th)); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
  scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ size: 1.6, sizeAttenuation: false, color: 0xcfe0ff, transparent: true, opacity: 0.08, fog: false, depthWrite: false })));
  const mc = document.createElement('canvas'); mc.width = mc.height = 256; const mg = mc.getContext('2d');
  const rg = mg.createRadialGradient(128, 128, 20, 128, 128, 128); rg.addColorStop(0, 'rgba(190,215,255,.55)'); rg.addColorStop(1, 'rgba(190,215,255,0)'); mg.fillStyle = rg; mg.fillRect(0, 0, 256, 256);
  mg.fillStyle = '#ffd9ad'; mg.beginPath(); mg.arc(128, 128, 30, 0, 7); mg.fill();
  const sunsetSprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(mc), fog: false, depthWrite: false, toneMapped: false })); sunsetSprite.scale.set(140, 140, 1); sunsetSprite.position.set(-190, 132, -430); sunsetSprite.name = 'sunset'; scene.add(sunsetSprite);
  scene.add(createMountains());

  const env = buildEnv(renderer); scene.environment = env;   scene.environmentIntensity = 0.38;
  scene.add(new THREE.HemisphereLight(0xd6b56d, 0x092b25, 0.82));
  const moon = new THREE.DirectionalLight(0xd6b56d, 2.8); moon.name = 'sunsetLight'; moon.position.set(-14, 20, 10);
  moon.castShadow = true; moon.shadow.mapSize.set(mobile ? 1024 : 2048, mobile ? 1024 : 2048);
  Object.assign(moon.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 60 });
  moon.shadow.bias = -0.0006; moon.shadow.normalBias = 0.03; scene.add(moon, moon.target);
  const rim = new THREE.DirectionalLight(0x16a085, 2.2); rim.name = 'rimLight'; rim.position.set(10, 5, -14); scene.add(rim);

  const world = createWorld(scene);
  const coach = createBus(); coach.setEnv(env); coach.bus.position.y = 0.005; scene.add(coach.bus);

  // state
  let target = 0, prog = 0, active = true, raf = false, last = performance.now(), time = 0, mx = 0, my = 0, smx = 0, smy = 0, speed = reduceMotion ? 8 : 22;
  addEventListener('pointermove', e => { mx = (e.clientX / innerWidth) * 2 - 1; my = (e.clientY / innerHeight) * 2 - 1; }, { passive: true });

  const tp = new THREE.Vector3(), tl = new THREE.Vector3(), tmp = new THREE.Vector3();
  function applyCamera(dt) {
    prog += (target - prog) * (1 - Math.exp(-dt * 3.2));
    let i = 0; while (i < KEYS.length - 2 && prog > KEYS[i + 1].t) i++;
    const a = KEYS[i], b = KEYS[i + 1], u = ease(THREE.MathUtils.clamp((prog - a.t) / (b.t - a.t), 0, 1));
    tp.copy(a.p).lerp(b.p, u); tl.copy(a.l).lerp(b.l, u);
    const k = camera.aspect < 1.3 ? 1 + (1.3 - camera.aspect) * 0.55 : 1;
    tp.sub(tl).multiplyScalar(k).add(tl);
    const m = reduceMotion ? 0 : 1; smx += (mx - smx) * (1 - Math.exp(-dt * 3)); smy += (my - smy) * (1 - Math.exp(-dt * 3));
    tp.x += smx * 0.8 * m + Math.sin(time * 0.25) * 0.12 * m; tp.y += -smy * 0.4 * m + Math.sin(time * 0.31) * 0.05 * m;
    tl.x += smx * 0.35 * m; tl.y += -smy * 0.18 * m;
    camera.position.copy(tp); camera.lookAt(tl);
  }

  function frame() {
    const now = performance.now(), dt = Math.min(0.05, (now - last) / 1000); last = now; time += dt;
    world.update(dt, speed); coach.update(dt, speed, time); applyCamera(dt);
    renderer.render(scene, camera);
  }
  let readyRes; const ready = new Promise(r => { readyRes = r; });
  let first = true;
  const loop = () => { frame(); if (first) { first = false; readyRes(); } };
  function start() { if (raf) return; raf = true; last = performance.now(); renderer.setAnimationLoop(loop); }
  function stop() { if (!raf) return; raf = false; renderer.setAnimationLoop(null); }

  function resize() {
    const w = container.clientWidth || innerWidth, h = container.clientHeight || innerHeight;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(container); resize();
  document.addEventListener('visibilitychange', () => { document.hidden ? stop() : (active && start()); });
  renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); stop(); });
  start();

  return {
    ready,
    setProgress(t) { target = THREE.MathUtils.clamp(t, 0, 1); },
    setActive(a) { active = a; a ? start() : stop(); }
  };
}
