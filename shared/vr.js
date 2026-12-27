// Headset mode: WebXR session, controllers and hands, teleport, walking, menu. Loaded by app.js only when it draws for a headset.
import * as THREE from 'three/webgpu';
import { texture, uniform, vec3, vec4, uv, smoothstep, float } from 'three/tsl';

const HZ = 90, SKY = .6, UP = new THREE.Vector3(0, 1, 0);
const SHARP = 1.25;                                  // x the default size = the pixels of the Quest 3 panels (2100 x 2200 per eye)
const PLAIN = (r, g, b, o = {}) => { const m = new THREE.MeshBasicNodeMaterial(o); m.colorNode = vec4(r, g, b, 1); return m; };   // display colours

export function setup({ renderer, scene, camera, me, stick, walk, light, thin, density, go, free, surface, blocked, title, VIEWS, F, uEye, setDusk, getDusk }) {
  const xr = renderer.xr;
  xr.enabled = true; xr.setReferenceSpaceType('local-floor');
  const rig = new THREE.Group(); scene.add(rig); rig.add(camera);
  const api = { on: false, enter, frame, rig, stats: {}, scale: null, foveation: 0, level: 0, res: 1, pin: false, menuOpen: () => menu.visible };
  const head = new THREE.Vector3(), headQ = new THREE.Quaternion(), headDir = new THREE.Vector3(), v = new THREE.Vector3(), w = new THREE.Vector3(), qt = new THREE.Quaternion();
  let ry = 0, lift = 0, headY = 1.6, first = false, lastX = 0, lastZ = 0;

  // ---------------------------------------------------------------- things only seen in the headset
  const veil = uniform(0), veilMesh = new THREE.Mesh(new THREE.SphereGeometry(.3, 16, 12), new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, transparent: true, depthTest: false, depthWrite: false }));
  veilMesh.material.colorNode = vec4(.09, .08, .07, veil); veilMesh.renderOrder = 100; veilMesh.frustumCulled = false; veilMesh.visible = false; rig.add(veilMesh);
  const DOTS = 40, dots = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), PLAIN(1, 1, 1), DOTS); dots.frustumCulled = false; dots.visible = false; dots.renderOrder = 7; scene.add(dots);
  const spot = new THREE.Group(), disc = new THREE.Mesh(new THREE.CircleGeometry(.34, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }));
  { const d = uv().sub(.5).length().mul(2); disc.material.colorNode = vec4(1, 1, 1, smoothstep(.8, .84, d).mul(float(1).sub(smoothstep(.96, 1, d))).mul(.95).add(float(1).sub(smoothstep(.8, .84, d)).mul(.22))); }
  spot.add(disc); spot.visible = false; disc.renderOrder = 6; scene.add(spot);
  const cursor = new THREE.Mesh(new THREE.SphereGeometry(.009, 16, 12), PLAIN(.94, .54, .24, { depthTest: false, transparent: true })); cursor.renderOrder = 12; cursor.visible = false; scene.add(cursor);

  // ---------------------------------------------------------------- menu: a panel in front of the visitor
  const W = 1536, H = 1360, PW = .86, PH = PW * H / W, cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.NoColorSpace; tex.anisotropy = 8; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true;
  const menu = new THREE.Group(), board = new THREE.Mesh(new THREE.PlaneGeometry(PW, PH), new THREE.MeshBasicNodeMaterial({ transparent: true })); board.material.colorNode = texture(tex, uv());
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false })); glow.material.colorNode = vec4(.94, .54, .24, .3); glow.position.z = .002; glow.renderOrder = 11;
  board.renderOrder = 10; menu.add(board, glow); menu.visible = false; scene.add(menu);
  const buttons = [];
  VIEWS.forEach(([n], i) => buttons.push({ n, x: 64 + (i % 3) * 474, y: 188 + Math.floor(i / 3) * 144, w: 460, h: 130, act: () => jump(i) }));
  buttons.push({ n: () => getDusk() > .5 ? 'Switch to day' : 'Switch to dusk', x: 64, y: 656, w: 460, h: 130, strong: true, act: () => { setDusk(getDusk() > .5 ? 0 : 1); paintMenu(); } },
    { n: 'Close menu', x: 538, y: 656, w: 460, h: 130, act: () => { menu.visible = false; } }, { n: 'Leave VR', x: 1012, y: 656, w: 460, h: 130, act: () => xr.getSession()?.end() },
    { n: 'Match my real floor', x: 64, y: 800, w: 934, h: 130, act: () => { setting = true; paintMenu(); } });
  const cancel = [{ n: 'Cancel', x: 64, y: 656, w: 460, h: 130, act: () => { setting = false; paintMenu(); } }];
  let setting = false;                               // waiting for a controller or a hand on the real floor
  let hands = false;
  function paintMenu() {
    const c = cv.getContext('2d'), font = (s, wt = 400) => { c.font = `${wt} ${s}px Jost, Futura, sans-serif`; };
    c.clearRect(0, 0, W, H); c.fillStyle = '#24221e'; c.beginPath(); c.roundRect(0, 0, W, H, 40); c.fill();
    c.fillStyle = '#f0eadf'; c.textBaseline = 'middle'; font(84); c.textAlign = 'left'; c.fillText(title, 64, 104);
    if (setting) { c.fillStyle = '#d6cbb7'; font(54); (hands ? ['Touch the real floor with your fingertips,', 'then pinch without lifting your hand.'] : ['Rest a controller on the real floor,', 'then pull its trigger.']).concat('The house will settle at that height.').forEach((t, i) => c.fillText(t, 64, 260 + i * 92)); }
    c.textAlign = 'center';
    for (const b of setting ? cancel : buttons) {
      c.fillStyle = b.strong ? '#f08a3c' : '#454037'; c.beginPath(); c.roundRect(b.x, b.y, b.w, b.h, 16); c.fill();
      c.fillStyle = b.strong ? '#1d1b17' : '#f0eadf'; font(54, 500); c.fillText(typeof b.n === 'function' ? b.n() : b.n, b.x + b.w / 2, b.y + b.h / 2 + 3);
    }
    c.textAlign = 'left'; c.fillStyle = '#d6cbb7'; font(46);
    if (!setting) (hands ? ['Pinch and hold, aim at the ground, release to go there.', 'Pinch towards the sky to open this menu again.']
      : ['Hold the trigger, aim at the ground, release to go there.', 'Left stick walks, right stick turns.', 'A or X changes day and dusk. B or Y opens this menu.', 'Hands work too: pinch to go, pinch at the sky for the menu.']).forEach((t, i) => c.fillText(t, 64, 1012 + i * 80));
    tex.needsUpdate = true;
  }
  document.fonts?.load('500 54px Jost').then(paintMenu, paintMenu); paintMenu();
  function openMenu() {
    v.copy(headDir).setY(0); if (v.lengthSq() < 1e-4) v.set(0, 0, -1); v.normalize();
    menu.position.copy(camWorld).addScaledVector(v, 1.05); menu.position.y -= .12; menu.rotation.set(0, Math.atan2(-v.x, -v.z), 0); menu.visible = true; paintMenu(); menu.updateMatrixWorld();
  }
  const camWorld = new THREE.Vector3();

  // ---------------------------------------------------------------- controllers and hands
  const pads = [0, 1].map((i) => {
    const ray = xr.getController(i), grip = xr.getControllerGrip(i), hand = xr.getHand(i), p = { i, ray, grip, hand, src: null, aim: false, hot: null, hit: new THREE.Vector3(), target: null, was: {} };
    rig.add(ray, grip, hand);
    const body = new THREE.Group(), dark = PLAIN(.13, .125, .12), pale = PLAIN(.80, .77, .70), tip = PLAIN(.94, .54, .24);
    const a = new THREE.Mesh(new THREE.CapsuleGeometry(.017, .075, 6, 14).rotateX(Math.PI / 2 - .25), dark); a.position.set(0, -.004, .03);
    const b = new THREE.Mesh(new THREE.CylinderGeometry(.026, .022, .02, 24), pale); b.position.set(0, .012, -.028);
    const c = new THREE.Mesh(new THREE.CylinderGeometry(.007, .007, .012, 14), dark); c.position.set(0, .026, -.03);
    body.add(a, b, c); body.visible = false; grip.add(body); p.body = body;
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(.0012, .0022, 1, 8, 1, true).rotateX(-Math.PI / 2).translate(0, 0, -.5), new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }));
    beam.material.colorNode = vec4(vec3(1), smoothstep(0, .15, uv().y).mul(.55)); beam.scale.z = .5; beam.visible = false; beam.renderOrder = 8; ray.add(beam); p.beam = beam;
    const jm = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), PLAIN(.26, .24, .22), 25); jm.frustumCulled = false; jm.visible = false; rig.add(jm); p.joints = jm; p.tip = tip;
    ray.addEventListener('connected', (e) => { p.src = e.data; body.visible = !e.data.hand && e.data.targetRayMode === 'tracked-pointer'; hands = pads.some((k) => k?.src?.hand); paintMenu(); });
    ray.addEventListener('disconnected', () => { p.src = null; p.aim = false; body.visible = beam.visible = jm.visible = false; });
    ray.addEventListener('selectstart', () => { if (p.hot) { p.hot.act(); buzz(p, .5, 25); return; } if (setting) { setFloor(p); return; } p.aim = true; });
    ray.addEventListener('selectend', () => { if (!p.aim) return; p.aim = false; if (p.target) { const t = p.target; buzz(p, .35, 20); fade(() => { me.x = t.x; me.z = t.z; me.h = surface(t.x / F, -t.z / F, t.y / F); me.y = me.h * F; place(); }); } else if (p.dirY > SKY) openMenu(); });
    return p;
  });
  // the height of the real floor: what the headset believes can be wrong by tens of centimetres
  const lowest = (p) => {                            // of a controller lying on the floor (its middle is about 3 cm up) or of a hand, in the room
    if (!p.src?.hand) return p.grip.visible ? p.grip.position.y - .03 : NaN;
    const y = Object.values(p.hand.joints ?? {}).filter((j) => j.visible).map((j) => j.position.y - (j.jointRadius ?? .008)); return y.length ? Math.min(...y) : NaN;
  };
  function setFloor(p) {
    const y = lowest(p); if (!(y < headY - .25)) { buzz(p, .2, 200); return; }   // still in the air
    lift = -y; setting = false; menu.visible = false; try { sessionStorage.setItem('floor', lift); } catch { /* private window */ } buzz(p, .8, 120); place(); setTimeout(openMenu, 1500);
  }
  api.floor = { set: setFloor, get lift() { return lift; }, get setting() { return setting; }, ask: (on) => { setting = on; paintMenu(); }, picture: cv };
  const buzz = (p, k, ms) => p.src?.gamepad?.hapticActuators?.[0]?.pulse?.(k, ms);

  // arc of the teleport, then the closest free place to where it lands
  function cast(p) {
    p.ray.getWorldPosition(v); p.ray.getWorldQuaternion(qt); w.set(0, 0, -1).applyQuaternion(qt); p.dirY = w.y; p.target = null; if (w.y > SKY) return;
    const V0 = 7.5, vx = w.x * V0, vz = w.z * V0; let vy = w.y * V0 + 1.2, n = 0; const dt = .035, m = new THREE.Matrix4(), wasIn = me.h > 4;
    for (let i = 0; i < 90; i++) {
      const y0 = v.y; v.x += vx * dt; v.y += vy * dt; v.z += vz * dt; vy -= 9.8 * dt;
      const x = v.x / F, y = -v.z / F, s = surface(x, y, y0 / F);
      if (i % 2 === 0 && n < DOTS) { const k = .006 + .005 * Math.min(4, i * dt * 3); dots.setMatrixAt(n++, m.makeScale(k, k, k).setPosition(v)); }
      const wall = blocked(x, y, v.y / F, wasIn);
      if (wall && !(v.y / F <= s)) break;
      if (v.y / F <= s) {
        for (const r of [0, .15, .3, .5]) for (let a = 0; a < (r ? 8 : 1) && !p.target; a++) { const tx = v.x + Math.cos(a * .785) * r, tz = v.z + Math.sin(a * .785) * r, h = surface(tx / F, -tz / F, s); if (free(tx / F, -tz / F, h)) p.target = { x: tx, z: tz, y: h * F }; }
        break;
      }
    }
    dots.count = n; dots.instanceMatrix.needsUpdate = true; dots.visible = true;
    if (p.target) { spot.position.set(p.target.x, p.target.y + .02, p.target.z); spot.visible = true; }
  }
  const plane = new THREE.Plane(), rayL = new THREE.Ray();
  function hover(p) {                                // button of the menu under the ray
    p.hot = null; if (!menu.visible) return false;
    p.ray.getWorldPosition(rayL.origin); p.ray.getWorldQuaternion(qt); rayL.direction.set(0, 0, -1).applyQuaternion(qt);
    plane.setFromNormalAndCoplanarPoint(v.set(0, 0, 1).applyQuaternion(menu.quaternion), menu.position);
    if (!rayL.intersectPlane(plane, p.hit)) return false;
    const l = menu.worldToLocal(v.copy(p.hit)), x = (l.x / PW + .5) * W, y = (.5 - l.y / PH) * H;
    if (x < 0 || y < 0 || x > W || y > H) return false;
    p.hot = (setting ? cancel : buttons).find((b) => x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h) ?? null;
    return true;
  }

  // ---------------------------------------------------------------- where the visitor stands
  let fading = 0, act = null;
  const fade = (f) => { act = f; fading = 1; };
  const jump = (i) => fade(() => { menu.visible = false; go(i, true); me.y = me.h * F; ry = me.yaw - headYaw(); place(); skip = 30; acc = cnt = calm = 0; hold = 2; });
  const headYaw = () => { v.set(0, 0, -1).applyQuaternion(headQ); if (Math.hypot(v.x, v.z) < .2) v.set(0, 1, 0).applyQuaternion(headQ); return Math.atan2(-v.x, -v.z); };   // in the room
  function place() {                                 // put the rig so that the head is above (me.x, me.z)
    v.copy(head).applyAxisAngle(UP, ry); rig.position.set(me.x - v.x, me.y + lift, me.z - v.z); rig.rotation.y = ry; rig.updateMatrixWorld(true); lastX = me.x; lastZ = me.z;
  }
  api.jump = jump;
  function buttonsOf(p) {
    const g = p.src?.gamepad; if (!g || p.src.hand) return;
    const on = (k) => !!g.buttons[k]?.pressed, edge = (k) => { const n = on(k), r = n && !p.was[k]; p.was[k] = n; return r; };
    if (edge(4)) { setDusk(getDusk() > .5 ? 0 : 1); if (menu.visible) paintMenu(); buzz(p, .3, 15); }
    if (edge(5)) { if (menu.visible) { menu.visible = false; setting = false; } else openMenu(); }
    const dz = (a) => Math.abs(a) < .15 ? 0 : (a - Math.sign(a) * .15) / .85, x = g.axes[2] ?? 0, y = g.axes[3] ?? 0;
    if (p.src.handedness === 'left') { stick.x = dz(x); stick.y = -dz(y); } else if (Math.abs(x) > .7 && !p.turned) { p.turned = true; ry -= Math.sign(x) * Math.PI / 6; place(); } else if (Math.abs(x) < .4) p.turned = false;
  }

  // ---------------------------------------------------------------- 90 images per second: a few pixels fewer first, then thinner leaves and grass and a softer edge of the view
  const LEVELS = [[1, 1, 1, 0], [.95, 1, 1, 0], [.9, 1, 1, .2], [.86, 1, .9, .3], [.82, .9, .8, .4], [.78, .8, .7, .5], [.72, .6, .5, .8], [.66, .45, .3, 1]];   // size of the picture, leaves, grass, foveation
  let acc = 0, cnt = 0, calm = 0, bad = 0, skip = 0, hold = 2, tried = 99, hz = HZ, from = null, wait = 0, vain = 0;
  function level(i) { const [r, l, g, f] = LEVELS[i], [, l0, g0] = LEVELS[api.level]; api.level = i; api.res = r; if (l !== l0 || g !== g0) density(l, g); xr.setFoveation(Math.max(f, api.foveation)); skip = 20; acc = cnt = bad = 0; }
  api.set = level;
  function govern(ms) {
    if (ms > 200) return; if (skip > 0) { skip--; return; }                                  // the hitch of a change says nothing about the load
    acc += ms; cnt++;
    if (cnt < hz * .6) return;
    const fps = 1000 * cnt / acc; api.stats = { fps: +fps.toFixed(1), level: api.level }; acc = cnt = 0; tried++;
    if (api.pin) return;
    // a softer picture that is not faster means that the missing frames come from elsewhere: go back up and leave it alone for a while
    if (from && --wait <= 0) { const f = from; from = null; if (fps < f.fps * 1.025 && f.fps > hz * .88) { level(f.level); vain = 12; return; } }
    if (vain > 0) { vain--; if (fps > hz * .88) return; vain = 0; }
    if (fps < hz * .98) {
      calm = 0; if (fps > hz * .93 && ++bad < 2) return;                                       // a short dip must come back once more to count
      if (tried < 5) hold = Math.min(hold * 2, 48);                                            // the last step up was too much: wait longer before the next one
      tried = 99; from = { fps, level: api.level }; wait = 1; level(Math.min(LEVELS.length - 1, api.level + (fps < hz * .78 ? 2 : 1)));
    } else { bad = 0; if (api.level > 0 && ++calm >= hold) { calm = tried = 0; level(api.level - 1); } }
  }

  let ticks = 0;
  function frame(dt) {
    api.log?.push(performance.now());
    const f = xr.getFrame(), pose = f?.getViewerPose(xr.getReferenceSpace()); if (!pose) return;
    for (const e of pose.views) e.requestViewportScale?.(api.res);
    { const t = xr._xrRenderTarget, c = xr.getCamera().cameras[0]?.viewport; if (t?.multiview && c) t.viewport.set(c.x, t.height - c.y - c.w, c.z, c.w); }   // three.js draws multiview over the whole layer and ignores the smaller size (r186)
    const { position: P, orientation: O } = pose.transform; head.set(P.x, 0, P.z); headY = P.y; headQ.set(O.x, O.y, O.z, O.w);
    if (first) { first = false; lift = 0; try { lift = Number(sessionStorage.getItem('floor')) || 0; } catch { /* private window */ } setting = !lift && P.y > 1.95; ry = me.yaw - headYaw(); me.y = me.h * F; place(); }   // eyes higher than nearly anyone's: the floor of the headset is wrong, ask for the real one
    // steps in the real room
    v.copy(head).applyAxisAngle(UP, ry).add(rig.position); const nx = v.x, nz = v.z;
    if (Math.hypot(nx - lastX, nz - lastZ) > 0) { me.x = lastX = nx; me.z = lastZ = nz; if (free(nx / F, -nz / F, me.h)) me.h = surface(nx / F, -nz / F, me.h); }
    stick.x = stick.y = 0; for (const p of pads) buttonsOf(p);
    me.yaw = ry + headYaw(); walk(dt); light(dt); place();
    camWorld.set(P.x, P.y, P.z).applyAxisAngle(UP, ry).add(rig.position); headDir.set(0, 0, -1).applyQuaternion(headQ).applyAxisAngle(UP, ry);
    uEye.value.copy(camWorld); veilMesh.position.set(P.x, P.y, P.z); if (ticks++ % 15 === 0) thin(camWorld.x, camWorld.y, camWorld.z);
    if (menu.visible && menu.position.distanceTo(camWorld) > 2.5) menu.visible = setting = false;   // left behind
    // pointing
    dots.visible = spot.visible = cursor.visible = glow.visible = false;
    for (const p of pads) {
      if (!p.src) continue;
      const over = hover(p) && !p.aim;
      p.beam.visible = over || (!p.aim && !!p.src.gamepad && !p.src.hand); p.beam.scale.z = over ? p.hit.distanceTo(p.ray.getWorldPosition(w)) : .35;
      if (over) { cursor.position.copy(p.hit); cursor.visible = true; if (p.hot) { const b = p.hot; glow.visible = true; glow.scale.set(b.w / W * PW, b.h / H * PH, 1); glow.position.x = ((b.x + b.w / 2) / W - .5) * PW; glow.position.y = (.5 - (b.y + b.h / 2) / H) * PH; } }
      if (p.aim) cast(p);
      if (p.src.hand) {
        const m = new THREE.Matrix4(); let n = 0;
        for (const j of Object.values(p.hand.joints ?? {})) if (j.visible) { const r = (j.jointRadius ?? .008) * .92; m.makeScale(r, r, r).setPosition(j.position); p.joints.setMatrixAt(n++, m); }
        p.joints.count = n; p.joints.visible = n > 0; p.joints.instanceMatrix.needsUpdate = true;
      }
    }
    // short fade around every jump
    if (fading) { veil.value = Math.min(1, veil.value + dt / .1); if (veil.value >= 1 && act) { const a = act; act = null; a(); fading = 0; } } else veil.value = Math.max(0, veil.value - dt / .16);
    veilMesh.visible = veil.value > 0;
    govern(dt >= .05 ? 50 : dt * 1000);
  }

  // ---------------------------------------------------------------- session
  async function enter() {
    if (api.on) return;
    let s;
    try { s = await navigator.xr.requestSession('immersive-vr', { requiredFeatures: ['local-floor'], optionalFeatures: ['hand-tracking', 'layers'] }); } catch (e) { api.error = String(e); document.getElementById('hint').textContent = 'The headset did not open the VR view. Try again.'; document.getElementById('hint').hidden = false; document.getElementById('hint').style.opacity = 1; return; }
    // as many pixels as the panels have, at 90 images per second
    api.native = globalThis.XRWebGLLayer?.getNativeFramebufferScaleFactor?.(s) ?? 1;
    xr.setFramebufferScaleFactor(api.scale ?? Math.max(SHARP, api.native)); xr.setFoveation(api.foveation);
    s.addEventListener('end', () => { api.on = false; menu.visible = false; dots.visible = spot.visible = cursor.visible = false; veil.value = 0; veilMesh.visible = false; stick.x = stick.y = 0; rig.position.set(0, 0, 0); rig.rotation.set(0, 0, 0); rig.updateMatrixWorld(true); me.pitch = 0; density(1, 1); });
    await xr.setSession(s);
    try { const r = [...(s.supportedFrameRates ?? [])]; if (r.length) { hz = r.includes(HZ) ? HZ : Math.max(...r.filter((x) => x <= HZ)); await s.updateTargetFrameRate(hz); } } catch { /* the headset keeps its own rate */ }
    const l = xr.getBaseLayer(); if (l && 'quality' in l) l.quality = 'text-optimized';   // smoothest edges on a Quest 3; 'graphics-optimized' sharpens and turns straight edges into teeth
    api.samples = xr._xrRenderTarget?.samples;
    api.size = [l?.textureWidth ?? l?.framebufferWidth, l?.textureHeight ?? l?.framebufferHeight, l?.textureArrayLength];
    first = true; calm = 0; hold = 2; tried = 99; level(0); density(1, 1); api.on = true;
    setTimeout(openMenu, 700);
  }
  return api;
}
