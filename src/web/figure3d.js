// The body figure for when you're on foot: your real armor where this PC has models of it (tools/build_armor_models.py), and otherwise the
// app's own figure and plain armor (tools/make_generic_figure.py). Injured parts glow. Plain WebGL 2, no libraries.
"use strict";

function createFigure3D({ box, canvas, note }) {
  const FPS = 30;
  const VS = `#version 300 es
    layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in uvec4 aM; layout(location=3) in vec4 aT;
    uniform mat4 uVP; uniform float uReach; out vec3 vP, vN; out vec4 vT; flat out uvec4 vM;
    void main(){ vP = aP * uReach; vN = aN; vT = aT; vM = aM; gl_Position = uVP * vec4(vP, 1.0); }`;
  const FS = `#version 300 es
    precision highp float; precision highp sampler2DArray; in vec3 vP, vN; in vec4 vT; flat in uvec4 vM;
    uniform sampler2DArray uColour, uSurface; uniform vec3 uEye, uRim; uniform vec4 uHurt[7]; uniform float uFade, uPulse, uGlass; out vec4 o;
    void main(){
      vec3 V = normalize(uEye - vP), N = normalize(vN), at = vec3(vT.xy, float(vM.x)); if (dot(N, V) < 0.0) N = -N;
      vec4 tone = texture(uColour, at); vec3 surf = texture(uSurface, at).xyz;
      vec3 px = dFdx(vP), py = dFdy(vP); vec2 tx = dFdx(vT.xy), ty = dFdy(vT.xy);
      vec3 T = px * ty.y - py * tx.y, B = py * tx.x - px * ty.x; float big = max(dot(T, T), dot(B, B));
      vec2 b = surf.xy * 2.0 - 1.0;
      if (big > 0.0) N = normalize(N + (T * b.x + B * b.y) * inversesqrt(big));
      vec3 L = normalize(vec3(0.55, 0.75, 0.75)), L2 = normalize(vec3(-0.8, 0.25, 0.3)), H = normalize(L + V);
      vec3 base = pow(tone.rgb, vec3(2.2)) * 1.05 + 0.012; float sky = 0.5 + 0.5 * N.z, metal = smoothstep(0.47, 0.53, surf.z), gloss = clamp(mix(surf.z / 0.45, (surf.z - 0.55) / 0.45, metal), 0.0, 1.0);
      if (vM.w > 0u) {                                                      // a printed pattern or logo
        vec3 where = vec3(vT.zw, float(vM.w)); float ink = texture(uSurface, where).r;
        base = mix(base, pow(texture(uColour, where).rgb, vec3(2.2)), ink); metal *= 1.0 - ink;
      }
      vec3 c = base * (mix(vec3(0.16, 0.19, 0.24), vec3(0.50, 0.55, 0.62), sky) + 1.25 * max(dot(N, L), 0.0) + vec3(0.25, 0.32, 0.40) * max(dot(N, L2), 0.0));
      c += 0.05 * pow(max(dot(N, H), 0.0), mix(8.0, 60.0, gloss)) * gloss * 4.0;
      vec3 R = reflect(-V, N); float soft = mix(0.6, 0.18, gloss);          // metal mirrors a studio: a lit ceiling, a bright side panel, a dark floor
      float room = 0.16 + 0.55 * smoothstep(0.1 - soft, 0.5 + soft, R.z) + 0.9 * smoothstep(0.80 - soft, 0.95, dot(R, L)) + 0.35 * smoothstep(0.7 - soft, 1.0, dot(R, L2));
      c = mix(c, base * (room + 0.35 * max(dot(N, L), 0.0)), metal);
      float edge = pow(1.0 - max(dot(N, V), 0.0), 3.0), a = 1.0;
      if (vM.z == 1u) { c = vec3(0.015, 0.035, 0.055) + 0.9 * pow(max(dot(N, H), 0.0), 70.0) + vec3(0.12, 0.28, 0.38) * edge; a = 0.82; }
      if ((vM.z == 1u) != (uGlass > 0.5)) discard;
      if (vM.z == 2u) c = tone.rgb * 1.4 + 0.05;
      c += uRim * edge * 0.10;
      vec4 h = uHurt[vM.y];
      if (h.a > 0.0) c = mix(c, h.rgb * (0.25 + 0.75 * max(dot(N, L), 0.0) + 0.35 * sky + 0.9 * edge), h.a * (0.52 + 0.14 * uPulse));
      o = vec4(pow(c / (1.0 + c * 0.35), vec3(1.0 / 2.2)) * a * uFade, a * uFade); }`;
  const REGION = { head: 1, torso: 2, "left arm": 3, "right arm": 4, "left leg": 5, "right leg": 6 };
  const LEVEL = { minor: [0.95, 0.75, 0.10], moderate: [1.0, 0.42, 0.05], severe: [1.0, 0.08, 0.06] };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const gl = canvas.getContext("webgl2", { antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: "low-power" });
  let prog = null, u = {}, draw = [], raf = 0, last = 0, t0 = performance.now(), swapAt = 0, wanted = "", seq = 0, dragYaw = 0, dragPitch = 0, drag = null, dragEnd = -1e9;
  const store = new Map(), hurt = new Float32Array(28);
  if (gl) try {
    prog = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) {
      const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(prog, s);
    }
    gl.linkProgram(prog);
    for (const n of ["uVP", "uReach", "uColour", "uSurface", "uEye", "uRim", "uHurt", "uFade", "uPulse", "uGlass"]) u[n] = gl.getUniformLocation(prog, n);
  } catch (e) { console.error("figure unavailable:", e); prog = null; }

  async function squares(bytes, size, layers) {
    const t = gl.createTexture(), pic = await createImageBitmap(new Blob([bytes], { type: "image/jpeg" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
    const flat = new OffscreenCanvas(size, size * layers).getContext("2d", { willReadFrequently: true });
    flat.drawImage(pic, 0, 0); pic.close();
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.log2(size) + 1, gl.RGBA8, size, size, layers);
    for (let i = 0; i < layers; i++) gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, flat.getImageData(0, i * size, size, size).data);
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    return t;
  }
  function plain(rows) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.RGBA8, 1, 1, rows.length);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, 0, 1, 1, rows.length, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(rows.flatMap((c) => [...c, 255])));
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    return t;
  }
  async function read(url) {
    const r = await fetch(url);
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const buf = await r.arrayBuffer(), dv = new DataView(buf);
    if (dv.getUint32(0, false) !== 0x41524d31) throw new Error("not a figure model"); // "ARM1"
    const hl = dv.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl)));
    let at = 8 + hl;
    const take = (n) => { const a = new Uint8Array(buf, at, n); at += n; return a; };
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, take(head.verts * 32), gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, take(head.tris * 12), gl.STATIC_DRAW);
    for (let i = 0; i < 4; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.SHORT, true, 32, 0); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 32, 8);
    gl.vertexAttribIPointer(2, 4, gl.UNSIGNED_BYTE, 32, 12); gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 32, 16);
    gl.bindVertexArray(null);
    const colour = head.colours ? plain(head.colours) : await squares(take(head.pics[0]), head.tile, head.layers);
    const surface = head.colours ? plain(head.colours.map((_, i) => [128, 128, i === 3 ? 200 : 60])) : await squares(take(head.pics[1]), head.tile, head.layers);
    return { vao, head, colour, surface, n: head.tris * 3 };
  }
  const model = (url) => {
    if (!store.has(url)) store.set(url, read(url).catch((e) => { store.delete(url); throw e; }));
    return store.get(url);
  };

  // worn: [{slot, weight, code}]
  async function dress(worn) {
    const mine = ++seq;
    try {
      const own = await model("/generic-figure.bin"), got = await Promise.all(worn.map((w) => (w.code ? model(`/api/armor-model?code=${encodeURIComponent(w.code)}`) : null)));
      if (mine !== seq) return;
      const list = [], plainPart = (n) => { const p = own.head.parts[n]; if (p) list.push({ m: own, first: p[0], n: p[1] }); };
      const has = (slot) => worn.some((w) => w.slot === slot);
      if (!has("undersuit")) plainPart("body");
      if (!has("helmet")) plainPart("head");
      const standIn = [];
      worn.forEach((w, i) => {
        if (got[i]) { list.push({ m: got[i], first: 0, n: got[i].n }); return; }
        plainPart(w.slot === "undersuit" ? "suit" : `${w.slot}-${w.weight || "medium"}`);
        if (w.code) standIn.push(w.slot);
      });
      if (!draw.length) swapAt = performance.now();
      draw = list;
      note.textContent = standIn.length ? `Plain stand-in for: ${standIn.join(", ")}` : "";
      box.classList.remove("flat");
      kick();
    } catch (e) {
      console.error("figure:", e);
      setTimeout(() => { if (mine === seq) wanted = ""; }, 5000);           // server restarting: try again
    }
  }

  function update({ worn, hurt: list }) {
    if (!prog) { box.classList.add("flat"); return; }
    const key = JSON.stringify(worn);
    if (key !== wanted) { wanted = key; dress(worn); }
    hurt.fill(0);
    for (const h of list) { const r = REGION[h.part]; if (r) hurt.set([...(LEVEL[h.level] || LEVEL.minor), h.maybe ? 0.45 : 1], r * 4); }
    kick();
  }
  function kick() { if (!raf && draw.length && prog) raf = requestAnimationFrame(frame); }

  function frame(now) {
    raf = 0;
    if (gl.isContextLost() || !canvas.clientWidth || document.hidden) return;                // hidden: update() starts it again
    raf = requestAnimationFrame(frame);
    if (now - last < 1000 / FPS - 2) return;
    const dt = Math.min(0.1, (now - last) / 1000), t = (now - t0) / 1000;
    last = now;
    if (!drag && now - dragEnd > 6000) { dragYaw *= Math.exp(-dt * 1.5); dragPitch *= Math.exp(-dt * 1.5); }
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = Math.round(canvas.clientWidth * dpr), H = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    // the camera circles the chest and always fits the whole figure
    const yaw = 0.35 + 0.45 * Math.sin(t * 0.3) + dragYaw, pitch = clamp(0.06 + dragPitch, -1.2, 1.3);
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), mid = [0, 0, 0.935], dist = 5;
    const back = [sy * cp, cy * cp, sp], right = [-cy, sy, 0], up = [-sy * sp, -cy * sp, cp], eye = back.map((x, i) => mid[i] + x * dist);
    const zoom = Math.min(dist / 1.02, (dist / 0.62) * (W / H)), near = 2, far = 8, c = (far + near) / (near - far), d = (2 * far * near) / (near - far);
    const row = (a) => [a[0], a[1], a[2], -(a[0] * eye[0] + a[1] * eye[1] + a[2] * eye[2])], R = row(right), U = row(up), B = row(back), m = new Float32Array(16);
    for (let i = 0; i < 4; i++) { m[i * 4] = zoom * H / W * R[i]; m[i * 4 + 1] = zoom * U[i]; m[i * 4 + 2] = c * B[i] + (i === 3 ? d : 0); m[i * 4 + 3] = -B[i]; }
    const hex = getComputedStyle(box).getPropertyValue("--accent").trim();
    gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
    gl.useProgram(prog);
    gl.uniformMatrix4fv(u.uVP, false, m); gl.uniform3fv(u.uEye, eye); gl.uniform3fv(u.uRim, [1, 3, 5].map((i) => (parseInt(hex.slice(i, i + 2), 16) || 0) / 255));
    gl.uniform4fv(u.uHurt, hurt); gl.uniform1f(u.uFade, clamp((now - swapAt) / 500, 0, 1)); gl.uniform1f(u.uPulse, Math.sin(t * 4));
    gl.uniform1i(u.uColour, 0); gl.uniform1i(u.uSurface, 1);
    for (const glass of [0, 1]) {
      gl.uniform1f(u.uGlass, glass);
      if (glass) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); } else gl.disable(gl.BLEND);
      for (const p of draw) {
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, p.m.colour); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D_ARRAY, p.m.surface);
        gl.uniform1f(u.uReach, p.m.head.reach); gl.bindVertexArray(p.m.vao);
        gl.drawElements(gl.TRIANGLES, p.n, gl.UNSIGNED_INT, p.first * 4);
      }
    }
    gl.bindVertexArray(null);
  }

  canvas.addEventListener("pointerdown", (e) => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return;
    dragYaw += (e.clientX - drag[0]) * 0.01; dragPitch += (e.clientY - drag[1]) * 0.008; drag = [e.clientX, e.clientY];
  });
  for (const ev of ["pointerup", "pointercancel"]) canvas.addEventListener(ev, () => { drag = null; dragEnd = performance.now(); dragYaw = Math.atan2(Math.sin(dragYaw), Math.cos(dragYaw)); });
  return { update };
}
