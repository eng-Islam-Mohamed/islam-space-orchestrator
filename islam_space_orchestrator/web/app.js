
"use strict";

const drawings = {
  play:'<path d="M6 4v16l13-8z" fill="currentColor"/>',
  minus:'<path d="M6 12h12"/>',
  mark:'<path fill="currentColor" stroke="none" d="M1 20 10 4h4L5 20zm6 0L16 4h4l-9 16zm6 0 6-10 4 10z"/>',
  orbit:'<circle cx="12" cy="12" r="5"/><ellipse cx="12" cy="12" rx="11" ry="4.4" transform="rotate(-35 12 12)"/><path d="M19 3v4m-2-2h4"/>',
  box:'<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3zm-8 4.5 8 4.5 8-4.5M12 12v9"/>',
  grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  code:'<path d="m8 6-6 6 6 6m8-12 6 6-6 6m-2-15-4 18"/>',
  branch:'<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="6" r="2"/><path d="M6 7v10m12-9c0 6-10 3-12 9"/>',
  history:'<path d="M3 12a9 9 0 1 1 2 5.7M3 4v8h8m1-5v6l4 2"/>',
  settings:'<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="8"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2"/>',
  chevron:'<path d="m7 10 5 5 5-5"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19m0-14-1.4 1.4M6.4 17.6 5 19"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', play:'<path d="m8 5 12 7-12 7z"/>',
  stop:'<rect x="6" y="6" width="12" height="12" rx="2"/>',
  folder:'<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  file:'<path d="M6 3h8l4 4v14H6zM14 3v5h4M9 13h6m-6 4h6"/>',
  search:'<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 5 5"/>',
  shield:'<path d="m12 3 8 3v5c0 5.4-3.4 8.4-8 10-4.6-1.6-8-4.6-8-10V6zM9 12l2 2 4-4"/>',
  pulse:'<path d="M2 12h5l3-6 4 12 3-6h5"/>',
  layers:'<path d="m12 3 9 5-9 5-9-5zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
  bolt:'<path d="m13 2-8 12h6l-1 8 9-12h-6z"/>',
  test:'<path d="M9 3h6m-5 0v7l-5 8a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-8V3M8 15h8"/>',
  check:'<path d="m5 12 4 4 10-10"/>',
  alert:'<path d="m12 4 9 15H3zm0 5v4m0 3h.01"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>',
  close:'<path d="m6 6 12 12M18 6 6 18"/>',
  arrow:'<path d="M4 12h15m-5-5 5 5-5 5"/>',
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/>',
  archive:'<path d="M4 4h16v4H4zM6 8v12h12V8m-8 5h4"/>',
};
const steps = {intake:"folder",review:"search",security:"shield",performance:"pulse",architecture:"layers",repair:"bolt",verify:"test"};
const titles = {pipeline:"Agent plan",mission:"Build a feature",memory:"Project rules",overview:"Overview",studio:"Write code",map:"Project map",history:"Past runs",settings:"Settings"};
const views = {findings:"Findings",changes:"Proposed changes",checks:"Checks"};
const modes = {local:"Folder",upload:"Files",repository:"Git link",archive:"ZIP",editor:"Write code"};
const state = {data:null, projectId:null, run:null, tab:"overview", evidence:"auto", step:null, draft:null,
  stamp:"", refreshing:false, focusMap:false, session:null};
