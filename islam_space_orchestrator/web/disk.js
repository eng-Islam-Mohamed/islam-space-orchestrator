"use strict";
/* Linked-folder disk actions. Shares helpers from app.js. The session token lives in memory only. */

const disk = {token:null, expires:0, status:null, project:null, next:null};

function diskPaired() { return Boolean(disk.token) && Date.now() < disk.expires; }

async function diskStatus(force=false) {
  if (!state.projectId) {disk.status=null;disk.project=null;return null;}
  if (force || disk.project!==state.projectId) {
    disk.project=state.projectId;
    try {disk.status=await api("/workspace/projects/"+state.projectId);}
    catch (error) {disk.status={state:"unknown",label:"Unavailable",detail:error.message,eligible:false};}
  }
  return disk.status;
}

function diskBadge() {
  const s=disk.status;
  return s ? `<span class="badge disk-state ${esc(s.state)}" title="${esc(s.detail)}">${icon("folder")}${esc(s.label)}</span>` : "";
}

/* The save of this run, unless it was undone. */
const savedBy = run => disk.status?.transactions?.find(t=>t.run_id===run.id&&t.kind==="write"&&t.status==="committed"&&!t.rolled_back);

function diskReason(run) {
  const s=disk.status;
  if (!s || s.state==="snapshot_only") return "This project was opened as a copy. Open its folder to save fixes back.";
  if (s.state!=="linked") return s.label+". "+s.detail;
  if (savedBy(run)) return "These fixes are already in your folder.";
  if (run.status!=="completed") return "Only a finished analysis that passed its checks can be saved.";
  if (run.application) return "These fixes were kept in the workspace. Start a new analysis to save to your folder.";
  if (run.base_version!==s.revision) return "Your folder changed since this analysis. Start a new one to save fixes.";
  if (!run.changes.length) return "This analysis has no changes to save.";
  return "";
}

function diskGroup(run) {
  const s=disk.status, reason=diskReason(run);
  const extra=[];
  extra.push(button("disk-link",!s || s.state==="snapshot_only"?"Open its folder":"Open another folder","plus",!s || s.state==="snapshot_only"?"":"quiet"));
  if (s && ["changed_on_disk","snapshot_edited"].includes(s.state)) extra.push(button("disk-refresh","Read the folder again","history"));
  if (s?.state==="recovery_required") extra.push(button("disk-recover","Recover interrupted change","alert","danger"));
  if (s?.transactions?.length) extra.push(button("disk-history","Past saves","history","quiet"));
  return `<div class="action-group disk-group" role="group" aria-labelledby="disk-label">
    <span class="group-label" id="disk-label">${icon("folder")}Your folder ${diskBadge()}</span>
    ${button("disk-preview","Save to my folder","check",reason?"":"primary",reason?'disabled aria-describedby="disk-reason"':"")}
    ${extra.join("")}${reason?`<span class="note" id="disk-reason">${esc(reason)}</span>`:""}</div>`;
}

function diffBlock(op) {
  return `<details class="patch"><summary class="mono">${esc(op.kind)} · ${esc(op.path)}</summary>
    <pre aria-label="Unified diff for ${esc(op.path)}">${op.diff.trimEnd().split("\n").map(line=>`<span class="${line.startsWith("+")?"add":line.startsWith("-")?"del":line.startsWith("@")?"hunk":""}">${esc(line)}</span>`).join("")}</pre></details>`;
}

