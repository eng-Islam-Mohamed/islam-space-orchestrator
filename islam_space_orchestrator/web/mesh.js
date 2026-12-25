"use strict";
/* Agent mesh: a live canvas of the agents at work and the messages they pass between them.
   Everything is drawn from state.run on each frame. The canvas element persists across renders. */

const MESH_AGENTS = [
  {id:"review", name:"AUDITOR", verb:"AUDITING", side:0, icon:"search"},
  {id:"security", name:"SENTINEL", verb:"HUNTING", side:0, icon:"shield"},
  {id:"performance", name:"PROFILER", verb:"PROBING", side:0, icon:"pulse"},
  {id:"architecture", name:"ARCHITECT", verb:"MAPPING", side:0, icon:"layers"},
  {id:"repair", name:"FIXER", verb:"FORGING", side:1, icon:"bolt"},
  {id:"tests", name:"TESTER", verb:"TESTING", side:1, icon:"test"},
  {id:"judge", name:"JUDGE", verb:"JUDGING", side:1, icon:"check"},
];
const MESH_NAMES = Object.fromEntries([...MESH_AGENTS.map(a => [a.id, a.name]), ["core", "ORCHESTRATOR"]]);
const MESH_NOISE = "▓▒░#%&@$§¥01";
const MESH_RED = "#ff2a3d", MESH_EMBER = "#ff7a45", MESH_BONE = "#efe6d8", MESH_GOLD = "#ffcd62", MESH_ASH = "#5e2c34";
const mesh = {root:null, canvas:null, ctx:null, loop:false, runId:null, seen:0, packets:[], log:[], icons:{},
  w:0, h:0, gaze:{x:0, y:0}, pointer:null, blinkAt:0, embers:[], veins:[], started:performance.now()};
const meshCalm = matchMedia("(prefers-reduced-motion: reduce)");

function meshEnabled() {
  try { return localStorage.getItem("islam-mesh") !== "off"; } catch { return true; }
}

function meshSection(run) {
  const on = meshEnabled();
  return `<section class="panel mesh-panel" aria-label="Agent mesh">
    ${panelHead("Agent mesh", "The agents at work and the messages they pass", button("toggle-mesh", on ? "Hide" : "Show", "orbit", "quiet", `aria-pressed="${on}"`))}
    ${on ? '<div id="mesh-slot"></div>' : ""}</section>`;
}

function meshToggle() {
  try { localStorage.setItem("islam-mesh", meshEnabled() ? "off" : "on"); } catch {}
  render();
}