const get = selector => document.querySelector(selector);
const view = get("#view");
const dialog = get("#modal");
const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;",
}[char]));
const icon = key => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${drawings[key] || drawings.file}</svg>`;
// One fixed format: the page is in English, whatever the language of the computer is.
const dated = value => new Date(value).toLocaleString("en-GB",{day:"numeric",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"});
const clock = value => new Date(value).toLocaleTimeString("en-GB",{hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:false});
const pretty = key => String(key || "pending").replaceAll("_"," ").replace(/^\w/, char=>char.toUpperCase());
const badge = key => `<span class="badge ${esc(key)}">${esc(pretty(key))}</span>`;
const button = (action, caption, art, style="", attr="") =>
  `<button type="button" class="button ${style}" data-action="${action}" ${attr}>${art?icon(art):""}${esc(caption)}</button>`;
const empty = message => `<div class="panel-content"><div class="placeholder">${esc(message)}</div></div>`;
const active = run => run && ["running","queued"].includes(run.status);
const project = () => state.data?.projects.find(item => item.id===state.projectId);
const font = value => `<span class="mono">${esc(value)}</span>`;

const CLOSED="Islam Space is not running, so this page cannot work. Open it again with the command: islam start";

/* One lasting message while the program behind this page is closed. The page works again as soon as it answers. */
function connected(ready) {
  const bar=get("#offline");
  if (bar.hidden===ready) return;
  bar.hidden=ready;
  bar.textContent=ready?"":CLOSED;
}

function base64(bytes) {
  let raw="";
  for (let start=0;start<bytes.length;start+=16384) raw+=String.fromCharCode(...bytes.subarray(start,start+16384));
  return btoa(raw);
}

async function api(path, data, method="POST", signal=undefined) {
  const options = data===undefined ? {signal} : {method,headers:{"Content-Type":"application/json"},body:JSON.stringify(data)};
  if (path.startsWith("/workspace/") && options.headers && typeof disk!=="undefined" && disk.token) options.headers["X-Disk-Session"]=disk.token;
  const response = await fetch("/api"+path,options).catch(()=>null);
  if (signal?.aborted) throw new Error("Stopped.");
  connected(!!response);
  if (!response) throw new Error(CLOSED);
  if (response.ok) return response.json();
  const problem = await response.json().catch(()=>({}));
  if (problem.reload) location.replace(location.pathname);
  const failure = new Error(typeof problem.detail==="string" ? problem.detail : problem.detail?.[0]?.msg || `Request failed (${response.status}).`);
  throw path.startsWith("/workspace/") && typeof diskError==="function" ? diskError(failure) : failure;
}

function toast(message, bad=false) {
  const item=document.createElement("div");
  item.className="notice"+(bad?" notice-error":"");
  item.textContent=message;
  get("#notices").replaceChildren(item);
  setTimeout(()=>item.remove(),4000);
}

function head(title, detail, actions="", eyebrow="") {
  return `<header class="page-hero"><div>${eyebrow?`<div class="eyebrow">${eyebrow}</div>`:""}<h1>${esc(title)}</h1><p>${esc(detail)}</p></div>
    <div class="hero-actions">${actions}</div></header>`;
}

const panelHead=(title,detail="",end="")=>`<header class="panel-head"><div><h2>${esc(title)}</h2>${detail?`<p>${esc(detail)}</p>`:""}</div>${end}</header>`;
const fileLink=path=>`<button type="button" class="link mono" data-action="open-file" data-value="${esc(path)}">${esc(path)}</button>`;



function starField() {
  let seed = 64699;
  const random = () => ((seed = (seed * 48271) % 2147483647) / 2147483647);
  return Array.from({length: 132}, () => {
    const x = Math.round(random() * 1000);
    const y = Math.round(random() * 520);
    const size = random() > .91 ? 1.4 : .7;
    return `<circle cx="${x}" cy="${y}" r="${size}" opacity="${(.12 + random() * .47).toFixed(2)}"/>`;
  }).join("");
}
const stars = starField();
const mapRoute = "M140 345 Q151 243 240 166 T421 99 C513 74 586 88 648 125 Q757 151 809 221 C854 277 871 336 812 373 Q708 445 552 422";
const emptyStages = Object.fromEntries(Object.keys(steps).map(key => [key, "pending"]));

function pipeline(run) {
  const stages = run?.stages || emptyStages;
  const selected = state.data.stages.find(stage => stage.id === state.step);
  const description = selected?.description || run?.metrics.languages?.join(" · ") || "Choose a workflow to run.";
  return `<section class="panel flow-panel" aria-label="Agent pipeline">
    ${panelHead("Pipeline execution", run ? flowTitle(run) : "Ready to start",
        '<div class="map-tools">' + (run ? badge(run.status) : '<span class="badge">Idle</span>') +
        button("focus-map", state.focusMap ? "Timeline" : "Orbit view", "orbit", "quiet",
          'aria-pressed="' + state.focusMap + '"') + '</div>')}
    <div class="flow-canvas ${active(run) ? "is-active" : ""}">
      <div class="moon" aria-hidden="true"></div>
      <svg viewBox="0 0 1000 520" class="flow-lines" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <radialGradient id="limb"><stop offset=".38" stop-color="var(--map-ink)" stop-opacity="0"/>
          <stop offset="1" stop-color="var(--map-line)" stop-opacity=".77"/></radialGradient>
        </defs>
        <g class="star-field">${stars}</g>
        <g class="orbit-grid">
          <ellipse cx="500" cy="270" rx="286" ry="176" transform="rotate(-13 500 270)"/>
          <ellipse cx="500" cy="270" rx="344" ry="205" transform="rotate(-13 500 270)" class="dashed"/>
          <ellipse cx="500" cy="270" rx="420" ry="234" transform="rotate(-13 500 270)" class="dashed faint-orbit"/>
          <path d="M500 31V490M75 270H925M110 126H166M138 98V154M831 433H899M865 399V467"/>
          <path d="M35 38h37m-37 0v27M965 38h-37m37 0v27M35 483h37m-37 0v-27M965 483h-37m37 0v-27"/>
        </g>
        <path class="flight-path" d="${mapRoute}"/>
        <path class="flight-line" d="${mapRoute}"/>
      </svg>
      <div class="orbit-coordinates" aria-hidden="true"><span>WORKFLOW / ${run ? esc(run.id.slice(0,6).toUpperCase()) : "READY"}</span><span>${run ? (run.model === "local" ? "LOCAL ANALYSIS" : "HOSTED AI") : "AWAITING INPUT"}</span></div>
      ${state.data.stages.map(step => `<button type="button" class="flow-node ${esc(stages[step.id])}"
          data-step="${step.id}" data-action="stage" data-value="${step.id}" aria-pressed="${step.id === state.step}">
          <span class="node-icon">${icon(steps[step.id])}</span>
          <span class="node-copy"><span class="node-title">${esc(step.title)}</span><small>${esc(pretty(stages[step.id]))}</small></span>
          </button>`).join("")}
    </div>
    <div class="flow-foot">
      <span>${selected ? `<strong>${esc(selected.title)}</strong><span class="flow-divider" aria-hidden="true"></span>` : ""}${esc(description)}</span>
      ${run ? font(run.attempts + (run.attempts === 1 ? " repair attempt" : " repair attempts")) : ""}
    </div></section>`;
}

function activity(run) {
  const events = (run?.events || []).filter(item=>!Object.values(run?.ai_notes||{}).includes(item.message)).filter(item => state.step
    ? item.stage === state.step : active(run) || item.status !== "running").slice(-10).reverse();
  return `<section class="activity-pane" aria-label="Live activity">
    ${panelHead("Live activity", state.step ? "Selected stage" : "", state.step
      ? button("clear-stage", "All events", "", "quiet") : `<span class="activity-total">${events.length} shown</span>`)}
    <div class="activity" role="region" aria-label="Agent activity feed" tabindex="0">${events.length ? events.map(event => {
      const title = state.data.stages.find(stage => stage.id === event.stage)?.title || ({tests:"Test Generator",judge:"Judge"}[event.stage]||"Run");
      return `<div class="activity-row">
        <time datetime="${esc(event.at)}">${esc(clock(event.at))}</time>
        <div class="activity-detail"><span class="signal ${esc(event.status)}" aria-hidden="true"></span>
          <div><strong>${esc(title)}</strong><p>${esc(event.message)}</p></div>
        </div></div>`;
    }).join("") : '<p class="muted">Events appear as agents run.</p>'}</div></section>`;
}

function proof(run) {
  const selected = state.evidence==="auto" ? (run.changes.length?"changes":"findings") : state.evidence;
  const counts = {findings:run.findings.length,changes:run.changes.length,checks:run.checks.after.filter(c=>c.status!=="skipped").length};
  let body;
  if (selected==="findings") {
    const rank={high:0,medium:1,low:2};
    body=run.findings.length?`<div class="row-list">${run.findings.map((item,i)=>({...item,state:run.outcomes?.[i]})).sort((a,b)=>rank[a.severity]-rank[b.severity]).map(item=>
      `<article class="row"><div><h3>${esc(item.title)}</h3><p>${fileLink(item.path)}:${item.line} · ${esc(item.detail)}</p></div><div class="marks">${item.state?`<span class="badge ${item.state==="fixed"?"passed":"medium"}">${esc(pretty(item.state))}</span>`:""}${badge(item.severity)}</div></article>`).join("")}</div>`:empty("No problems were found.");
    if (run.coverage) body += `<ul class="reading">${Object.entries(run.coverage).map(([stage,info])=>
      `<li><strong>${esc(pretty(stage))}</strong> read ${info.skipped?`${Number(info.reviewed)} of `:""}${Number(info.eligible)} file${info.eligible===1?"":"s"}${info.batches>1?` in ${Number(info.batches)} parts`:""}${info.gaps?.length?`, ${info.gaps.length} skipped`:""}</li>`).join("")}</ul>`;
    if (run.ai_notes) {
      body += '<div class="section-actions">'+font("Hosted AI · "+run.model_calls+" calls · "+run.ai_tokens+" tokens · USD "+run.ai_cost.toFixed(8))+'</div>';
      body += Object.entries(run.ai_notes).map(([role,note])=>
        '<details class="patch"><summary>'+esc(role === "judge" ? "Final review" : role[0].toUpperCase()+role.slice(1))+'</summary><pre>'+esc(note)+'</pre></details>').join("");
    }
  } else if (selected==="changes") {
    body=run.changes.length?`<div class="section-actions"><a class="button" href="/api/runs/${esc(run.id)}/changes">${icon("download")} Download changes</a>
      ${diskGroup(run)}<div class="action-group" role="group" aria-labelledby="snapshot-label"><span class="group-label" id="snapshot-label">${icon("box")}Only inside Islam Space · your folder stays the same</span>
      ${run.application?.active ? button("rollback","Undo in workspace","history","danger")
        : button("apply","Keep in workspace","check","",run.unsavable?"disabled":"")}
        <span class="note">Version ${run.base_version}</span></div></div>
      ${run.changes.map(change=>`<details class="patch" open><summary class="mono">${esc(change.path)}</summary>
        <pre aria-label="Unified diff">${change.diff.trimEnd().split("\n").map(line=>`<span class="${line.startsWith("+")?"add":line.startsWith("-")?"del":line.startsWith("@")?"hunk":""}">${esc(line)}</span>`).join("")}</pre></details>`).join("")}`:
        empty("Nothing had to be changed.");
  } else {
    body=`<div class="checks">${[["Before changes",run.checks.before],["After changes",run.checks.after]].map(([title,items])=>
      `<section class="check-group"><h3>${title}</h3>${items.length?items.map(item=>`<details><summary>${esc(item.name)}${badge(item.status)}</summary><pre>${esc(item.output)}</pre></details>`).join(""):
      '<div class="section-actions muted">Checks are pending.</div>'}</section>`).join("")}</div>`;
  }
  return `<section class="panel evidence" aria-label="Run evidence">
    <div class="tabs" role="group" aria-label="Evidence views">${Object.entries(views).map(([key,value])=>
      `<button class="tab" type="button" data-action="evidence" data-value="${key}" aria-pressed="${selected===key}">${value}<small aria-hidden="true">${counts[key]}</small></button>`).join("")}<span class="run-ref">#${esc(run.id.slice(0,8))}</span></div>${body}</section>`;
}