function previewBody(p) {
  const rows=p.operations.map(op=>`<tr><td>${badge(op.kind)}</td><td class="mono">${esc(op.path)}</td><td class="add">+${op.added}</td><td class="del">-${op.removed}</td></tr>`).join("");
  const checks=(p.checks||[]).map(c=>`<li>${badge(c.status)} <span class="mono">${esc(c.name)}</span></li>`).join("");
  return `<div class="disk-preview">
    <p class="disk-destination">Destination <strong class="mono">${esc(p.root)}</strong></p>
    <div class="scroll"><table class="disk-table"><thead><tr><th>Action</th><th>Path</th><th>Added</th><th>Removed</th></tr></thead><tbody>${rows}</tbody></table></div>
    ${p.operations.map(diffBlock).join("")}
    ${checks?`<h3>Checks on these exact files</h3><ul class="disk-checks">${checks}</ul>`:""}
    ${p.gate?`<p class="mono">Quality ${esc(p.gate.after)}/100 · Gate ${p.gate.passed?"PASS":"HOLD"} · ${p.functional?"Isolated test suite":"Syntax checks only"}</p>`:""}
    ${p.blockers.length?`<div class="disk-blockers" role="alert"><strong>Saving is blocked</strong><ul>${p.blockers.map(b=>`<li>${esc(b)}</li>`).join("")}</ul></div>`:""}
    ${(p.notes||[]).map(n=>`<p class="note">${esc(n)}</p>`).join("")}
    <p class="note">Preview ${esc(p.id)} expires at ${esc(new Date(p.expires).toLocaleTimeString())}. Nothing on disk has changed.</p></div>`;
}

function confirmForm(p) {
  return `<form id="disk-confirm" data-preview="${esc(p.id)}" data-kind="${esc(p.op)}">
    <label class="check-option"><input type="checkbox" name="saved" required ${p.eligible?"":"disabled"}>I saved or closed these files in my editor</label>
    <p class="form-error" role="alert"></p>
    <div class="dialog-foot disk-foot">
      <button type="button" class="button" data-action="dismiss" id="disk-cancel">Cancel</button>
      <button type="submit" class="button ${p.op==="write"?"primary":"danger"}" ${p.eligible?"":"disabled"}>${icon(p.op==="write"?"check":"history")} ${esc(p.confirmation)}</button>
    </div></form>`;
}

function showPreview(p) {
  const title=p.op==="write"?"Save to my folder":"Undo the last save";
  const detail=p.op==="write"?"Look at every file first. Nothing is written until you press the button below.":"Restore the files exactly as they were before this change.";
  modal(title,detail,previewBody(p)+confirmForm(p));
  disk.previews=disk.previews||{};
  disk.previews[p.id]=p;
  get("#disk-cancel")?.focus();
}

function pairDialog(next) {
  disk.next=next;
  modal("Allow saving to your folders","This keeps other people and web pages from changing your files. You do it once per visit.",`
    <p>Run this in a terminal on this computer, then type the code it shows. The code works once, for 15 minutes.</p>
    <pre class="mono disk-command">islam space orchestrator workspace pair</pre>
    <form id="pair-form"><label class="field">Code from the terminal<input name="code" autocomplete="off" spellcheck="false" required maxlength="20" placeholder="ABCDE-12345"></label>
    ${formEnd("Allow saving","check")}</form>`);
  get("#pair-form input")?.focus();
}

async function withSession(next) {
  if (diskPaired()) return next();
  pairDialog(next);
}

function transactionDialog(tx) {
  const committed=tx.status==="committed";
  modal(committed?(tx.kind==="write"?"Saved to your folder":"The last save was undone"):"Saving: "+pretty(tx.status),
    "Reference "+tx.id,`<div class="row-list">${tx.operations.map(op=>`<div class="row"><span class="mono">${esc(op.path)}</span>${badge(op.kind)}</div>`).join("")}</div>
    <p class="note">${committed?(tx.kind==="write"?"Every file was checked after saving. You can undo this at any time.":"Your files are back as they were."):"Review the reported files before continuing."}</p>
    <div class="dialog-foot">${committed&&tx.kind==="write"?button("disk-rollback-preview","Undo this save","history","",`data-value="${esc(tx.id)}"`):""}
    ${button("dismiss","Close","")}</div>`);
  get("#modal-content [data-action]")?.focus();
}

async function historyDialog() {
  const items=await api("/workspace/projects/"+state.projectId+"/history");
  const latest=items.find(item=>item.status==="committed");
  modal("Saves to your folder","Every save can be undone, starting from the newest.",`<div class="row-list">${items.map(item=>`
    <div class="row"><div><h3 class="mono">${esc(item.id)} · ${esc(item.kind)}</h3><p>${esc(new Date(item.created).toLocaleString())} · ${item.files.length} file${item.files.length===1?"":"s"}${item.rolled_back?" · undone":""}</p></div>
    <div>${badge(item.status)}${item===latest&&item.kind==="write"&&!item.rolled_back?button("disk-rollback-preview","Undo","history","quiet",`data-value="${esc(item.id)}"`):""}</div></div>`).join("")||empty("Nothing has been saved yet.")}</div>`);
}

