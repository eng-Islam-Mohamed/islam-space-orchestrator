"use strict";
/* Guided start, sign-in, AI state and next steps. Shares helpers from app.js. A token is sent once and never kept here. */

const guide = {usage:{}, notice:false, newer:{}, later:""};
const AI_NOTICE = "First AI run: your code is sent to external AI services and uses your account's daily budget. Files that look like secrets are left out, but check your code first. This is shown once.";
const WORKFLOW_HELP = {repair:"All agents work together, then propose fixes.",review:"Find mistakes and risky code.",security:"Look for ways to break in.",
  performance:"Find what makes it slow.",tests:"Create tests for your code.",architecture:"See how the files depend on each other."};

const AGENT_NAMES = {intake:"Reading",review:"Auditor",security:"Security",performance:"Speed",architecture:"Architect",repair:"Fixer",
  tests:"Test writer",verify:"Tester",judge:"Reviewer"};

async function loadSession() {
  state.session=await api("/session");
  if (state.session.warning) toast(state.session.warning,true);
  paintSession();
  loadUsage();
  loadNews();
}

/* Whether a newer version can be installed. The program asks PyPI at most once a day. */
function loadNews() {
  api("/session/update").then(newer=>{guide.newer=newer;paintNews();}).catch(()=>{});
}
setInterval(()=>{if (state.session) loadNews();},3600000);

function paintNews() {
  const {version,current,command}=guide.newer, bar=get("#update");
  bar.hidden=!version||guide.later===version;
  bar.innerHTML=bar.hidden?"":`<p><strong>Version ${esc(version)} is available.</strong> You have ${esc(current)}. Close the app, then run:</p>
    <code tabindex="0">${esc(command)}</code>${button("update-copy","Copy","file")}${button("update-later","Later","","quiet")}`;
}

function loadUsage() {
  api("/session/usage").then(usage=>{
    const before=guide.usage.state;
    guide.usage=usage;
    paintSession();
    if (usage.state!==before) refresh();
  }).catch(()=>{});
}
setInterval(()=>{if (state.session?.signed_in && !document.hidden) loadUsage();},120000);

function paintSession() {
  const s=state.session, name=guide.usage.name||s.name, trouble=s.ai&&guide.usage.state;
  const badge=get("#ai-badge");
  badge.className="button ai-badge "+(trouble?"ai-refused":s.ai?"ai-on":"ai-off");
  badge.textContent=trouble?"AI "+trouble.toUpperCase():s.ai?"AI ON":"AI OFF";
  badge.title=trouble?guide.usage.error:s.ai?"AI agents are on. Click to change.":s.signed_in?"AI is turned off. Click to turn it on.":"Sign in to use AI agents.";
  get(".local-dot").classList.toggle("refused",!!trouble);
  get("#rail-account").textContent=s.signed_in?(name||"Signed in"):"Not signed in";
  get("#rail-ai").textContent=trouble?guide.usage.error:s.ai?(guide.usage.budget!=null?`$${guide.usage.spent.toFixed(2)} of $${guide.usage.budget.toFixed(2)} used today`:"AI agents on"):"Free local check only";
}

/* AI is turned on and the account can use it now. */
const aiReady = () => !!state.session?.ai&&!guide.usage.error;

async function saveChoices(choices) {
  state.session=await api("/session/choices",choices);
  paintSession();
}

function signInDialog(welcome=false) {
  modal(welcome?"Welcome to Islam Space":state.session.signed_in?"Sign in with another token":"Sign in to use AI",
    welcome?"It checks your code, fixes problems and shows you every change. Nothing is saved to your folder until you say so.":state.session.signed_in&&guide.usage.error||"AI agents find and fix the most.",`
    <form id="signin-form"><label class="field">Access token<input name="token" type="password" required autocomplete="off" spellcheck="false" maxlength="200" placeholder="iso_usr_…"></label>
    <p class="note">Paste the token you were given. No token? Ask the person who gave you Islam Space. The free local check works without one.</p>
    <p class="form-error" role="alert"></p>
    <div class="dialog-foot">${state.session.signed_in?"":'<button type="button" class="button" data-action="stay-local">Continue free without AI</button>'}
    <button type="submit" class="button primary">${icon("check")} Sign in</button></div></form>`);
  get("#signin-form input").focus();
}

async function signInSubmit(form) {
  const session=await api("/session/sign-in",{token:String(new FormData(form).get("token")).trim(),project_id:state.projectId});
  form.reset();
  state.session=session;state.run=null;state.draft=null;state.projectId=session.project_id;
  if (typeof disk!=="undefined") {disk.token=null;disk.project=null;}
  dialog.close();
  await loadSession();
  await refresh(true);
  await route("overview");
  toast("Signed in. AI agents are on.");
}

