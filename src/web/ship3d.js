// 3D ship window, used by the live dashboard (with shields) and the ledger (without). Plain WebGL 2, no libraries.
// Models come from /api/ship-model (built by tools/build_ship_models.py). For any other ship the server sends
// the app's own one (tools/make_generic_ship.py). If 3D can't be drawn, the box gets the class "flat".
// Add ?ship=CLASS_NAME to the dashboard's address to preview another ship.
"use strict";

// front: true looks at the ship from the front and fills the picture with it, for the fleet page.
function createShip3D({ box, canvas, tagBox, note, front = false }) {
  const FPS = 30;                       // kept low on purpose: the game needs the graphics card more
  const forced = new URLSearchParams(location.search).get("ship");
  const FACE_NAMES = { 1: ["Shield"], 2: ["Front", "Back"], 4: ["Front", "Back", "Left", "Right"] }; // the game's order
  const FRONT = [2.35, 0.3];            // turn and tilt of the fleet pictures
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

  const SHIP_VS = `#version 300 es
    layout(location=0) in vec3 aDown; layout(location=1) in vec3 aUp; layout(location=2) in vec3 aN; layout(location=3) in vec4 aC;
    uniform mat4 uVP; uniform float uScale, uGear; out vec3 vP, vN, vC; flat out int vKind;
    void main(){ vP = mix(aDown, aUp, uGear) * uScale; vN = aN; vC = aC.rgb; vKind = int(aC.a * 255.0 + 0.5); gl_Position = uVP * vec4(vP, 1.0); }`;
  const SHIP_FS = `#version 300 es
    precision highp float; in vec3 vP, vN, vC; flat in int vKind; uniform vec3 uEye, uLight; uniform vec3 uRim; uniform float uFade, uHurt, uPower; out vec4 o;
    void main(){
      vec3 V = normalize(uEye - vP), N = normalize(vN); if (dot(N, V) < 0.0) N = -N;
      vec3 L = normalize(uLight), H = normalize(L + V);
      vec3 base = pow(vC, vec3(2.2)); base = base * 0.85 + 0.018;          // lifted a little: many hulls are near black
      float sky = 0.5 + 0.5 * N.z;
      vec3 c = base * (mix(vec3(0.10, 0.13, 0.17), vec3(0.34, 0.38, 0.44), sky) + 0.95 * max(dot(N, L), 0.0));
      c += pow(max(dot(N, H), 0.0), 40.0) * 0.12;
      if (vKind == 1) c = vec3(0.02, 0.05, 0.08) + 0.5 * pow(max(dot(N, H), 0.0), 60.0) + vec3(0.10, 0.22, 0.30) * pow(1.0 - max(dot(N, V), 0.0), 2.0);
      if (vKind == 2) c = mix(c, vC * 1.3 + 0.1, uPower);
      c += uRim * pow(1.0 - max(dot(N, V), 0.0), 4.0) * 0.30;
      c = mix(c, vec3(0.75, 0.10, 0.08) * (0.25 + 0.6 * max(dot(N, L), 0.0) + sky * 0.2), 0.45 * uHurt); // overall hull damage; the game doesn't say where
      o = vec4(pow(c / (1.0 + c * 0.35), vec3(1.0 / 2.2)) * uFade, uFade); }`;

  const SHIELD_VS = `#version 300 es
    layout(location=0) in vec3 aDir; layout(location=1) in vec3 aMid; layout(location=2) in vec3 aBar;
    uniform mat4 uVP; uniform vec3 uRad; uniform int uFaces; out vec3 vP, vN, vB; flat out int vFace; flat out float vRnd;
    const float E = 2.4;
    void main(){
      vec3 d = aDir / pow(dot(pow(abs(aDir), vec3(E)), vec3(1.0)), 1.0 / E);
      vP = d * uRad; vN = sign(d) * pow(abs(d), vec3(E - 1.0)) / uRad; vB = aBar;
      vFace = uFaces == 1 ? 0 : uFaces == 2 ? (aMid.y >= 0.0 ? 0 : 1) : abs(aMid.y) >= abs(aMid.x) ? (aMid.y >= 0.0 ? 0 : 1) : (aMid.x < 0.0 ? 2 : 3);
      vRnd = fract(sin(dot(aMid, vec3(127.1, 311.7, 74.7))) * 43758.5453);
      gl_Position = uVP * vec4(vP, 1.0); }`;
  const SHIELD_FS = `#version 300 es
    precision highp float; in vec3 vP, vN, vB; flat in int vFace; flat in float vRnd;
    uniform vec3 uEye; uniform vec3 uCol[4]; uniform float uLevel[4], uHit[4]; uniform float uTime, uFade; out vec4 o;
    void main(){
      float lv = uLevel[vFace], hit = uHit[vFace];
      float facing = abs(dot(normalize(vN), normalize(uEye - vP)));
      float rim = pow(1.0 - facing, 2.0);
      float e = min(vB.x, min(vB.y, vB.z)), w = fwidth(e);
      float line = 1.0 - smoothstep(w * 0.6, w * 1.8, e);
      float on = smoothstep(-0.03, 0.03, lv - vRnd * 0.97 - 0.015);              // panels drop out as the face weakens
      float flick = lv < 0.3 ? 0.7 + 0.3 * sin(uTime * 9.0 + vRnd * 40.0) : 1.0;
      float weak = 1.0 - smoothstep(0.35, 1.0, lv);
      float a = on * flick * (0.010 + 0.34 * rim * rim + 0.05 * weak + line * (0.018 + 0.16 * rim + 0.05 * weak)) + (1.0 - on) * line * 0.03;
      a += hit * (0.06 + 0.22 * line + 0.25 * rim) * (0.3 + 0.7 * vRnd);
      vec3 c = mix(uCol[vFace], vec3(1.0), hit * 0.5);
      o = vec4(c * a * uFade, 0.0); }`;

  let gl = null, ship, shield, mesh = null, raf = 0, lastDraw = 0, t0 = performance.now();
  let wanted = "", loadSeq = 0, veh = null, swapAt = 0;
  let gear = 1, yaw = 0, pitch = 0, dragYaw = 0, dragPitch = 0, drag = null, dragEnd = -1e9;
  const level = [0, 0, 0, 0], target = [0, 0, 0, 0], hit = [0, 0, 0, 0];
  let faces = 0, tags = [];

  function program(vs, fs) {
    const p = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, text); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    const u = {};
    for (let i = 0; i < (gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0); i++) {
      const n = gl.getActiveUniform(p, i).name.replace("[0]", "");
      u[n] = gl.getUniformLocation(p, n);
    }
    return { p, u };
  }

  // a sphere of 1,280 triangular panels
  function shieldMesh() {
    const t = (1 + Math.sqrt(5)) / 2;
    const v = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]];
    const norm = (a) => { const l = Math.hypot(...a); return a.map((x) => x / l); };
    const mid = (a, b) => norm([a[0] + b[0], a[1] + b[1], a[2] + b[2]]);
    let tris = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
      [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]].map((f) => f.map((i) => norm(v[i])));
    for (let k = 0; k < 3; k++) tris = tris.flatMap(([a, b, c]) => { const x = mid(a, b), y = mid(b, c), z = mid(c, a); return [[a, x, z], [x, b, y], [z, y, c], [x, y, z]]; });
    const data = [];
    for (const f of tris) {
      const m = norm([0, 1, 2].map((i) => f[0][i] + f[1][i] + f[2][i]));
      f.forEach((p, i) => data.push(...p, ...m, +(i === 0), +(i === 1), +(i === 2)));
    }
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    for (let i = 0; i < 3; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 36, i * 12); }
    gl.bindVertexArray(null);
    return { vao, n: tris.length * 3 };
  }

  function init() {
    gl = canvas.getContext("webgl2", { antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: "low-power" });
    if (!gl) return false;
    try {
      ship = program(SHIP_VS, SHIP_FS);
      shield = Object.assign(program(SHIELD_VS, SHIELD_FS), shieldMesh());
    } catch (e) { console.error("3D ship view unavailable:", e); gl = null; return false; }
    return true;
  }

  function upload(buf) {
    const dv = new DataView(buf);
    if (dv.getUint32(0, false) !== 0x53485031) throw new Error("not a ship model"); // "SHP1"
    const hl = dv.getUint32(4, true);
    const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl)));
    const at = 8 + hl, STRIDE = 24;
    const vao = gl.createVertexArray(), vb = gl.createBuffer(), ib = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(buf, at, head.verts * STRIDE), gl.STATIC_DRAW);
    [[3, gl.SHORT, 0], [3, gl.SHORT, 8], [3, gl.BYTE, 16], [4, gl.UNSIGNED_BYTE, 20]].forEach(([n, type, off], i) => {
      gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, type, true, STRIDE, off);
    });
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(buf, at + head.verts * STRIDE, head.tris * 12), gl.STATIC_DRAW);
    gl.bindVertexArray(null);

    // the smallest shield of this shape that holds the whole flying ship
    const h = head.half, flat = 0.38 * Math.min(h[0], h[1]);
    const rad = [Math.max(h[0], 0.12), Math.max(h[1], 0.12), Math.max(h[2], flat)];
    const p = new Int16Array(buf, at, head.verts * 12);
    let g = 0;
    for (let i = 0; i < p.length; i += 12) {
      let s = 0;
      for (let k = 0; k < 3; k++) s += Math.pow(Math.abs(p[i + 4 + k] / 32767 * head.scale) / rad[k], 2.4);
      if (s > g) g = s;
    }
    const grow = Math.pow(g, 1 / 2.4) * 1.05;
    let pts = null;
    if (front) {                                                // points on the flying ship, for framing it closely
      pts = [];
      const step = 12 * Math.max(1, Math.floor(head.verts / 3000));
      for (let i = 0; i < p.length; i += step) pts.push([p[i + 4], p[i + 5], p[i + 6]].map((v) => v / 32767 * head.scale));
    }
    return { vao, vb, ib, head, pts, n: head.tris * 3, rad: rad.map((r) => r * grow) };
  }

  function drop(m) { if (m && gl) { gl.deleteVertexArray(m.vao); gl.deleteBuffer(m.vb); gl.deleteBuffer(m.ib); } }

  async function load(cls, name) {
    const seq = ++loadSeq;
    let next = null, text = "";
    try {
      const r = await fetch(`/api/ship-model?cls=${encodeURIComponent(cls)}&name=${encodeURIComponent(name)}`);
      if (r.ok) {
        const buf = await r.arrayBuffer();
        if (seq !== loadSeq) return;
        next = upload(buf);
        if (r.headers.get("X-Ship-Generic")) text = cls === "HL_Demo" ? "" : "Stand-in: no 3D model of this ship";
        else if (r.headers.get("X-Ship-Exact") === "0") text = `Closest model: ${decodeURIComponent(r.headers.get("X-Ship-Name") || "")}`;
      } else throw new Error(`HTTP ${r.status}`);
    } catch (e) {
      console.error("ship model:", e);
      if (seq === loadSeq) setTimeout(() => { if (seq === loadSeq) wanted = ""; }, 5000);   // server restarting: try again
    }
    if (seq !== loadSeq) { drop(next); return; }
    drop(mesh);
    mesh = next;
    note.textContent = text;
    box.classList.toggle("flat", !mesh);
    swapAt = performance.now();
    if (mesh && veh) kick();
  }

  // ---------------------------------------------------------------- telemetry in
  function update(v) {
    veh = v;
    if (!gl) return;
    const cls = forced || v.class_name || v.name || "", name = forced ? "" : v.name || "";
    if (cls + "|" + name !== wanted) { wanted = cls + "|" + name; load(cls, name); }

    const f = (v.shields && v.shields.faces) || [];
    const n = f.length >= 4 ? 4 : f.length >= 2 ? 2 : f.length;
    if (n !== faces) {
      faces = n;
      tagBox.innerHTML = (FACE_NAMES[n] || []).map((t) => `<div class="ship-tag">${t}<b></b></div>`).join("");
      tags = [...tagBox.children];
      for (let i = 0; i < 4; i++) { level[i] = target[i] = clamp(Number(f[i]) || 0); hit[i] = 0; }
    }
    for (let i = 0; i < n; i++) {
      const x = clamp(Number(f[i]) || 0);
      if (x < target[i] - 0.004) hit[i] = Math.min(1, hit[i] + 0.25 + (target[i] - x) * 4);
      target[i] = x;
      tags[i].className = `ship-tag ${x > 0.6 ? "" : x > 0.3 ? "warn" : "bad"}`;
      tags[i].lastChild.textContent = `${Math.round(x * 100)}%`;
    }
    kick();
  }

  // ---------------------------------------------------------------- drawing
  const css = (name) => {
    const h = getComputedStyle(box).getPropertyValue(name).trim();
    return [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  };
  let pal = null;
  const colour = (v) => (v > 0.6 ? pal.accent : v > 0.3 ? pal.warn : pal.bad);

  // points spread over the shield's surface (same shape as in SHIELD_VS), for framing
  const RIM = Array.from({ length: 160 }, (_, i) => {
    const z = 1 - (2 * i + 1) / 160, a = i * 2.39996, s = Math.sqrt(1 - z * z), p = [s * Math.cos(a), s * Math.sin(a), z];
    const l = Math.pow(p.reduce((t, x) => t + Math.pow(Math.abs(x), 2.4), 0), 1 / 2.4);
    return p.map((x) => x / l);
  });

  function camera(aspect) {
    // from behind and above, so left on screen is left on the ship
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const back = [sy * cp, -cy * cp, sp], right = [cy, sy, 0], up = [-sy * sp, cy * sp, cp];
    const r = mesh.rad, dist = 4.5 * Math.max(...r), eye = back.map((x) => x * dist);
    const near = dist * 0.5, far = dist * 1.6, c = (far + near) / (near - far), d = (2 * far * near) / (near - far);
    const row = (ax) => [ax[0], ax[1], ax[2], -(ax[0] * eye[0] + ax[1] * eye[1] + ax[2] * eye[2])];
    const R = row(right), U = row(up), B = row(back), m = new Float32Array(16);
    const dot = (a, p) => a[0] * p[0] + a[1] * p[1] + a[2] * p[2] + a[3];
    // zoom and shift so the shield exactly fills the window from this angle
    let x0 = 9, x1 = -9, y0 = 9, y1 = -9;
    for (const p of mesh.pts || RIM.map((q) => [q[0] * r[0], q[1] * r[1], q[2] * r[2]])) {
      const w = -dot(B, p), x = dot(R, p) / w, y = dot(U, p) / w;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    const room = front ? 1.72 : 1.84, b = Math.min(1.8 * aspect / (x1 - x0), room / (y1 - y0)), a = b / aspect;
    const tx = -a * (x0 + x1) / 2, ty = -b * (y0 + y1) / 2;
    for (let i = 0; i < 4; i++) {
      m[i * 4] = a * R[i] - tx * B[i]; m[i * 4 + 1] = b * U[i] - ty * B[i];
      m[i * 4 + 2] = c * B[i] + (i === 3 ? d : 0); m[i * 4 + 3] = -B[i];
    }
    return { m, eye };
  }

  function placeTags(vp, w, h) {
    const r = mesh.rad, at = faces === 4 ? [[0, r[1], 0], [0, -r[1], 0], [-r[0], 0, 0], [r[0], 0, 0]] : faces === 2 ? [[0, r[1], 0], [0, -r[1], 0]] : [[0, -r[1], 0]];
    const spots = tags.map((el, i) => {
      const p = at[i].map((v) => v * 1.12), q = [0, 1, 3].map((k) => vp[k] * p[0] + vp[4 + k] * p[1] + vp[8 + k] * p[2] + vp[12 + k]);
      const tw = el.offsetWidth, th = el.offsetHeight;
      return { el, tw, th, x: clamp((q[0] / q[2] * 0.5 + 0.5) * w - tw / 2, 0, w - tw), y: clamp((0.5 - q[1] / q[2] * 0.5) * h - th / 2, 0, h - th) };
    });
    for (const s of spots) s.el.style.transform = `translate(${s.x.toFixed(1)}px,${s.y.toFixed(1)}px)`;
  }

  function kick() { if (!raf && mesh && gl) raf = requestAnimationFrame(frame); }

  // one still picture of a ship, as a Blob, or null when it has no model
  async function picture(cls, name, W, H) {
    if (!gl) return null;
    await load(cls, name);
    if (!mesh) return null;
    canvas.width = W; canvas.height = H;
    pal = pal || { accent: css("--accent"), warn: css("--warn"), bad: css("--bad") };
    veh = {}; gear = 1; yaw = FRONT[0]; pitch = FRONT[1];
    paint(W, H, 1, 0);
    return new Promise((done) => canvas.toBlob(done, "image/webp", 0.9));
  }

  function frame(now) {
    raf = 0;
    if (!mesh || !gl || gl.isContextLost()) return;
    if (!canvas.clientWidth || document.hidden) return;         // hidden: update() starts it again
    raf = requestAnimationFrame(frame);
    if (now - lastDraw < 1000 / FPS - 2) return;
    const dt = Math.min(0.1, (now - lastDraw) / 1000);
    lastDraw = now;
    pal = pal || { accent: css("--accent"), warn: css("--warn"), bad: css("--bad") };

    const st = String((veh.flight && veh.flight.state && veh.flight.state.gear) || "");
    const gearUp = st.endsWith("DEPLOYED") || st.endsWith("DEPLOYING") ? 0 : 1;
    gear += clamp(gearUp - gear, -dt / 2, dt / 2);              // two seconds to travel
    for (let i = 0; i < 4; i++) { level[i] += (target[i] - level[i]) * Math.min(1, dt * 8); hit[i] *= Math.exp(-dt * 3.5); }
    if (!drag && now - dragEnd > 6000) { dragYaw *= Math.exp(-dt * 1.5); dragPitch *= Math.exp(-dt * 1.5); }
    const t = (now - t0) / 1000;
    yaw = (front ? FRONT[0] : -0.7) + 0.35 * Math.sin(t * 0.28) + dragYaw;             // three-quarter view, swaying gently
    pitch = clamp((front ? FRONT[1] : 0.55) + 0.06 * Math.sin(t * 0.19) + dragPitch, -1.5, 1.5);

    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const cw = canvas.clientWidth, ch = canvas.clientHeight, W = Math.round(cw * dpr), H = Math.round(ch * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    const cam = paint(W, H, clamp((now - swapAt) / 500), t);
    if (faces) placeTags(cam.m, cw, ch);
  }

  function paint(W, H, fade, t) {
    const cam = camera(W / H);
    const health = veh.health === undefined ? 1 : clamp(Number(veh.health));
    gl.viewport(0, 0, W, H);
    gl.clearColor(0, 0, 0, 0);
    gl.depthMask(true);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.useProgram(ship.p);
    gl.uniformMatrix4fv(ship.u.uVP, false, cam.m);
    gl.uniform1f(ship.u.uScale, mesh.head.scale);
    gl.uniform1f(ship.u.uGear, gear * gear * (3 - 2 * gear));
    gl.uniform3fv(ship.u.uEye, cam.eye);
    gl.uniform3fv(ship.u.uLight, front ? [0.55, 0.6, 0.8] : [-0.45, -0.35, 0.85]);
    gl.uniform3fv(ship.u.uRim, health > 0.6 ? pal.accent : health > 0.3 ? pal.warn : pal.bad);
    gl.uniform1f(ship.u.uFade, fade);
    gl.uniform1f(ship.u.uHurt, 1 - health);
    gl.uniform1f(ship.u.uPower, !veh.power || veh.power.powerplants ? 1 : 0.1);
    gl.bindVertexArray(mesh.vao);
    gl.drawElements(gl.TRIANGLES, mesh.n, gl.UNSIGNED_INT, 0);

    if (faces) {
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE);                             // light adds up, so panel order doesn't matter
      gl.depthMask(false);
      gl.useProgram(shield.p);
      gl.uniformMatrix4fv(shield.u.uVP, false, cam.m);
      gl.uniform3fv(shield.u.uRad, mesh.rad);
      gl.uniform1i(shield.u.uFaces, faces);
      gl.uniform3fv(shield.u.uEye, cam.eye);
      gl.uniform3fv(shield.u.uCol, level.flatMap((v) => colour(v)));
      gl.uniform1fv(shield.u.uLevel, level);
      gl.uniform1fv(shield.u.uHit, hit);
      gl.uniform1f(shield.u.uTime, t % 1000);
      gl.uniform1f(shield.u.uFade, fade);
      gl.bindVertexArray(shield.vao);
      gl.drawArrays(gl.TRIANGLES, 0, shield.n);
    }
    gl.bindVertexArray(null);
    return cam;
  }

  // drag to look around; it drifts back after a few seconds
  canvas.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return;
    dragYaw -= (e.clientX - drag[0]) * 0.008; dragPitch += (e.clientY - drag[1]) * 0.008;
    drag = [e.clientX, e.clientY];
  });
  for (const ev of ["pointerup", "pointercancel"]) canvas.addEventListener(ev, () => { drag = null; dragEnd = performance.now(); dragYaw = Math.atan2(Math.sin(dragYaw), Math.cos(dragYaw)); });
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); mesh = null; wanted = ""; loadSeq++; box.classList.add("flat"); });
  canvas.addEventListener("webglcontextrestored", () => { init(); });

  init();
  return { update, picture };
}