const duration = ms => ms < 1000 ? Math.round(ms)+" ms" : (ms/1000).toFixed(2)+" s";
function timeline(run) {
  const events=run?.events||[];
  const start=Date.parse(events[0]?.at)||0;
  const end=run?.finished?Date.parse(run.finished):Date.now();
  const span=Math.max(1,end-start);
  const scale=run?Array.from({length:5},(_,i)=>`<span>${i===0?"0":duration(span*i/4)}</span>`).join(""):"";
  const rows=state.data.stages.map(({id,title,description})=>{
    const ev=events.filter(x=>x.stage===id);
    const status=run?.stages[id]||"pending";
    const from=Date.parse(ev[0]?.at);
    const to=status==="running"?end:Date.parse(ev.at(-1)?.at);
    const elapsed=Math.max(0,to-from);
    const x=Math.max(0,Math.min(993,1000*(from-start)/span));
    const w=Math.min(1000-x,Math.max(7,1000*elapsed/span));
    return `<button type="button" class="span-row ${esc(status)}" data-action="stage" data-value="${esc(id)}"
      title="${esc(description)}" aria-pressed="${id===state.step}">
      <span class="span-title">${icon(steps[id])}${esc(title)}</span>
      <span class="track"><svg viewBox="0 0 1000 16" preserveAspectRatio="none" aria-hidden="true">
      ${ev.length?`<rect x="${x}" y="2" width="${w}" height="12" rx="3"/>`:""}</svg></span>
      <span class="span-time">${ev.length?duration(elapsed):"—"}</span>
      <span class="span-state">${icon({completed:"check",running:"pulse",failed:"alert",blocked:"alert",cancelled:"stop",skipped:"minus"}[status]||"clock")}<span class="sr-only">${esc(status)}</span></span>
      </button>`;
  }).join("");
  return `<section class="panel traces" aria-label="Execution timeline">
    <div class="trace-top"><h2>Execution timeline</h2><div>${button("focus-map","Orbit view","orbit","quiet")}</div></div>
    <div class="scale"><span>Stage</span><div>${scale}</div><span>Duration</span></div>
    ${rows}</section>`;
}