async function signOut() {
  if (!canLeave(null)||!window.confirm("Sign out on this computer? Your projects stay in the account and come back when you sign in again.")) return;
  const session=await api("/session/sign-out",{});
  Object.assign(state,{session,run:null,draft:null,projectId:null,step:null});
  guide.usage={};
  if (typeof disk!=="undefined") {disk.token=null;disk.project=null;}
  await loadSession();
  await refresh(true);
  await route("overview");
  toast("Signed out. The free local check still works. "+(session.left||""));
}

/* The sample never counts as the user's own project. */
const ownProjects = () => (state.data?.projects||[]).filter(item=>item.source!=="example");
const isSample = item => item?.source==="example";

function startGuide() {
  const current=project(), own=current&&!isSample(current)?current:null, s=state.session||{};
  const step=(number,done,title,value,detail,action)=>`<li class="${done?"done":""}"><span class="guide-number" aria-hidden="true">${done?icon("check"):number}</span>
    <div><h3>${title} <span class="guide-value">${esc(value)}</span></h3><p>${esc(detail)}</p></div>${action}</li>`;
  return `<section class="panel guide-panel" aria-label="Start here"><header class="panel-head"><div><h2>Start here</h2><p>It checks your code and fixes problems. You approve every change.</p></div></header><ol class="guide-steps">
    ${step(1,own,"Your project",own?.name||"not chosen yet",own?`${own.file_count} file${own.file_count===1?"":"s"}`:"A folder, a ZIP or a Git link.",
      button(own?"projects":"import",own?"Change":"Open project","folder",own?"":"primary"))}
    ${step(2,aiReady(),"AI agents",s.ai?(guide.usage.state||"ON").toUpperCase():"OFF",s.ai&&guide.usage.error?guide.usage.error+" The free local check still runs.":s.ai?"They review, fix and check your code together.":s.signed_in?"Only the free local check will run.":"Sign in to turn them on, or use the free local check.",
      button("session",s.ai&&guide.usage.sign_in?"Sign in":s.ai?"Change":s.signed_in?"Turn on":"Sign in","settings",own&&!s.ai?"primary":""))}
    ${step(3,false,"Start","","You review every change.",button("run","Start analysis","play",own?"primary":"",own?"":"disabled"))}
  </ol></section>`;
}

function sampleNote(run) {
  return isSample(project())&&run?`<p class="guide-note">${icon("alert")}<span><strong>This is a sample.</strong> It shows what a finished result looks like. Open your own project to begin.</span></p>`:"";
}

/* A run that asked for AI and could not use it says so before its results. */
function aiNote(run) {
  return run?.notice?`<p class="guide-note">${icon("alert")}<span>${esc(run.notice)} The free local check did the work.</span></p>`:"";
}