function linkDialog(found=null) {
  const summary=found?`<div class="disk-preview"><p class="disk-destination">Folder <strong class="mono">${esc(found.root)}</strong></p>
    <p>${found.files} file${found.files===1?"":"s"} to check. Opening it only reads; nothing is written.</p>
    ${found.skipped.length?`<details class="patch"><summary>${found.skipped.length} ${found.skipped.length===1?"file":"files"} skipped</summary><pre>${found.skipped.slice(0,40).map(s=>esc(s.path+"  ("+s.reason+")")).join("\n")}</pre></details>`:""}</div>`:"";
  modal("Open a folder with saving","Fixes can be saved back into this folder after you approve them.",`
    <form id="link-form" data-root="${esc(found?.root||"")}"><label class="field">Folder on this computer<input name="path" required spellcheck="false" autocomplete="off"
      value="${esc(found?.root||"")}" placeholder="D:\\Projects\\my-shop" ${found?"readonly":""}></label>${summary}
    ${formEnd(found?"Open "+esc(found.name):"Check folder",found?"folder":"search")}</form>`);
  get("#link-form input")?.focus();
}

async function afterDisk() {
  await diskStatus(true);
  await refresh(true);
  render();
}

async function diskAction(action, value) {
  if (action==="disk-link") return withSession(async()=>linkDialog());
  if (action==="disk-history") return historyDialog();
  if (action==="disk-preview") return withSession(async()=>{
    toast("Checking these exact files again. This can take a moment.");
    showPreview(await api("/workspace/previews",{run_id:state.run.id}));
  });
  if (action==="disk-rollback-preview") return withSession(async()=>showPreview(await api("/workspace/rollback-previews",{transaction_id:value})));
  if (action==="disk-refresh") return withSession(async()=>{
    const replace=disk.status?.state==="snapshot_edited";
    if (replace && !window.confirm("Replace snapshot edits with the folder contents? Export a patch first if you need them.")) return;
    await api("/workspace/projects/"+state.projectId+"/refresh",{replace_snapshot:replace});
    toast("Read the folder again.");await afterDisk();
  });
  if (action==="disk-recover") return withSession(async()=>{
    const result=await api("/workspace/projects/"+state.projectId+"/recover",{});
    toast(result.status.state==="linked"?"Interrupted change undone. Original files restored.":"Some files need review: "+result.status.detail, result.status.state!=="linked");
    await afterDisk();
  });
}

async function diskSubmit(form) {
  const errorBox=form.querySelector(".form-error");
  if (form.id==="pair-form") {
    const result=await api("/workspace/session",{code:String(new FormData(form).get("code")).trim()});
    disk.token=result.token;disk.expires=Date.now()+result.expires_in*1000-5000;
    dialog.close();toast("Saving to your folders is allowed for 15 minutes.");
    const next=disk.next;disk.next=null;
    if (next) await next();
    return;
  }
  if (form.id==="link-form") {
    const path=String(new FormData(form).get("path")).trim();
    if (!form.dataset.root) return linkDialog(await api("/workspace/inspections",{path}));
    const status=await api("/workspace/links",{path:form.dataset.root});
    dialog.close();
    toast(status.existing?"You opened this folder before. Switched to it.":"Opened "+status.name+". Press Start analysis when you are ready.");
    await refresh(true);
    await switchProject(status.project_id);
    return;
  }
  const preview=disk.previews[form.dataset.preview];
  errorBox.textContent="";
  const route=form.dataset.kind==="write"?"/workspace/commits":"/workspace/rollbacks";
  const tx=await api(route,{preview_id:preview.id,confirm:preview.confirmation});
  await afterDisk();
  transactionDialog(tx);
}

function diskError(error) {
  if (/Pair this dashboard|pairing code|origin/i.test(error.message)) {disk.token=null;disk.expires=0;}
  return error;
}