function flowTitle(run){
 return run.pipeline_name && run.pipeline_name!==run.workflow ? run.pipeline_name : state.data.workflows[run.workflow];
}
function overview() {
  const run=state.run, current=project();
  const sample=isSample(project());
  const actions=active(run)?button("cancel","Stop","stop","danger"):button("run",sample?"Try it on the sample":"Start analysis","play",sample||run?.finished?"":"primary");
  const metrics=run?.metrics||{};
  const checks=run?.checks.after.filter(c=>["passed","failed"].includes(c.status)).length||0;
  const files=metrics.files??current?.file_count??0;
  const details=run?[
    [icon("clock"),duration(metrics.elapsed_ms??Math.max(0,Date.now()-Date.parse(run.created)))],
    [icon("file"),files+" file"+(files===1?"":"s")],
    [icon("test"),checks?metrics.passed+" / "+checks+" checks passed":"No checks completed"],
    [icon("layers"),run.model==="local"?"Local":"Hosted AI"]
  ]:[];
  if(run?.quality?.after!=null)details.push([icon("shield"),run.unread?"No automatic check for this code":"Grade "+run.quality.after+"/100 · "+(run.quality.passed?"PASS":"HOLD")]);
  const info=run?`<div class="subtitle">${details.map(([i,v])=>`<span>${i}${esc(v)}</span>`).join("")}</div>`:"";
  return `<header class="run-title"><div><div class="title-row"><h1>${esc(run?flowTitle(run):current?.name||"Workspace")}</h1>${run?badge(run.status):""}${diskBadge()}</div>${info}</div>
    <div class="hero-actions">${run?.finished?`<a class="button" href="/api/runs/${esc(run.id)}/report">${icon("download")} Export report</a>`:button("projects","Switch project","folder")}${actions}</div></header>
    ${aiNote(run)}${sampleNote(run)}${!run||!ownProjects().length?startGuide():""}${nextStep(run)}
    ${run?.nodes?`<div class="run-nodes">${Object.entries(run.nodes).map(([k,v])=>`<span>${esc(AGENT_NAMES[k]||k)} ${badge(v)}</span>`).join("")}</div>`:""}
    ${run?meshSection(run):""}
    ${run?`<div class="inspect ${state.focusMap?"expanded":""}">${state.focusMap?pipeline(run):timeline(run)}
    <aside class="panel logbook">${activity(run)}</aside></div>${proof(run)}`:""}`;
}

