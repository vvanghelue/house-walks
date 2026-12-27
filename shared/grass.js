// Grass: blades wrapped around the camera, coloured and hidden by the picture of the ground below them.
import * as THREE from 'three/webgpu';
import { float, vec2, vec3, texture, positionGeometry, instanceIndex, hash, mix, smoothstep, step, sin, cos, mod, time } from 'three/tsl';

// K: kit of the viewer. count blades in a square of size metres; simple: one triangle each.
export function grass({ T, S, dec, scene, lawns, uEye, uWind, heightTex, groundUV, litLod, paintV }, count, size, width, height, simple) {
  const g = new THREE.InstancedBufferGeometry();
  if (simple) { g.setAttribute('position', new THREE.Float32BufferAttribute([-1.1, 0, 0, 1.1, 0, 0, 0, 1, .8], 3)); g.setIndex([0, 1, 2]); }
  else { g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, -.75, .6, .3, .75, .6, .3, 0, 1, 1], 3)); g.setIndex([0, 1, 3, 0, 3, 2, 2, 3, 4]); }
  g.instanceCount = count;
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), i = instanceIndex, r = (k) => hash(i.add(k * 1000003));
  const e = uEye.xz, q = mod(vec2(r(1), r(2)).mul(size).sub(e), vec2(size)).add(e).sub(size / 2), c = groundUV(vec3(q.x, 0, q.y)), alb = dec(texture(T.albedo, c).level(1.5), S('albedo'));
  const green = smoothstep(1.02, 1.35, alb.g.div(alb.r.add(.001))), d = q.sub(e).length();
  const fade = float(1).sub(smoothstep(size * .36, size * .5, d)).mul(step(.02, c.x)).mul(step(c.x, .98)).mul(step(.02, c.y)).mul(step(c.y, .98));
  const h = r(3).mul(.8).add(.45).mul(height).mul(green).mul(fade), a = r(4).mul(6.283), lean = r(5).mul(.65).add(.1).mul(h).add(sin(time.mul(1.7).add(q.x.mul(1.3)).add(q.y)).mul(.08).mul(h).mul(uWind));
  const s = vec2(cos(a), sin(a)), f = vec2(sin(a).negate(), cos(a)), v = positionGeometry, wd = step(.004, h).mul(width);
  m.positionNode = vec3(q.x.add(s.x.mul(v.x).mul(wd)).add(f.x.mul(v.z).mul(lean)), texture(heightTex, c).level(0).r.add(v.y.mul(h)).sub(.004), q.y.add(s.y.mul(v.x).mul(wd)).add(f.y.mul(v.z).mul(lean)));
  const tint = mix(vec3(.42, .5, .36), vec3(1.75, 1.65, 1.35), v.y).mul(r(6).mul(.5).add(.75));
  m.colorNode = paintV(mix(alb, vec3(.10, .185, .028), .45).mul(tint).mul(litLod('ground', c, 0)));
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o); lawns.push({ o, g, n: count });
}