function meshIcon(key) {
  if (mesh.icons[key]) return mesh.icons[key];
  const parts = [];
  for (const [, tag, attrs] of (drawings[key] || "").matchAll(/<(path|circle|rect)([^>]*)\/>/g)) {
    const value = name => Number((attrs.match(new RegExp(`\\b${name}="([^"]+)"`)) || [])[1] || 0);
    const shape = new Path2D();
    if (tag === "path") shape.addPath(new Path2D(attrs.match(/\bd="([^"]+)"/)[1]));
    else if (tag === "circle") shape.arc(value("cx"), value("cy"), value("r"), 0, Math.PI * 2);
    else shape.rect(value("x"), value("y"), value("width"), value("height"));
    parts.push(shape);
  }
  return (mesh.icons[key] = parts);
}

function meshStatus(run, id) {
  if (!run) return "pending";
  if (id === "tests" || id === "judge") return run.nodes?.[id] || (run.finished ? "skipped" : "pending");
  return run.stages?.[id] || run.nodes?.[id] || "pending";
}

/* Messages the agents passed: who spoke to whom, and what. Mirrors mesh_art.transmissions. */
function meshMessages(events) {
  const out = [];
  for (const event of events) {
    const {stage, status, message} = event;
    const text = String(message);
    const at = Date.parse(event.at) || Date.now();
    const batch = text.match(/batch (\d+)\/(\d+)/i);
    const reviewer = ["review", "security", "performance", "architecture"].includes(stage);
    if (MESH_NAMES[stage] && status === "running" && batch) out.push({at, from:"core", to:stage, label:`batch ${batch[1]}/${batch[2]}`, kind:"request"});
    else if (reviewer && status === "completed" && !/^(Read \d+|\d+ source files|Reviewed the)/.test(text)) {
      const cite = text.match(/([\p{L}\p{N}_./\[\]-]+\.[a-z]\w{0,9}):(\d+)/iu);
      const label = cite ? `${cite[1].split("/").pop()}:${cite[2]} ${text.slice(cite.index + cite[0].length).replace(/^[\s`*:—-]+/, "").slice(0, 60)}`
        : /no verified/i.test(text.slice(0, 80)) ? "clear · no verified issues" : text.slice(0, 64);
      out.push({at, from:stage, to:"repair", label:label.replace(/\s+/g, " "), kind:"finding"});
    }
    else if (stage === "repair" && status === "completed" && text.startsWith("Prepared")) out.push({at, from:"repair", to:"tests", label:text.replace("Prepared ", "").replace("proposed ", ""), kind:"handoff"});
    else if (stage === "verify" && ["completed", "failed", "blocked"].includes(status) && text.includes("passed")) out.push({at, from:"tests", to:"judge", label:text.split(".")[0], kind:"handoff"});
    else if (stage === "judge" && ["completed", "blocked"].includes(status)) out.push({at, from:"judge", to:"core", label:"verdict · " + text.replace(/\W*REMAINING\W*:[^]*$/, "").replace(/\s+/g, " ").slice(0, 60), kind:"verdict"});
  }
  return out;
}

function meshMount() {
  const slot = get("#mesh-slot");
  if (!slot) return;
  if (!mesh.root) {
    mesh.root = document.createElement("div");
    mesh.root.className = "mesh-stage";
    mesh.canvas = document.createElement("canvas");
    mesh.canvas.setAttribute("role", "img");
    mesh.root.append(mesh.canvas);
    mesh.ctx = mesh.canvas.getContext("2d");
    new ResizeObserver(meshResize).observe(mesh.root);
    mesh.canvas.addEventListener("pointermove", e => {
      const box = mesh.canvas.getBoundingClientRect();
      mesh.pointer = {x:e.clientX - box.left, y:e.clientY - box.top};
    });
    mesh.canvas.addEventListener("pointerleave", () => { mesh.pointer = null; });
  }
  slot.replaceWith(mesh.root);
  meshResize();
  if (!mesh.loop) { mesh.loop = true; requestAnimationFrame(meshFrame); }
}

function meshResize() {
  const box = mesh.root.getBoundingClientRect();
  if (!box.width) return;
  const ratio = Math.min(2, window.devicePixelRatio || 1);
  mesh.w = box.width; mesh.h = box.height;
  mesh.canvas.width = Math.round(box.width * ratio);
  mesh.canvas.height = Math.round(box.height * ratio);
  mesh.ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  mesh.embers = Array.from({length: Math.round(box.width / 9)}, () => ({x:Math.random() * box.width, y:Math.random() * box.height,
    v:.15 + Math.random() * .55, r:.4 + Math.random() * 1.4, p:Math.random() * 6}));
}

function meshSync(run, now) {
  const events = run?.events || [];
  if (run?.id !== mesh.runId) {
    mesh.runId = run?.id;
    mesh.packets = [];
    mesh.log = meshMessages(events).slice(-4).reverse().map(m => ({...m, shown:now - 9999}));
    mesh.seen = events.length;
    return;
  }
  if (events.length <= mesh.seen) return;
  const fresh = meshMessages(events.slice(mesh.seen));
  mesh.seen = events.length;
  for (const message of fresh) {
    mesh.packets.push({...message, born:now});
    mesh.log.unshift({...message, shown:now});
  }
  mesh.log = mesh.log.slice(0, 4);
}

/* Layout in CSS pixels. Reviewers on the left, builders on the right, the eye between them. */
function meshLayout() {
  const {w, h} = mesh;
  const small = w < 760;
  const eye = {x:w / 2, y:h * (small ? .42 : .45), r:Math.min(w * (small ? .13 : .085), h * .15)};
  const lx = small ? 52 : Math.max(110, w * .13), rx = w - lx;
  const top = h * .14, bottom = h - 150;
  // Four agents share the height. Each needs room for its ring above and two lines of text below.
  const hex = small ? 22 : Math.max(22, Math.min(31, ((bottom - top) / 3 - 58) / 2));
  const nodes = {};
  MESH_AGENTS.forEach(agent => {
    const list = MESH_AGENTS.filter(a => a.side === agent.side);
    const index = list.indexOf(agent);
    const y = list.length === 1 ? (top + bottom) / 2 : top + (bottom - top) * index / (list.length - 1);
    nodes[agent.id] = {x:agent.side ? rx : lx, y, r:hex};
  });
  const edges = {};
  const curve = (a, b) => {
    const mid = (a.x + b.x) / 2;
    return [a, {x:mid, y:a.y}, {x:mid, y:b.y}, b];
  };
  const ports = [-.55, -.2, .2, .55];
  MESH_AGENTS.filter(a => !a.side).forEach((agent, i) => {
    const n = nodes[agent.id];
    edges[agent.id + ">core"] = curve({x:n.x + hex + 8, y:n.y}, {x:eye.x - eye.r * 1.35, y:eye.y + eye.r * ports[i]});
  });
  const repair = nodes.repair, tests = nodes.tests, judge = nodes.judge;
  edges["core>repair"] = curve({x:eye.x + eye.r * 1.35, y:eye.y - eye.r * .4}, {x:repair.x - hex - 8, y:repair.y});
  edges["judge>core"] = curve({x:judge.x - hex - 8, y:judge.y}, {x:eye.x + eye.r * 1.35, y:eye.y + eye.r * .4});
  const drop = (a, b) => [{x:a.x, y:a.y + hex + 26}, {x:a.x + 14, y:(a.y + b.y) / 2}, {x:b.x + 14, y:(a.y + b.y) / 2}, {x:b.x, y:b.y - hex - 6}];
  edges["repair>tests"] = drop(repair, tests);
  edges["tests>judge"] = drop(tests, judge);
  return {eye, nodes, edges, small, hex};
}

function meshBezier(points, t) {
  const [a, b, c, d] = points, u = 1 - t;
  return {x:u * u * u * a.x + 3 * u * u * t * b.x + 3 * u * t * t * c.x + t * t * t * d.x,
          y:u * u * u * a.y + 3 * u * u * t * b.y + 3 * u * t * t * c.y + t * t * t * d.y};
}

function meshRoute(layout, from, to) {
  const e = layout.edges;
  if (to === "repair" && e[from + ">core"]) return [e[from + ">core"], e["core>repair"]];
  if (e[from + ">" + to]) return [e[from + ">" + to]];
  if (e[to + ">" + from]) return [e[to + ">" + from].slice().reverse()];
  return [];
}

function meshAlong(paths, t) {
  if (!paths.length) return null;
  const scaled = Math.min(.9999, Math.max(0, t)) * paths.length;
  return meshBezier(paths[Math.floor(scaled)], scaled % 1);
}

function meshFrame(stamp) {
  if (!mesh.root?.isConnected) { mesh.loop = false; return; }
  if (!document.hidden) meshDraw(stamp);
  if (meshCalm.matches) setTimeout(() => requestAnimationFrame(meshFrame), 1000);
  else requestAnimationFrame(meshFrame);
}

function meshDraw(stamp) {
  const {ctx, w, h} = mesh;
  if (!w) return;
  const run = state.run;
  const now = Date.now();
  const t = (stamp - mesh.started) / 1000;
  const live = active(run);
  meshSync(run, now);
  const layout = meshLayout();
  const status = Object.fromEntries(MESH_AGENTS.map(a => [a.id, meshStatus(run, a.id)]));
  const working = MESH_AGENTS.filter(a => status[a.id] === "running");

  // Void, a breathing red core light, a receding grid floor and rising embers.
  ctx.fillStyle = "#050307";
  ctx.fillRect(0, 0, w, h);
  const breath = live ? .55 + .45 * Math.sin(t * 2.1) : .35;
  const glow = ctx.createRadialGradient(layout.eye.x, layout.eye.y, 0, layout.eye.x, layout.eye.y, Math.max(w, h) * .6);
  glow.addColorStop(0, `rgba(150,8,24,${.30 * breath + .08})`);
  glow.addColorStop(.45, "rgba(60,4,12,.18)");
  glow.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, w, h);
  meshFloor(ctx, w, h, t, live);
  for (const ember of mesh.embers) {
    ember.y -= ember.v * (live ? 1 : .35);
    ember.x += Math.sin(t + ember.p) * .2;
    if (ember.y < -4) { ember.y = h + 4; ember.x = Math.random() * w; }
    ctx.fillStyle = `rgba(255,${80 + Math.round(60 * Math.sin(t * 3 + ember.p))},60,${.12 + .25 * Math.abs(Math.sin(t * 2 + ember.p))})`;
    ctx.beginPath(); ctx.arc(ember.x, ember.y, ember.r, 0, Math.PI * 2); ctx.fill();
  }
  meshSigils(ctx, layout.eye, t, live);

  // Wires. A wire to a working agent carries a current and, now and then, lightning.
  for (const [key, points] of Object.entries(layout.edges)) {
    const [a, b] = key.split(">");
    const hot = status[a] === "running" || status[b] === "running";
    ctx.save();
    ctx.lineWidth = hot ? 1.8 : 1.1;
    ctx.strokeStyle = hot ? "rgba(255,42,61,.35)" : "rgba(110,22,34,.45)";
    meshPath(ctx, points);
    ctx.stroke();
    if (hot) {
      ctx.setLineDash([10, 16]);
      ctx.lineDashOffset = -t * 70;
      ctx.strokeStyle = MESH_RED;
      ctx.shadowColor = MESH_RED;
      ctx.shadowBlur = 14;
      ctx.lineWidth = 2.2;
      meshPath(ctx, points);
      ctx.stroke();
      if (Math.random() < .035) meshLightning(ctx, points);
    }
    ctx.restore();
  }

  // While an agent thinks, requests leave the core and answers come back.
  for (const agent of working) {
    const paths = meshRoute(layout, "core", agent.id);
    for (const [offset, color, size] of [[0, MESH_EMBER, 3.2], [.5, MESH_BONE, 2.4]]) {
      const phase = (t * .42 + offset + agent.id.length * .09) % 1;
      const point = meshAlong(offset ? paths.map(p => p.slice().reverse()).reverse() : paths, phase);
      if (point) meshOrb(ctx, point, color, size);
    }
  }
  // Real messages from the run travel their route with a label.
  mesh.packets = mesh.packets.filter(p => now - p.born < 3200);
  const labels = [];
  for (const packet of mesh.packets) {
    const progress = (now - packet.born) / 2600;
    const paths = meshRoute(layout, packet.from, packet.to);
    const point = meshAlong(paths, progress);
    if (!point || progress > 1) continue;
    for (let k = 6; k > 0; k--) {
      const trail = meshAlong(paths, progress - k * .012);
      if (trail) meshOrb(ctx, trail, MESH_GOLD, 3.6 - k * .45, .12 * (7 - k));
    }
    meshOrb(ctx, point, MESH_GOLD, 5);
    ctx.font = "600 11px ui-monospace, Consolas, monospace";
    ctx.fillStyle = "rgba(255,205,98,.92)";
    const text = packet.label.slice(0, 34), width = ctx.measureText(text).width;
    // Labels stay inside the picture. Messages that travel together are stacked, not written over each other.
    // On the right half they are written before the message, so they do not cover the agent it goes to,
    // unless the eye is there.
    const before = point.x - width - 12, eye = layout.eye;
    const clear = point.x > w * .6 && (before > eye.x + eye.r * 1.35 || Math.abs(point.y - eye.y) > eye.r);
    const x = Math.max(8, Math.min(clear ? before : point.x + 10, w - width - 12));
    let y = point.y - 10;
    while (labels.some(l => Math.abs(l.y - y) < 15 && x < l.x + l.width + 8 && l.x < x + width + 8)) y -= 15;
    labels.push({x, y, width});
    ctx.fillText(text, x, y);
  }

  // The eye follows the agents at work, or the pointer when nothing runs.
  let target = {x:0, y:0};
  if (working.length) {
    const mx = working.reduce((s, a) => s + layout.nodes[a.id].x, 0) / working.length;
    const my = working.reduce((s, a) => s + layout.nodes[a.id].y, 0) / working.length;
    target = {x:mx - layout.eye.x, y:my - layout.eye.y};
  } else if (mesh.pointer) target = {x:mesh.pointer.x - layout.eye.x, y:mesh.pointer.y - layout.eye.y};
  const reach = Math.hypot(target.x, target.y), limit = layout.eye.r * .32;
  const pull = reach ? Math.min(limit, reach * .15) / reach : 0;
  mesh.gaze.x += (target.x * pull - mesh.gaze.x) * .08;
  mesh.gaze.y += (target.y * pull * .45 - mesh.gaze.y) * .08;
  // Blink every few seconds: the lid closes and opens over 220 ms.
  if (!mesh.blinkAt) mesh.blinkAt = now + 2500;
  if (now > mesh.blinkAt + 220) mesh.blinkAt = now + 3500 + Math.random() * 5000;
  const lid = now >= mesh.blinkAt ? Math.sin((now - mesh.blinkAt) / 220 * Math.PI) : 0;
  meshEye(ctx, layout.eye, t, live, 1 - lid, run);

  for (const agent of MESH_AGENTS) meshNode(ctx, layout, agent, status[agent.id], run, t);
  meshHud(ctx, w, h, run, t, now, live);
  if (live && t % 4.3 < .09) meshGlitch(ctx, w, h);
  mesh.canvas.setAttribute("aria-label", "Agent mesh. " + MESH_AGENTS.map(a => `${a.name} ${status[a.id]}`).join(", ") +
    (mesh.log[0] ? `. Latest: ${MESH_NAMES[mesh.log[0].from]} to ${MESH_NAMES[mesh.log[0].to]}: ${mesh.log[0].label}` : ""));
}

function meshPath(ctx, points) {
  const [a, b, c, d] = points;
  ctx.beginPath();
  ctx.moveTo(a.x, a.y);
  ctx.bezierCurveTo(b.x, b.y, c.x, c.y, d.x, d.y);
}

function meshLightning(ctx, points) {
  ctx.save();
  ctx.setLineDash([]);
  ctx.strokeStyle = "#ffe9ec";
  ctx.shadowColor = MESH_RED;
  ctx.shadowBlur = 22;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  for (let i = 0; i <= 22; i++) {
    const p = meshBezier(points, i / 22);
    const jitter = i && i < 22 ? (Math.random() - .5) * 14 : 0;
    i ? ctx.lineTo(p.x + jitter, p.y + jitter) : ctx.moveTo(p.x, p.y);
  }
  ctx.stroke();
  ctx.restore();
}

function meshOrb(ctx, p, color, size, alpha = 1) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.shadowColor = color;
  ctx.shadowBlur = 16;
  ctx.fillStyle = color;
  ctx.beginPath(); ctx.arc(p.x, p.y, Math.max(.5, size), 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function meshFloor(ctx, w, h, t, live) {
  const horizon = h * .62, vx = w / 2;
  ctx.save();
  ctx.strokeStyle = "rgba(120,14,28,.22)";
  ctx.lineWidth = 1;
  for (let i = -12; i <= 12; i++) {
    ctx.beginPath(); ctx.moveTo(vx + i * 18, horizon); ctx.lineTo(vx + i * w * .16, h); ctx.stroke();
  }
  const shift = (t * (live ? .45 : .12)) % 1;
  for (let i = 0; i < 9; i++) {
    const depth = (i + shift) / 9;
    const y = horizon + (h - horizon) * depth * depth;
    ctx.globalAlpha = .15 + depth * .6;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }
  ctx.restore();
  const fade = ctx.createLinearGradient(0, horizon - 10, 0, horizon + 60);
  fade.addColorStop(0, "#050307"); fade.addColorStop(1, "rgba(5,3,7,0)");
  ctx.fillStyle = fade;
  ctx.fillRect(0, horizon - 10, w, 70);
}

function meshSigils(ctx, eye, t, live) {
  ctx.save();
  ctx.translate(eye.x, eye.y);
  const speed = live ? 1 : .3;
  [[1.9, .18, [3, 9]], [2.35, -.11, [26, 8, 3, 8]], [2.9, .06, [1, 14]]].forEach(([scale, spin, dash], i) => {
    ctx.save();
    ctx.rotate(t * spin * speed);
    ctx.setLineDash(dash);
    ctx.strokeStyle = `rgba(255,42,61,${.22 - i * .05})`;
    ctx.lineWidth = i === 1 ? 1.6 : 1;
    ctx.beginPath(); ctx.ellipse(0, 0, eye.r * scale, eye.r * scale * .62, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  });
  ctx.rotate(-t * .05 * speed);
  ctx.font = "9px ui-monospace, Consolas, monospace";
  ctx.fillStyle = "rgba(255,90,90,.28)";
  const glyphs = "7F E2 00 9A C3 1D 4B 66 A0 F1 3E 58 0C 9B D4 27";
  for (let i = 0; i < 16; i++) {
    const angle = i / 16 * Math.PI * 2;
    ctx.save();
    ctx.rotate(angle);
    ctx.fillText(glyphs.split(" ")[i], eye.r * 2.55, 0);
    ctx.restore();
  }
  ctx.restore();
}

function meshEye(ctx, eye, t, live, open, run) {
  const {x, y, r} = eye;
  const width = r * 1.3, height = r * .95 * Math.max(.04, open);
  const almond = () => {
    ctx.beginPath();
    ctx.moveTo(x - width, y);
    ctx.quadraticCurveTo(x, y - height * 1.45, x + width, y);
    ctx.quadraticCurveTo(x, y + height * 1.45, x - width, y);
    ctx.closePath();
  };
  ctx.save();
  ctx.shadowColor = MESH_RED;
  ctx.shadowBlur = live ? 34 + 18 * Math.sin(t * 3) : 18;
  almond();
  ctx.fillStyle = "#120206";
  ctx.fill();
  ctx.restore();
  ctx.save();
  almond();
  ctx.clip();
  if (!mesh.veins.length) mesh.veins = Array.from({length:14}, () => ({a:Math.random() * Math.PI * 2, bend:(Math.random() - .5) * .9, len:.55 + Math.random() * .4}));
  ctx.strokeStyle = "rgba(200,20,40,.35)";
  ctx.lineWidth = .8;
  for (const vein of mesh.veins) {
    const sx = x + Math.cos(vein.a) * width, sy = y + Math.sin(vein.a) * height;
    ctx.beginPath(); ctx.moveTo(sx, sy);
    ctx.quadraticCurveTo(x + Math.cos(vein.a + vein.bend) * width * .6, y + Math.sin(vein.a + vein.bend) * height * .6,
      x + Math.cos(vein.a) * width * (1 - vein.len), y + Math.sin(vein.a) * height * (1 - vein.len));
    ctx.stroke();
  }
  const ix = x + mesh.gaze.x, iy = y + mesh.gaze.y, ir = r * .66;
  const iris = ctx.createRadialGradient(ix, iy, ir * .08, ix, iy, ir);
  const done = run?.finished && run.status === "completed";
  iris.addColorStop(0, done ? "#ffe2a3" : "#ffb347");
  iris.addColorStop(.35, done ? "#ffb84a" : "#ff2a3d");
  iris.addColorStop(.8, "#6b0010");
  iris.addColorStop(1, "#1a0004");
  ctx.fillStyle = iris;
  ctx.beginPath(); ctx.arc(ix, iy, ir, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = "rgba(255,140,90,.18)";
  ctx.lineWidth = .7;
  for (let i = 0; i < 48; i++) {
    const a = i / 48 * Math.PI * 2 + Math.sin(t * .6) * .03;
    ctx.beginPath(); ctx.moveTo(ix + Math.cos(a) * ir * .25, iy + Math.sin(a) * ir * .25);
    ctx.lineTo(ix + Math.cos(a) * ir * .92, iy + Math.sin(a) * ir * .92); ctx.stroke();
  }
  const dilate = live ? .75 + .25 * Math.sin(t * 1.7) : .55;
  ctx.fillStyle = "#000";
  ctx.shadowColor = "#ff2a3d";
  ctx.shadowBlur = 10;
  ctx.beginPath(); ctx.ellipse(ix, iy, ir * .13 * dilate + 1, ir * .78, 0, 0, Math.PI * 2); ctx.fill();
  ctx.shadowBlur = 0;
  ctx.fillStyle = "rgba(255,255,255,.75)";
  ctx.beginPath(); ctx.arc(ix - ir * .32, iy - ir * .36, ir * .07, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  ctx.save();
  almond();
  ctx.strokeStyle = MESH_RED;
  ctx.lineWidth = 2;
  ctx.shadowColor = MESH_RED;
  ctx.shadowBlur = 16;
  ctx.stroke();
  ctx.restore();
  ctx.save();
  ctx.font = "700 12px ui-monospace, Consolas, monospace";
  ctx.textAlign = "center";
  ctx.fillStyle = `rgba(255,60,78,${live ? .65 + .35 * Math.sin(t * 3) : .7})`;
  ctx.shadowColor = MESH_RED;
  ctx.shadowBlur = 12;
  ctx.fillText("O R C H E S T R A T O R", x, y + r * 1.75);
  ctx.restore();
}

function meshHex(ctx, x, y, r) {
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = Math.PI / 6 + i * Math.PI / 3;
    i ? ctx.lineTo(x + r * Math.cos(a), y + r * Math.sin(a)) : ctx.moveTo(x + r * Math.cos(a), y + r * Math.sin(a));
  }
  ctx.closePath();
}

function meshNode(ctx, layout, agent, status, run, t) {
  const {x, y, r} = layout.nodes[agent.id];
  const info = run?.coverage?.[agent.id];
  const tone = {running:MESH_RED, completed:MESH_BONE, blocked:MESH_GOLD, failed:MESH_RED, cancelled:MESH_RED}[status] || MESH_ASH;
  const shake = status === "failed" && Math.floor(t * 9) % 3 === 0 ? 2 : 0;
  ctx.save();
  ctx.translate(shake, 0);
  ctx.globalAlpha = status === "skipped" ? .35 : status === "pending" ? .55 : 1;
  ctx.shadowColor = tone;
  ctx.shadowBlur = status === "running" ? 18 + 12 * Math.sin(t * 5) : status === "completed" ? 10 : 0;
  meshHex(ctx, x, y, r);
  ctx.fillStyle = status === "running" ? "#1c0308" : "#0b0507";
  ctx.fill();
  ctx.lineWidth = status === "running" ? 2 : 1.4;
  ctx.strokeStyle = tone;
  ctx.stroke();
  ctx.shadowBlur = 0;
  meshHex(ctx, x, y, r + 6);
  ctx.globalAlpha *= .35;
  ctx.setLineDash([4, 6]);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.globalAlpha = status === "skipped" ? .35 : status === "pending" ? .55 : 1;
  if (status === "running") {
    const done = info?.batches ? info.completed / info.batches : (t * .2) % 1;
    ctx.lineWidth = 3;
    ctx.strokeStyle = MESH_RED;
    ctx.shadowColor = MESH_RED; ctx.shadowBlur = 12;
    ctx.beginPath(); ctx.arc(x, y, r + 12, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.max(.04, done)); ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.save();
    meshHex(ctx, x, y, r - 1); ctx.clip();
    const sweep = y - r + ((t * 40) % (r * 2));
    const scan = ctx.createLinearGradient(0, sweep - 8, 0, sweep + 2);
    scan.addColorStop(0, "rgba(255,42,61,0)"); scan.addColorStop(1, "rgba(255,42,61,.55)");
    ctx.fillStyle = scan; ctx.fillRect(x - r, sweep - 8, r * 2, 10);
    ctx.restore();
  }
  const scale = r / 24 * .9;
  ctx.save();
  ctx.translate(x - 12 * scale, y - 12 * scale);
  ctx.scale(scale, scale);
  ctx.strokeStyle = tone;
  ctx.lineWidth = 1.8;
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  for (const part of meshIcon(agent.icon)) ctx.stroke(part);
  ctx.restore();
  ctx.textAlign = "center";
  ctx.font = `700 ${layout.small ? 10 : 12}px ui-monospace, Consolas, monospace`;
  ctx.fillStyle = tone;
  ctx.fillText(agent.name.split("").join(layout.small ? "" : " "), x, y + r + 24);
  const word = status === "running"
    ? meshDecrypt(agent.verb, t) + (info?.batches ? `  ${String(info.completed).padStart(2, "0")}/${String(info.batches).padStart(2, "0")}` : "")
    : {completed:"DONE ✓", pending:"DORMANT", skipped:"SKIPPED", blocked:"BLOCKED", failed:"FAILED", cancelled:"HALTED"}[status] || status.toUpperCase();
  ctx.font = `${layout.small ? 9 : 10}px ui-monospace, Consolas, monospace`;
  ctx.fillStyle = status === "running" ? "rgba(255,120,120,.95)" : "rgba(239,230,216,.6)";
  ctx.fillText(word, x, y + r + 39);
  ctx.restore();
}

function meshDecrypt(word, t) {
  const settled = Math.floor((t * 6) % (word.length + 6));
  return word.split("").map((c, i) => i < settled ? c : MESH_NOISE[(i * 7 + Math.floor(t * 30)) % MESH_NOISE.length]).join("");
}

function meshHud(ctx, w, h, run, t, now, live) {
  ctx.save();
  ctx.font = "700 12px ui-monospace, Consolas, monospace";
  ctx.fillStyle = MESH_RED;
  ctx.shadowColor = MESH_RED; ctx.shadowBlur = 10;
  ctx.fillText("◈ AGENT MESH", 18, 26);
  ctx.shadowBlur = 0;
  ctx.fillStyle = MESH_BONE;
  const label = live ? "// LIVE" : "// " + String(run?.status || "idle").replace("_", " ").toUpperCase();
  ctx.fillText(label, 124, 26);
  const start = 124 + ctx.measureText(label).width + 12;
  if (live && Math.floor(t * 2) % 2) { ctx.fillStyle = MESH_RED; ctx.fillText("● REC", start, 26); }
  if (run && run.ai_cost != null) {
    ctx.textAlign = "right";
    ctx.fillStyle = live ? MESH_EMBER : "rgba(239,230,216,.55)";
    const elapsed = (run.metrics?.elapsed_ms ?? (now - Date.parse(run.created))) / 1000;
    const cost = `USD ${Number(run.ai_cost).toFixed(4)}`, time = `T+${elapsed.toFixed(0)}s`;
    const room = w - 30 - start - (live ? ctx.measureText("● REC").width : 0);
    // A narrow screen gets the longest line that does not touch the title.
    const line = [`CALLS ${run.model_calls}  ·  TOKENS ${run.ai_tokens}  ·  ${cost}  ·  ${time}`, `${cost}  ·  ${time}`, time].find(text => ctx.measureText(text).width < room);
    if (line) ctx.fillText(line, w - 18, 26);
    ctx.textAlign = "left";
  }
  ctx.strokeStyle = "rgba(255,42,61,.45)";
  ctx.lineWidth = 1.2;
  for (const [cx, cy, dx, dy] of [[8, 8, 1, 1], [w - 8, 8, -1, 1], [8, h - 8, 1, -1], [w - 8, h - 8, -1, -1]]) {
    ctx.beginPath(); ctx.moveTo(cx, cy + dy * 18); ctx.lineTo(cx, cy); ctx.lineTo(cx + dx * 18, cy); ctx.stroke();
  }
  const lines = mesh.log.length ? mesh.log : [{from:"core", to:"core", label: live ? "awaiting transmissions…" : "no transmissions", shown:0, at:now}];
  ctx.font = "11px ui-monospace, Consolas, monospace";
  lines.slice(0, 3).forEach((entry, i) => {
    const y = h - 20 - i * 17;
    const age = now - entry.shown;
    let body = entry.label;
    if (i === 0 && age >= 0 && age < 1400) {
      const shown = Math.floor(body.length * age / 1400);
      body = body.slice(0, shown) + body.slice(shown).split("").map((_, k) => MESH_NOISE[(k * 5 + Math.floor(t * 40)) % MESH_NOISE.length]).join("");
    }
    const time = clock(entry.at);
    const head = entry.from === entry.to ? "" : `${MESH_NAMES[entry.from]} ⟶ ${MESH_NAMES[entry.to]}  `;
    ctx.globalAlpha = i === 0 ? 1 : .45 - i * .1;
    ctx.fillStyle = MESH_RED; ctx.fillRect(18, y - 10, 2, 13);
    ctx.fillStyle = "rgba(239,230,216,.5)"; ctx.fillText(time, 26, y);
    const timeWidth = ctx.measureText(time + "  ").width;
    ctx.fillStyle = MESH_GOLD; ctx.fillText(head, 26 + timeWidth, y);
    ctx.fillStyle = MESH_BONE; ctx.fillText(body.slice(0, Math.max(10, Math.floor((w - 60 - timeWidth - ctx.measureText(head).width) / 6.7))), 26 + timeWidth + ctx.measureText(head).width, y);
  });
  ctx.restore();
}

function meshGlitch(ctx, w, h) {
  const y = Math.random() * h * .8, band = 6 + Math.random() * 18;
  try {
    const ratio = mesh.canvas.width / w;
    const slice = ctx.getImageData(0, y * ratio, mesh.canvas.width, band * ratio);
    ctx.putImageData(slice, (Math.random() - .5) * 24 * ratio, y * ratio);
  } catch {}
  ctx.fillStyle = "rgba(255,42,61,.08)";
  ctx.fillRect(0, y, w, band);
}