function searchWorkspace() {
  modal("Jump to","Search pages, projects and recent runs.",`<input id="jump" type="search" autocomplete="off" aria-label="Search workspace" placeholder="Search workspace…"><div id="matches"></div>`);
  const input=get("#jump");
  const options=[
    ...Object.entries(titles).map(([id,label])=>["jump-page",id,label,"Page"]),
    ...state.data.projects.map(p=>["project",p.id,p.name,"Project"]),
    ...state.data.runs.map(r=>["select-run",r.id,r.project_name+" / "+state.data.workflows[r.workflow],"#"+r.id.slice(0,6)])
  ];
  const update=()=>{
    const results=options.filter(x=>x.join(" ").toLowerCase().includes(input.value.trim().toLowerCase())).slice(0,12);
    get("#matches").innerHTML=results.map(([a,id,label,kind])=>`<button type="button" class="jump-row" data-action="${a}" data-value="${esc(id)}"><span>${esc(label)}</span>${font(kind)}</button>`).join("")||empty("No matches");
  };
  input.oninput=update;
  input.onkeydown=e=>{if(e.key==="Enter")get("#matches button")?.click();};
  update();input.focus();
}
document.addEventListener("keydown",e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"&&state.data&&!dialog.open){
    e.preventDefault(); searchWorkspace();
  }
});

const checked = path => state.data.checked.some(ending=>path.toLowerCase().endsWith(ending));
const UNCHECKED = "The agents check code files only. They do not check this file.";

function studio() {
  const draft=state.draft;
  const newWorkspace=button("new-editor","New workspace","plus");
  if (!draft) return head("Write code","Write and analyze multiple source files.",newWorkspace)+`<section class="panel">${panelHead("Editor")}${empty("Open or create a workspace.")}</section>`;
  const source=draft.files[draft.path]??"";
  return head("Write code","Edit the copy kept here, then start an analysis.",newWorkspace+button("run","Start analysis","play")+button("save","Save","check","primary"))
    +`<section class="panel studio" aria-label="Code editor"><aside class="files"><h2>Source files</h2><div class="file-list">${Object.keys(draft.files).sort().map(path=>
      `<button type="button" class="file-button" data-action="file" data-value="${esc(path)}" aria-pressed="${path===draft.path}">${icon("file")}<span>${esc(path)}</span></button>`).join("")}</div>
      <div class="dialog-foot">${button("add-file","Add file","plus")}</div></aside><div class="editor">
      <div class="editor-bar">${font(draft.path)}<span class="badge">${esc(draft.path.split(".").at(-1).toUpperCase())}</span></div>
      ${checked(draft.path)?"":`<p class="editor-note">${icon("alert")}<span>${UNCHECKED}</span></p>`}
      <label class="sr-only" for="code">Source for ${esc(draft.path)}</label>
      <div class="editor-body"><pre id="line-numbers" aria-hidden="true"></pre><textarea id="code" spellcheck="false" autocapitalize="off" autocomplete="off">${esc(source)}</textarea></div>
      <div class="editor-foot" id="editor-meta">${source.split("\n").length} lines · ${draft.dirty?"Unsaved edits":"Saved, version "+draft.version}</div></div></section>`;
}

function mapPage() {
  const map=state.run?.map||{nodes:[],edges:[]};
  return head("Project map","How the files in the selected run depend on each other.",button("run","Start analysis","play","primary"))
    +`<div class="map-grid"><section class="panel">${panelHead("Indexed files",map.nodes.length+" files")}
      ${map.nodes.length?`<div class="row-list">${map.nodes.map(node=>`<div class="row">${fileLink(node.id)}<span class="badge">${esc(node.language)}</span></div>`).join("")}</div>`:empty("Run an analysis to index files.")}</section>
      <section class="panel">${panelHead("Project dependencies",map.edges.length+" resolved imports")}
      ${map.edges.length?`<div class="map-board">${map.edges.map(edge=>`<div class="map-edge">${fileLink(edge.source)}<span class="sr-only">depends on</span>${icon("arrow")}${fileLink(edge.target)}</div>`).join("")}</div>`:
        empty("The selected run has no resolved local imports.")}</section></div>`;
}

function historyPage() {
  return head("Past runs","Open an earlier analysis to see its results.",button("run","Start analysis","play","primary"))
    +`<section class="panel page-list">${panelHead("Saved runs",`${state.data.runs.length} run${state.data.runs.length===1?"":"s"}`)}
    ${state.data.runs.length?`<div class="row-list">${state.data.runs.map(run=>`<div class="row"><div><h3><button type="button" class="link" data-action="select-run" data-value="${esc(run.id)}">${esc(run.project_name)} · ${esc(flowTitle(run))}</button></h3>
    <p><span class="mono">#${esc(run.id.slice(0,8))}</span> · ${esc(dated(run.created))} · ${esc(run.metrics.files??0)} file${run.metrics.files===1?"":"s"} · ${run.metrics.elapsed_ms==null?"In progress":duration(run.metrics.elapsed_ms)}</p></div>${badge(run.status)}</div>`).join("")}</div>`:empty("Runs will appear here after they start.")}</section>`;
}

function settings() {
  return head("Settings","AI, tests and appearance.")
    +`<section class="panel settings">${panelHead("How it works","Your choices are saved on this computer.")}
    ${sessionSettings()}
    <div class="row"><div><h3>Appearance</h3><p>Choose a light or dark workspace.</p></div>${button("theme","Toggle theme","sun")}</div></section>`;
}

