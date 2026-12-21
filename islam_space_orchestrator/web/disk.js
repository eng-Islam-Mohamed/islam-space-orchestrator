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

function diskReason(run) {
  const s=disk.status;
  if (!s || s.state==="snapshot_only") return "Imported snapshots never write to disk. Link a local folder first.";
  if (s.state!=="linked") return s.label+". "+s.detail;
  if (run.status!=="completed") return "Only a completed, verified run can be written to disk.";
  if (run.application) return "This run was applied to the snapshot. Start a fresh run to write to disk.";
  if (run.base_version!==s.revision) return "The linked folder moved to a newer revision. Start a fresh run to write to disk.";
  if (!run.changes.length) return "This run has no proposed changes.";
  return "";
}

function diskGroup(run) {
  const s=disk.status, reason=diskReason(run);
  const extra=[];
  extra.push(button("disk-link",!s || s.state==="snapshot_only"?"Link local folder":"Link another folder","plus",!s || s.state==="snapshot_only"?"":"quiet"));
  if (s && ["changed_on_disk","snapshot_edited"].includes(s.state)) extra.push(button("disk-refresh","Refresh link","history"));
  if (s?.state==="recovery_required") extra.push(button("disk-recover","Recover interrupted change","alert","danger"));
  if (s?.transactions?.length) extra.push(button("disk-history","Disk history","history","quiet"));
  return `<div class="action-group disk-group" role="group" aria-labelledby="disk-label">
    <span class="group-label" id="disk-label">${icon("folder")}Linked folder ${diskBadge()}</span>
    ${button("disk-preview","Preview changes on disk","search",reason?"":"primary",reason?'disabled aria-describedby="disk-reason"':"")}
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
    ${checks?`<h3>Checks on the exact candidate</h3><ul class="disk-checks">${checks}</ul>`:""}
    ${p.gate?`<p class="mono">Quality ${esc(p.gate.after)}/100 · Gate ${p.gate.passed?"PASS":"HOLD"} · ${p.functional?"Isolated test suite":"Syntax checks only"}</p>`:""}
    ${p.blockers.length?`<div class="disk-blockers" role="alert"><strong>Write blocked</strong><ul>${p.blockers.map(b=>`<li>${esc(b)}</li>`).join("")}</ul></div>`:""}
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
  const title=p.op==="write"?"Preview changes on disk":"Preview disk rollback";
  const detail=p.op==="write"?"Review every file before writing to the linked folder.":"Restore the files exactly as they were before this change.";
  modal(title,detail,previewBody(p)+confirmForm(p));
  disk.previews=disk.previews||{};
  disk.previews[p.id]=p;
  get("#disk-cancel")?.focus();
}

function pairDialog(next) {
  disk.next=next;
  modal("Pair this dashboard","Disk actions need a one-time code from a trusted terminal.",`
    <p>Run this in a terminal on this computer, then enter the code. The code works once and expires in 15 minutes.</p>
    <pre class="mono disk-command">islam space orchestrator workspace pair</pre>
    <form id="pair-form"><label class="field">Pairing code<input name="code" autocomplete="off" spellcheck="false" required maxlength="20" placeholder="ABCDE-12345"></label>
    ${formEnd("Unlock disk actions","check")}</form>`);
  get("#pair-form input")?.focus();
}

async function withSession(next) {
  if (diskPaired()) return next();
  pairDialog(next);
}

function transactionDialog(tx) {
  const committed=tx.status==="committed";
  modal(committed?(tx.kind==="write"?"Written to disk":"Rollback complete"):"Disk change "+pretty(tx.status),
    "Transaction "+tx.id,`<div class="row-list">${tx.operations.map(op=>`<div class="row"><span class="mono">${esc(op.path)}</span>${badge(op.kind)}</div>`).join("")}</div>
    <p class="note">${committed?"Every file was verified on disk and the snapshot now matches the folder.":"Review the reported files before continuing."}</p>
    <div class="dialog-foot">${committed&&tx.kind==="write"?button("disk-rollback-preview","Preview disk rollback","history","",`data-value="${esc(tx.id)}"`):""}
    ${button("dismiss","Close","")}</div>`);
  get("#modal-content [data-action]")?.focus();
}

async function historyDialog() {
  const items=await api("/workspace/projects/"+state.projectId+"/history");
  const latest=items.find(item=>item.status==="committed");
  modal("Disk history","Transactions for the linked folder. Restore points are kept.",`<div class="row-list">${items.map(item=>`
    <div class="row"><div><h3 class="mono">${esc(item.id)} · ${esc(item.kind)}</h3><p>${esc(new Date(item.created).toLocaleString())} · ${item.files.length} files${item.rolled_back?" · rolled back":""}</p></div>
    <div>${badge(item.status)}${item===latest&&item.kind==="write"&&!item.rolled_back?button("disk-rollback-preview","Preview rollback","history","quiet",`data-value="${esc(item.id)}"`):""}</div></div>`).join("")||empty("No disk changes yet.")}</div>`);
}

function linkDialog(found=null) {
  const summary=found?`<div class="disk-preview"><p class="disk-destination">Folder <strong class="mono">${esc(found.root)}</strong></p>
    <p>${found.files} supported files. Linking reads files only; it never writes.</p>
    ${found.skipped.length?`<details class="patch"><summary>${found.skipped.length} ${found.skipped.length===1?"file":"files"} skipped</summary><pre>${found.skipped.slice(0,40).map(s=>esc(s.path+"  ("+s.reason+")")).join("\n")}</pre></details>`:""}</div>`:"";
  modal("Link local folder","The local engine reads this folder on this computer. Uploads, ZIPs and Git URLs stay snapshot only.",`
    <form id="link-form" data-root="${esc(found?.root||"")}"><label class="field">Absolute folder path<input name="path" required spellcheck="false" autocomplete="off"
      value="${esc(found?.root||"")}" placeholder="D:\\Projects\\my-shop" ${found?"readonly":""}></label>${summary}
    ${formEnd(found?"Link "+esc(found.name):"Check folder",found?"folder":"search")}</form>`);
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
    toast("Verifying the exact candidate. This can take a moment.");
    showPreview(await api("/workspace/previews",{run_id:state.run.id}));
  });
  if (action==="disk-rollback-preview") return withSession(async()=>showPreview(await api("/workspace/rollback-previews",{transaction_id:value})));
  if (action==="disk-refresh") return withSession(async()=>{
    const replace=disk.status?.state==="snapshot_edited";
    if (replace && !window.confirm("Replace snapshot edits with the folder contents? Export a patch first if you need them.")) return;
    await api("/workspace/projects/"+state.projectId+"/refresh",{replace_snapshot:replace});
    toast("Link refreshed from the folder.");await afterDisk();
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
    dialog.close();toast("Disk actions unlocked for 15 minutes.");
    const next=disk.next;disk.next=null;
    if (next) await next();
    return;
  }
  if (form.id==="link-form") {
    const path=String(new FormData(form).get("path")).trim();
    if (!form.dataset.root) return linkDialog(await api("/workspace/inspections",{path}));
    const status=await api("/workspace/links",{path:form.dataset.root});
    dialog.close();
    toast(status.existing?"This folder was already linked. Switched to it.":"Linked "+status.name+". Start a run, then preview it on disk.");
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