/* One sentence about what happened, and the one thing to do next. */
function nextStep(run) {
  if (!run?.finished || isSample(project())) return "";
  const card=(tone,title,detail,actions="")=>`<section class="panel next-step ${tone}" aria-label="Next step"><div><h2>${esc(title)}</h2><p>${esc(detail)}</p></div><div class="hero-actions">${actions}</div></section>`;
  const left=run.unfixed?` ${run.unfixed}. It is under Findings.`:run.doubt?` ${run.doubt}. Read the note of JUDGE.`:run.unread?` ${run.unread}.`:run.untried?` ${run.untried}.`:"";
  const count=run.changes.length, see=button("see-changes","See the changes","code");
  const saved=(save,detail)=>card("good","Saved to your folder",detail,see
    +(save.id===disk.status.transactions.find(t=>t.status==="committed")?.id?button("disk-rollback-preview","Undo this save","history","",`data-value="${esc(save.id)}"`):"")
    +button("run","Check again","play","primary"));
  if (run.status==="completed"&&count) {
    const title=`${count} file${count===1?" was":"s were"} fixed`;
    if (run.application) return card("good",title,"These fixes are already in your workspace.",see);
    if (project()?.source!=="linked") return card("good",title,"This project was opened as a copy. Open its folder to save fixes back to it, or download them."+left,
      see+button("disk-link","Open its folder","folder","primary"));
    const save=savedBy(run), blocked=diskReason(run), folder=disk.status?.state;
    if (save) return saved(save,`${title}. Try your app, then check it again whenever you like.${left}`);
    if (blocked) return card("warn",title,blocked,see+(["changed_on_disk","snapshot_edited"].includes(folder)?button("disk-refresh","Read the folder again","history","primary")
      :folder==="recovery_required"?button("disk-recover","Recover interrupted change","alert","primary"):button("run","Start analysis","play","primary")));
    return card("good",title,`Look at ${count===1?"it":"them"}, then save to your folder.${left}`,see+button("disk-preview","Save to my folder","check","primary"));
  }
  if (run.status==="completed"&&!run.explained) return card("good","Nothing had to be changed",run.findings.length?`${run.findings.length} small thing${run.findings.length===1?"":"s"} may still deserve a look.`:run.unread?run.unread+".":run.untried?run.untried+". No problem was found in that part.":"Your code passed the checks.",
    button("see-findings","See the results","search"));
  if (["completed","needs_review"].includes(run.status)) {
    const found=run.explained||{title:"Needs your review",detail:"Some checks did not pass."};
    if (count) {
      const save=project()?.source==="linked"&&!diskReason(run);
      if (savedBy(run)) return saved(savedBy(run),`Something is left to look at. ${found.detail.replace(/[.]?$/,".")}`);
      return card("warn",`${count} file${count===1?"":"s"} changed · ${found.title.toLowerCase()}`,`${found.detail.replace(/[.]?$/,".")} ${run.unsavable}`.trim(),
        see+button("see-findings","See the results","search",save?"":"primary")+(save?button("disk-preview","Save to my folder","check","primary"):""));
    }
    return card("warn",found.title,found.detail.replace(/[.]?$/,"."),button("see-findings","See the results","search",found.fixable?"":"primary")
      +(found.fixable?button("run","Fix them","play","primary"):""));
  }
  if (run.status==="cancelled") return card("warn","Stopped",/closed/.test(run.events.at(-1)?.message)?run.events.at(-1).message:"Nothing was changed.",button("run","Start again","play","primary"));
  const reason=run.events.at(-1)?.message||"The analysis could not finish.";
  return card("bad","It could not finish",reason,/login|sign in/i.test(reason)?button("session","Sign in","check","primary"):button("run","Try again","play","primary"));
}

function runDialog() {
  if (!project()) {importDialog();return;}
  if (state.draft?.dirty) {toast("Save your changes before starting.",true);return;}
  const s=state.session;
  guide.notice=false;
  const choices=Object.entries(state.data.workflows).map(([key,title])=>`<label class="choice guide-choice">
    <input type="radio" name="workflow" value="${key}" ${key==="repair"?"checked":""}><span><strong>${esc(title)}</strong><small>${esc(WORKFLOW_HELP[key]||"")}</small></span></label>`).join("");
  modal("Start analysis",`Project: ${project().name}`,`<form id="run-form">
    <fieldset class="workflow-choices"><legend class="sr-only">What should it do?</legend><div class="choice-grid">${choices}</div></fieldset>
    <label class="field">Anything specific? <input name="goal" maxlength="1800" placeholder="Optional, e.g. fix the checkout total"></label>
    <div class="switches"><label class="switch"><input type="checkbox" name="model" role="switch" ${s.ai?"checked":""} ${s.signed_in?"":"disabled"}><span><strong>AI agents</strong><small id="ai-note"></small></span></label>
    ${s.container||s.signed_in&&!guide.usage.sign_in?"":button("sign-in",s.signed_in?"Use another token":"Sign in for AI","check","quiet")}
    <label class="switch"><input type="checkbox" name="tests" role="switch" ${s.docker_choice?"checked":""} ${s.container?"disabled":""}><span><strong>Run the project's own tests</strong><small id="tests-note">Checking Docker…</small></span></label></div>
    <details class="advanced"><summary>Advanced: choose the agents</summary><label class="field">Agents<input name="agents" placeholder="architecture,performance"></label></details>
    ${formEnd("Start analysis","play")}</form>`);
  explainAI();
  loadUsage();
  const form=get("#run-form"), id=state.projectId;
  form.addEventListener("change",event=>{
    if (event.target.name==="model") {guide.notice=false;explainAI();}
    if (event.target.name==="tests") event.target.dataset.touched="1";
  });
  // Docker can take long to answer. A closed window must not keep a connection busy.
  const stop=new AbortController();
  dialog.addEventListener("close",()=>stop.abort(),{once:true});
  api("/projects/"+id+"/tests",undefined,"GET",stop.signal).then(({ready,detail})=>{
    if (!form.isConnected) return;
    if (s.docker_choice==null&&!form.tests.dataset.touched) form.tests.checked=ready;
    get("#tests-note").textContent=detail;
  }).catch(error=>{if (form.isConnected) get("#tests-note").textContent=error.message;});
}