const pages={overview,studio,map:labPage,mission:labPage,pipeline:labPage,memory:labPage,history:historyPage,settings};
function render() {
  if (!state.data) return;
  const focused=document.activeElement;
  const action=focused?.dataset.action;
  const value=focused?.dataset.value;
  const retain=view.contains(focused) && action && !dialog.open;
  get("#recent").innerHTML=state.data.runs.slice(0,5).map(r=>`<button type="button" data-action="select-run" data-value="${esc(r.id)}" title="${esc(r.pipeline_name || state.data.workflows[r.workflow])}">
    <span class="signal ${esc(r.status)}"></span><span>${esc(r.project_name)}</span><small>${esc(r.id.slice(0,5))}</small></button>`).join("");
  get("#rail-project").textContent=project()?.name||"Select workspace";
  get("#crumb-project").textContent=project()?.name||"Workspace";
  get("#crumb-view").textContent=titles[state.tab];
  view.classList.toggle("mission", state.tab === "overview");
  document.querySelectorAll("[data-tab]").forEach(link=>{
    if (link.dataset.tab===state.tab) link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  });
  view.innerHTML=pages[state.tab]();
  meshMount();
  if(get("#lab")) labMount().catch(e=>toast(e.message,true));
  if (get("#code")) {
    syncGutter();
    get("#code").addEventListener("scroll",()=>{get("#line-numbers").scrollTop=get("#code").scrollTop;});
  }
  if (retain) [...view.querySelectorAll("[data-action]")].find(item=>item.dataset.action===action&&item.dataset.value===value)?.focus({preventScroll:true});
}

async function refresh(force=false) {
  if (state.refreshing) return;
  state.refreshing=true;
  try {
    state.data=await api("/overview");
    if (!state.projectId) state.projectId=(ownProjects()[0]||state.data.projects[0])?.id;
    const id=state.run && state.run.project_id===state.projectId ? state.run.id : state.data.runs.find(run=>run.project_id===state.projectId)?.id;
    const selected=state.projectId;
    const latest=state.data.runs.find(r=>r.id===id);
    const cached=state.run && id===state.run.id && !active(state.run) && latest?.finished===state.run.finished &&
      JSON.stringify(latest?.application)===JSON.stringify(state.run.application);
    const run=cached&&!force?state.run:id?await api("/runs/"+id):null;
    if (state.run&&run?.id===state.run.id&&active(state.run)&&!active(run)) loadUsage();
    if (selected===state.projectId && (!state.run || state.run.id===id || state.run.project_id!==selected)) state.run=run;
    await diskStatus(force);
    const stamp=JSON.stringify([disk.status?.state,active(state.run)?Math.floor(Date.now()/1000):0,state.projectId,state.run?.id,state.run?.status,state.run?.events.length,
      guide.usage.state,state.session?.ai,
      state.run?.finished,state.run?.application,state.data.runs.map(item=>[item.id,item.status,item.finished]),project()?.version]);
    if ((force||stamp!==state.stamp) && state.tab!=="studio" && !dialog.open && (force || !get("#lab"))) render();
    if (!dialog.open) state.stamp=stamp;
  } catch (error) {
    if (!state.data) view.textContent=error.message;
    else if (force) toast(error.message,true);
  } finally {state.refreshing=false;}
}

async function route(tab) {
  state.tab=tab;
  const destination=new URL(location.href);
  destination.hash=tab;
  if(state.run)destination.searchParams.set("run",state.run.id);
  else destination.searchParams.delete("run");
  window.history.replaceState(null,"",destination);
  if (tab==="studio") await loadEditor();
  render();
}

function canLeave(next) {
  return !state.draft?.dirty || state.draft.id===next || window.confirm("Discard your unsaved edits?");
}

async function loadEditor(path) {
  if (!state.projectId) return;
  const draft=state.draft;
  if (!draft || draft.id!==state.projectId || (!draft.dirty && draft.version!==project()?.version)) {
    const record=await api("/projects/"+state.projectId);
    state.draft={id:record.id,files:record.files,version:record.version,path:Object.keys(record.files).find(checked)||Object.keys(record.files)[0],dirty:false};
  }
  if (Object.hasOwn(state.draft.files,path)) state.draft.path=path;
}

async function switchProject(id, tab="overview") {
  if (!canLeave(id)) return;
  if (state.draft?.id!==id) state.draft=null;
  state.projectId=id;
  state.run=null;
  state.step=null;state.evidence="auto";
  state.data=await api("/overview");
  const run=state.data.runs.find(item=>item.project_id===id);
  if (run) state.run=await api("/runs/"+run.id);
  await diskStatus(true);
  await route(tab);
}

function modal(title,detail,content) {
  get("#modal-content").innerHTML=`<header class="dialog-head"><div><h2 id="dialog-title">${esc(title)}</h2><p>${esc(detail)}</p></div>
    <button type="button" class="button quiet icon-button" aria-label="Close dialog" data-action="dismiss">${icon("close")}</button></header>${content}`;
  if (!dialog.open) dialog.showModal();
}

function formEnd(label,art="check") {
  return `<p class="form-error" role="alert"></p><div class="dialog-foot"><button type="submit" class="button primary">${icon(art)} ${label}</button></div>`;
}

