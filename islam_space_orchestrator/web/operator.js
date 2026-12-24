const $=s=>document.querySelector(s),panel=$('section');
let key='',sort='name',filter='';
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const btn=(op,label,name='')=>`<button data-op="${op}" data-name="${esc(name)}">${label}</button>`;
async function call(op,name,value){
 const r=await fetch('/control',{method:'POST',headers:{'Content-Type':'application/json','X-Operator':key},body:JSON.stringify({op,name,value})});
 const d=await r.json();if(!r.ok)throw Object.assign(Error(d.error==='operator_session_required'?'This session has ended or the code is wrong. Run islam admin web again if needed.':d.error),{locked:r.status===403});return d
}
async function refresh(){
 const requestKey=key,d=await call('users'),log=await call('logs');if(!key||key!==requestKey)return;
 $('form').hidden=true;panel.hidden=false;$('#error').textContent='';
 $('#stamp').textContent='UTC / '+new Date().toISOString().slice(11,19);
 if(filter){
   d.users=d.users.filter(u=>u.name===filter);
   log.events=log.events.filter(e=>e.target===filter);
 }
 panel.innerHTML=`<div class="actions">${btn('refresh','Refresh')}${btn('filter',filter?'Clear filter':'Filter account')}${btn('global','Daily ceiling')}${btn(d.enabled?'shutdown':'resume',d.enabled?'Pause requests':'Resume requests')}${btn('lock','Lock')}</div>
 <small>${d.demo?'LOCAL TEST FIXTURE · ':''}${d.local?'LOCAL ACCESS · OFFLINE ENGINE':'HOSTED AI'} / ${d.enabled&&d.configured?'ACTIVE':'OFFLINE'}</small>
 <h1>$${Number(d.spent).toFixed(5)} <span>of $${Number(d.daily).toFixed(2)} today</span></h1>
 <progress value="${Number(d.spent)}" max="${Number(d.daily)||1}"></progress>
 <h2>${filter?"Filtered accounts":"Accounts"} · ${d.users.length}</h2><div class="scroll"><table><thead><tr><th>${btn('name','Account ↕')}</th><th>Status</th><th>${btn('used','Runs ↕')}</th><th>USD incl. holds</th><th>Last UTC</th><th>Controls</th></tr></thead><tbody>
 ${d.users.sort((a,b)=>sort==='used'?b.used-a.used:a.name.localeCompare(b.name)).map(u=>`<tr><td>${esc(u.name)}<br><small>${esc(u.role)}</small></td><td>${esc(u.status)}</td><td>${esc(u.used)} / ${esc(u.quota)}</td><td>${Number(u.spent).toFixed(5)} / ${Number(u.budget).toFixed(3)}</td><td>${esc(u.seen?.slice(11,19)||'—')}</td><td>${u.role==='admin'||u.status==='revoked'?'—':[u.status==='pending'?'approve':'limit','budget',u.status==='banned'?'unban':'ban','revoke'].map(a=>btn(a,a,u.name)).join(' ')}</td></tr>`).join('')}</tbody></table></div>
  ${(d.local||d.policies)?d.users.filter(u=>u.role!=='admin'&&u.status!=='revoked').map(u=>`<h2>${esc(u.name)} · Policy</h2><p>Month ${u.month_used} / ${u.monthly??'∞'} &nbsp; · &nbsp; Lifetime ${u.total} / ${u.lifetime??'∞'} &nbsp; · &nbsp; Devices ${u.sessions} / ${u.devices??'legacy'} &nbsp; · &nbsp; Holds ${u.holds} &nbsp; · &nbsp; Expires ${esc(u.expiry||'never')}</p>${['monthly','lifetime','expiry','devices','disconnect'].map(op=>btn(op,op,u.name)).join(' ')}${u.labels.map(label=>`<button data-op="end-session" data-name="${esc(u.name)}" data-session="${esc(label)}">End ${esc(label)}</button>`).join('')}`).join(''):'<p>Private terminal only · islam admin create-user NAME / invite NAME / rotate NAME. Extended session policies unavailable on this gateway.</p>'}
 <h2>Activity</h2>${log.events.map(e=>`<article>${esc(e.at?.slice(0,19))} &nbsp; ${esc(e.actor)} → ${esc(e.target||'global')} &nbsp; ${esc(e.action)} &nbsp; ${esc(e.amount??e.cost)}</article>`).join('')}`;
}
function fail(e){$('#error').textContent=e.message;panel.hidden=true;panel.replaceChildren();$('form').hidden=false;key='';filter=''}
$('form').onsubmit=e=>{e.preventDefault();key=$('input').value.trim();$('input').value='';refresh().catch(fail)};
panel.onclick=async e=>{
 const {op,name}=e.target.dataset;if(!op)return;
 try{
 if(op==='filter')filter=filter?'':prompt('Exact account name')?.trim()||'';
 else if(['name','used'].includes(op))sort=op;
 else if(op!=='refresh'){
  let value=e.target.dataset.session;
  if(['monthly','lifetime','expiry','devices'].includes(op)){
   const raw=prompt(op+' / '+(op==='expiry'?'ISO timestamp with timezone or never':op==='devices'?'Number of devices (resets sessions)':'Integer or unlimited'))?.trim();if(!raw)return;
   value=op==='expiry'||raw==='unlimited'?raw:Number(raw);
   if(op==='devices'||op==='expiry')if(!confirm('Existing sessions will close. Continue?'))return
  }
  if(['approve','budget','limit','global'].includes(op)){
   const raw=prompt(op+' '+name+' / daily value');if(!raw?.trim())return;value=Number(raw)
  }
  if(op!=='lock'&&!confirm(`Confirm ${op} ${name} ${value??''}?`))return;
  await call(op,name,value);if(op==='lock')return fail(Error('Session ended. Restart from the terminal.'))
 }
 await refresh()
 }catch(err){if(err.locked)fail(err);else $('#error').textContent=err.message}
};
setInterval(()=>{if(key&&!panel.hidden)refresh().catch(e=>e.locked?fail(e):$('#error').textContent=e.message)},30000);