function explainAI(notice=false) {
  const form=get("#run-form"), note=get("#ai-note"), s=state.session;
  note.classList.toggle("warn",notice||form.model.checked&&!!guide.usage.error);
  note.textContent=notice?AI_NOTICE:!s.signed_in?(s.container?"Available in the desktop installation.":"OFF. The free local check still runs."):form.model.checked?guide.usage.error?guide.usage.error+" The free local check runs instead.":"ON. They review and fix the code, using your daily budget.":"OFF. Only the free local check runs.";
  form.querySelector('button[type="submit"]').innerHTML=icon("play")+(notice?" I agree, start":" Start analysis");
}

/* Returns false while the one-time notice is waiting for agreement. */
async function confirmRun(form) {
  const model=form.model.checked, s=state.session, choices={};
  if (model&&!s.notice&&!guide.notice) {guide.notice=true;explainAI(true);return false;}
  if (guide.notice) choices.notice=true;
  if (s.signed_in&&model!==s.ai) choices.ai=model;
  if (form.tests.dataset.touched) choices.docker=form.tests.checked;
  if (Object.keys(choices).length) await saveChoices(choices);
  return true;
}

function sessionSettings() {
  const s=state.session, tests=s.docker_choice==null?"auto":s.docker_choice?"on":"off";
  return `<div class="row"><div><h3>AI agents</h3><p>${s.signed_in?"They review and fix your code. It is sent to external AI services and uses your daily budget.":"Sign in with the token you were given to use them."}</p></div>${s.signed_in
      ?`<input type="checkbox" role="switch" id="choice-ai" aria-label="Use AI agents" ${s.ai?"checked":""}>`:button("session","Sign in","check","primary")}</div>
    <div class="row"><div><h3>Your project's tests</h3><p>They run in an isolated Docker sandbox, before and after the changes.</p></div>
      <select id="choice-docker" aria-label="Run the project's tests">${[["auto","When Docker is ready"],["on","Always"],["off","Never"]].map(([key,label])=>`<option value="${key}" ${tests===key?"selected":""}>${label}</option>`).join("")}</select></div>
    <div class="row"><div><h3>Account</h3><p>${s.signed_in?`Signed in${guide.usage.name||s.name?" as "+esc(guide.usage.name||s.name):""}. ${guide.usage.error?`<strong>${esc(guide.usage.error)}</strong>`:guide.usage.budget!=null?`The account is active: ${guide.usage.used} of ${guide.usage.quota} AI runs today.`:""}`:"Not signed in."}</p></div>${s.signed_in&&!s.container?`<div class="hero-actions">${button("sign-in","Use another token","check")}${button("sign-out","Sign out","arrow")}</div>`:""}</div>${s.container?"":`
    <div class="row"><div><h3>New versions</h3><p>Once a day, the app reads the newest version number from pypi.org. It sends nothing about you or your code, and it never updates by itself.</p></div>
      <input type="checkbox" role="switch" id="choice-updates" aria-label="Tell me about new versions" ${s.updates?"checked":""}></div>`}`;
}

document.addEventListener("change",event=>{
  if (event.target.id==="choice-updates") saveChoices({updates:event.target.checked}).then(()=>{loadNews();toast("Saved.");}).catch(error=>toast(error.message,true));
  if (event.target.id==="choice-ai") saveChoices({ai:event.target.checked}).then(()=>toast(state.session.ai?"AI agents are on.":"AI is off. Only the free local check runs.")).catch(error=>toast(error.message,true));
  else if (event.target.id==="choice-docker") saveChoices({docker:{auto:null,on:true,off:false}[event.target.value]}).then(()=>toast("Saved.")).catch(error=>toast(error.message,true));
});

async function guideAction(action) {
  if (action==="update-later") {
    guide.later=guide.newer.version;
    return paintNews();
  }
  if (action==="update-copy") {
    return navigator.clipboard.writeText(guide.newer.command).then(()=>toast("Copied."),()=>toast("Select the command, then copy it with Ctrl C.",true));
  }
  if (action==="sign-in") return signInDialog();
  if (action==="sign-out") return signOut();
  if (action==="session") {
    if (!state.session.signed_in||state.session.ai&&guide.usage.sign_in) return signInDialog();
    dialog.close();
    return route("settings");
  }
  if (action==="stay-local") {
    await saveChoices({ai:false});
    dialog.close();
    return render();
  }
  state.evidence={"see-changes":"changes","see-findings":"findings","see-checks":"checks"}[action];
  render();
  get(".evidence")?.scrollIntoView({behavior:"smooth",block:"start"});
}