function importDialog(mode="local") {
  const fields={
    local:'<label class="field">Folder or file on this computer<input name="location" placeholder="D:\\Projects\\my-app" required></label><p class="note">This opens a copy to check. To save fixes back into the folder, <button type="button" class="link" data-action="disk-link">open it with saving</button>.</p>',
    repository:'<label class="field">HTTPS Git repository<input name="location" type="url" placeholder="https://github.com/org/project.git" required></label><label class="field">Branch or tag<input name="branch" placeholder="Default branch"></label>',
    upload:'<label class="field">Select source files<input type="file" name="files" multiple required></label>',
    archive:'<label class="field">Select a ZIP archive<input type="file" name="archive" accept=".zip,application/zip" required></label>',
    editor:'<label class="field">First file name<input name="path" value="main.py" required></label><label class="field">Source code<textarea name="code" rows="5" spellcheck="false" placeholder="Write or paste your code here"></textarea></label>',
  };
  modal("Open project","Opening only reads your code. Nothing is changed.",`
    <div class="tabs" role="group" aria-label="Source type">${Object.entries(modes).map(([key,value])=>`<button type="button" class="tab" data-action="mode" data-value="${key}" aria-pressed="${mode===key}">${value}</button>`).join("")}</div>
    <form id="import-form" data-mode="${mode}">${fields[mode]}<label class="field">Name<input name="name" maxlength="80" placeholder="Optional"></label>
    ${formEnd(mode==="editor"?"Create":"Open project")}</form>`);
}

function setTheme(value) {
  document.documentElement.dataset.theme=value;
  get("#theme-toggle").setAttribute("aria-label",value==="dark"?"Switch to light theme":"Switch to dark theme");
  localStorage.setItem("islam-theme",value);
}

async function onClick(event) {
  const control=event.target.closest("[data-action]");
  if (!control) return;
  const {action,value}=control.dataset;
  try {
    if (action==="jump") searchWorkspace();
    else if (action==="jump-page") {dialog.close();await route(value);}
    else if (action==="theme") setTheme(document.documentElement.dataset.theme==="dark"?"light":"dark");
    else if (action==="dismiss") dialog.close();
    else if (action==="import") importDialog();
    else if (action==="mode") importDialog(value);
    else if (action==="new-editor") importDialog("editor");
    else if (action==="run") runDialog();
    else if (["session","sign-in","sign-out","stay-local","update-copy","update-later","see-changes","see-findings","see-checks"].includes(action)) await guideAction(action);
    else if (action==="projects") modal("Switch project","Choose a project you opened before.",`<div class="row-list">
      ${(state.data?.projects||[]).map(item=>`<div class="row"><button class="link" type="button" data-action="project" data-value="${esc(item.id)}">${esc(item.name)}</button><span class="badge">${isSample(item)?"Sample":item.file_count+" files"}</span></div>`).join("")}</div>
      <div class="dialog-foot">${button("import","Open another project","folder","primary")}</div>`);
    else if (action==="project") {dialog.close();await switchProject(value);}
    else if (action==="select-run") {
      dialog.close();const run=await api("/runs/"+value);
      if (!canLeave(run.project_id)) return;
      if (state.draft?.id!==run.project_id) state.draft=null;
      state.projectId=run.project_id;state.run=run;state.step=null;state.evidence="auto";await route("overview");
    }
    else if (action==="evidence") {state.evidence=value;render();}
    else if (action==="stage") {state.step=state.step===value?null:value;render();}
    else if (action==="clear-stage") {state.step=null;render();}
    else if (action==="focus-map") {state.focusMap=!state.focusMap;render();}
    else if (action==="toggle-mesh") meshToggle();
    else if (action==="open-file") {await loadEditor(value);await route("studio");}
    else if (action==="file") {state.draft.path=value;render();}
    else if (action==="add-file") modal("Add file","Use a path relative to the workspace.",`
      <form id="file-form"><label class="field">File path<input name="path" required placeholder="src/worker.c"></label>${formEnd("Add file","plus")}</form>`);
    else if (action==="save") {
      const draft=state.draft;
      control.disabled=true;
      try {
        const result=await api("/projects/"+draft.id,{version:draft.version,files:draft.files},"PUT");
        draft.version=result.version;draft.dirty=false;
        const metadata=project();
        if (metadata) metadata.version=result.version;
        await diskStatus(true);  // The next step card must know that this copy now differs from the folder.
        render();toast("Saved in the workspace.");
      } finally {control.disabled=false;}
    }
    else if (action.startsWith("disk-")) await diskAction(action,value);
    else if (["apply","rollback","cancel"].includes(action)) {
      if (action==="rollback"&&!window.confirm("Undo these changes in the workspace?")) return;
      state.run=await api("/runs/"+state.run.id+"/"+action,{});
      toast({apply:"The changes are kept in the workspace.",rollback:"The changes are undone in the workspace.",cancel:"Stopping the analysis…"}[action]);
      await refresh(true);render();
    }
  } catch (error) {toast(error.message,true);}
}

