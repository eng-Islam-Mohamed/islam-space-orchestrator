async function missionStudio(el,base,bind){
 const endpoint=base+'/missions',btn=labButton,find=s=>el.querySelector(s);
 async function paint(){
 const records=await api(endpoint,{});
 el.innerHTML=`<div class="labgrid"><div><div class="legend">MISSION LOG / ${records.length}</div>${records.map(m=>`<article><small>${esc(m.status)} · ${esc(m.id)} / REV ${m.version}</small><h2>${esc(m.goal)}</h2><p>${esc(m.reason)}</p><p>${esc(m.plan.nodes.map(n=>n.stage).join(' → '))}</p>
 <p>${esc(m.scope)} · ${m.tests?'Docker requested':'Syntax checks'} · ${m.cost===0?'Local / $0':'Hosted / final price unknown'}</p>
 <p>${esc(m.evidence?.languages?.join(' · '))} · ${m.evidence?.files||0} files · ${m.evidence?.links||0} links · ${m.evidence?.cycles||0} cycles</p>
 ${m.planner?`<p>AI plan · $${Number(m.planner.cost).toFixed(6)} · Total $${Number(m.actual_cost).toFixed(6)}</p>`:''}
 <p>Limits · ${m.limits?.seconds ? m.limits.seconds+'s active' : 'No deadline'} · ${m.calls_used||0} / ${m.limits?.calls??'—'} requests · ${m.plan.max_attempts} attempts</p>
 <p>Protected · ${esc(m.protected?.join(', ')||'None')} · ${esc(m.criteria)}</p>
 <p>Focus · ${esc(m.focus.join(', '))}</p><p>New files · ${esc(m.outputs.join(', ')||'Review proposals after run')}</p>
 <p>Decisions at planning · ${esc(m.memory.map(i=>i.text).join(' · ')||'None')}</p>
 <details><summary>Plan and checkpoints</summary><pre>${esc(JSON.stringify({history:m.history,evidence:m.evidence,reasons:m.stage_reasons,delta:m.delta,checkpoints:m.checkpoints,metrics:m.metrics,cost:m.actual_cost},null,2))}</pre><textarea aria-label="Plan JSON" id="p${m.id}">${esc(JSON.stringify(m.plan,null,2))}</textarea>${m.status==='awaiting_approval'&&!m.replans?btn('edit:'+m.id,'Save revised plan'):''}</details>
 <div class="tools">${m.status==='awaiting_approval'?btn('approve:'+m.id,'Approve saved plan',true)+btn('reject:'+m.id,'Reject'):m.run_id?btn('resume:'+m.id,m.pause?'Resume verification':'Check progress')+btn('open:'+m.run_id,'Open evidence',true):''}</div>${m.status==='review'?btn('discard:'+m.id,'Discard candidate')+(!m.replans&&m.recipe==='analysis'&&m.plan.mode==='local'?btn('replan:'+m.id,'Replan from findings'):''):''}</article>`).join('')||empty('Create a plan to review its scope.')}</div>
 <aside><h2>New mission</h2><textarea id="goal-lab" placeholder="Describe the goal"></textarea>${labSelect('recipe',['analysis','inventory','notifications','autonomous'])}
 <p>Autonomous uses paid planning batches now. Select Hosted analysis and review the proposed files before approving more calls.</p><p>Inventory writes a file list. Notifications adds a standalone Python inbox, tests and documentation. Both templates run locally.</p>
 <label>Active seconds <input id="duration" type="number" min="1" placeholder="No deadline"></label>
 <label>Hosted request limit <input id="call-count" type="number" min="0" placeholder="Account limits"></label>
 <label><input id="remote" type="checkbox"> Hosted analysis · sends eligible code</label><label><input id="pause" type="checkbox"> Pause before verification (local)</label><label><input id="suite" type="checkbox"> Docker tests</label>
 ${btn('create','Plan only',true)}<p>Approval starts a run. Review and apply the diff separately.</p></aside></div>`
 }
 await paint();
 bind(async a=>{
   const [op,key]=a.split(':');
   if(state.draft?.dirty)throw Error('Save Code Studio edits first.');
   if(op==='open'){state.run=await api('/runs/'+key);return route('overview')}
   const data={op,key};
   if(op==='create')Object.assign(data,{seconds:find('#duration').value===''?null:Number(find('#duration').value),calls:find('#call-count').value===''?null:Number(find('#call-count').value),goal:find('#goal-lab').value,recipe:find('#recipe').value,pause:find('#pause').checked,tests:find('#suite').checked,model:find('#remote').checked});
   if(op==='create'&&data.recipe==='autonomous'&&!confirm('Send eligible code for paid planning batches now?'))return;
   if(op==='edit')data.plan=JSON.parse(find('#p'+key).value);
   if(op==='discard'&&!confirm('Discard this proposal and block application?'))return;
   if(op==='approve'&&!confirm('Run the saved plan now? Hosted plans can use budget.'))return;
   await api(endpoint,data);await paint()
 })
}