async function submitted(event) {
  const form=event.target;
  if (["pair-form","disk-confirm","link-form"].includes(form.id)) {
    event.preventDefault();
    const control=form.querySelector('button[type="submit"]');
    control.disabled=true;
    try {await diskSubmit(form);}
    catch (error) {
      const box=form.querySelector(".form-error");
      if (box&&form.isConnected) box.textContent=error.message; else toast(error.message,true);
    } finally {control.disabled=false;}
    return;
  }
  if (!["import-form","run-form","file-form","signin-form"].includes(form.id)) return;
  event.preventDefault();
  const data=new FormData(form);
  const control=form.querySelector('button[type="submit"]');
  const errorBox=form.querySelector(".form-error");
  errorBox.textContent="";
  control.disabled=true;
  try {
    if (form.id==="signin-form") await signInSubmit(form);
    else if (form.id==="run-form") {
      if (state.draft?.dirty) throw new Error("Save your edits before starting.");
      if (!await confirmRun(form)) return;
      state.run=await api("/runs",{project_id:state.projectId,workflow:data.get("workflow"),agents:data.get("agents").trim(),
        goal:String(data.get("goal")).trim(),tests:data.has("tests"),model:data.has("model")});
      state.step=null;state.evidence="auto";dialog.close();await route("overview");await refresh(true);
    } else if (form.id==="file-form") {
      const path=String(data.get("path")).trim().replaceAll("\\","/");
      if (!path || Object.keys(state.draft.files).some(name=>name.toLowerCase()===path.toLowerCase())
          || path.split("/").some(part=>!part||part==="."||part===".."||/[:*?"<>|]/.test(part))) {
        throw new Error("Choose a new relative file path.");
      }
      state.draft.files={...state.draft.files,[path]:""};
      state.draft.path=path;state.draft.dirty=true;dialog.close();render();get("#code")?.focus();
    } else {
      const mode=form.dataset.mode;
      if (!canLeave(null)) return;
      const payload={source:mode,name:String(data.get("name")).trim()};
      if (mode==="local"||mode==="repository") {
        payload.location=String(data.get("location")).trim();
        payload.branch=String(data.get("branch")||"").trim();
      } else if (mode==="editor") {
        payload.files={[String(data.get("path")).trim()]:String(data.get("code"))};
      } else if (mode==="upload") {
        const files=data.getAll("files");
        if (new Set(files.map(file=>file.name.toLowerCase())).size!==files.length) throw new Error("Use a ZIP for duplicate file names in separate folders.");
        payload.files={};payload.encoded={};
        for (const file of files) {
          const bytes=new Uint8Array(await file.arrayBuffer());
          // The program knows the older encodings. Reading them here as UTF-8 would damage the letters.
          try {payload.files[file.name]=new TextDecoder("utf-8",{fatal:true}).decode(bytes);}
          catch {payload.encoded[file.name]=base64(bytes);}
        }
      } else {
        const file=data.get("archive");
        if (file.size>8_000_000) throw new Error("Choose a ZIP smaller than 8 MB.");
        payload.archive=base64(new Uint8Array(await file.arrayBuffer()));
        payload.location=file.name;
      }
      const item=await api("/projects",payload);
      state.draft=null;dialog.close();await switchProject(item.id,mode==="editor"?"studio":"overview");toast("Opened "+item.name+". "+(item.note||""));
    }
  } catch (error) {errorBox.textContent=error.message;}
  finally {control.disabled=false;}
}

function currentTab() {
  const tab=location.hash.slice(1);
  return Object.hasOwn(pages,tab)?tab:"overview";
}

async function boot() {
  document.querySelectorAll("[data-icon]").forEach(element=>{element.innerHTML=icon(element.dataset.icon);});
  setTheme(localStorage.getItem("islam-theme")==="light"?"light":"dark");
  state.tab=currentTab();
  await loadSession();
  await refresh(true);
  const id=new URLSearchParams(location.search).get("run");
  if (id&&/^[a-f0-9]{12}$/.test(id)) {
    try {state.run=await api("/runs/"+id);state.projectId=state.run.project_id;}
    catch (error) {toast(error.message,true);}
  }
  if (state.tab==="studio") await loadEditor();
  render();
  if (!state.session.signed_in&&state.session.ai_choice==null&&!state.session.container) signInDialog(true);
  document.addEventListener("visibilitychange",()=>{if (!document.hidden) refresh();});
  setInterval(()=>{if (active(state.run)&&!document.hidden) refresh();},900);
  setInterval(()=>{if (!active(state.run)&&!document.hidden) refresh();},12000);
}

document.addEventListener("click",onClick);
document.addEventListener("submit",submitted);
function syncGutter(){
  const node=get("#line-numbers");
  const count=get("#code").value.split("\n").length;
  if (+node.dataset.count!==count) {
    node.dataset.count=count;
    node.textContent=Array.from({length:count},(_,i)=>i+1).join("\n");
  }
}
document.addEventListener("input",event=>{
  if (event.target.id!=="code"||!state.draft) return;
  syncGutter();
  state.draft.files[state.draft.path]=event.target.value;
  state.draft.dirty=true;
  get("#editor-meta").textContent=event.target.value.split("\n").length+" lines · Unsaved edits";
});
window.addEventListener("hashchange",()=>route(currentTab()).catch(error=>toast(error.message,true)));
window.addEventListener("beforeunload",event=>{
  if (state.draft?.dirty) {event.preventDefault();event.returnValue="";}
});
boot().catch(error=>toast(error.message,true));
