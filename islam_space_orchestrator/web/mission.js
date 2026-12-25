async function missionStudio(el,base,bind){
 const endpoint=base+'/missions',btn=labButton,find=s=>el.querySelector(s);
 async function paint(){
 const records=await api(endpoint,{});
 el.innerHTML=`<div class="labgrid"><div><div class="legend">PLANS / ${records.length}</div>${records.map(m=>`<article><small>${esc(pretty(m.status))} · ${esc(m.id)} / REV ${m.version}</small><h2>${esc(m.goal)}</h2><p>${esc(m.reason)}</p><p>${esc(m.plan.nodes.map(n=>n.stage).join(' → '))}</p>
 <p>${esc(m.scope)} · ${m.tests?'Docker requested':'Syntax checks'} · ${m.cost===0?'Local / $0':'Hosted / final price unknown'}</p>
 <p>${esc(m.evidence?.languages?.join(' · '))} · ${m.evidence?.files||0} files · ${m.evidence?.links||0} links · ${m.evidence?.cycles||0} cycles</p>
 ${m.planner?`<p>AI plan · $${Number(m.planner.cost).toFixed(6)} · Total $${Number(m.actual_cost).toFixed(6)}</p>`:''}
 <p>Limits · ${m.limits?.seconds ? m.limits.seconds+'s active' : 'No deadline'} · ${m.calls_used||0} / ${m.limits?.calls??'—'} requests · ${m.plan.max_attempts} attempts</p>
 <p>Protected · ${esc(m.protected?.join(', ')||'None')} · ${esc(m.criteria)}</p>
 <p>Focus · ${esc(m.focus.join(', '))}</p><p>New files · ${esc(m.outputs.join(', ')||'Review proposals after run')}</p>
 <p>Decisions at planning · ${esc(m.memory.map(i=>i.text).join(' · ')||'None')}</p>
 <details><summary>Plan and checkpoints</summary><pre>${esc(JSON.stringify({history:m.history,evidence:m.evidence,reasons:m.stage_reasons,delta:m.delta,checkpoints:m.checkpoints,metrics:m.metrics,cost:m.actual_cost},null,2))}</pre><textarea aria-label="Plan JSON" id="p${m.id}">${esc(JSON.stringify(m.plan,null,2))}</textarea>${m.status==='awaiting_approval'&&!m.replans?btn('edit:'+m.id,'Save revised plan'):''}</details>
 <div class="tools">${m.status==='awaiting_approval'?btn('approve:'+m.id,'Approve and build',true)+btn('reject:'+m.id,'Reject'):m.run_id?btn('resume:'+m.id,m.pause?'Resume verification':'Check progress')+btn('open:'+m.run_id,'See the results',true):''}</div>${m.status==='review'?btn('discard:'+m.id,'Discard')+(!m.replans&&m.recipe==='analysis'&&m.plan.mode==='local'?btn('replan:'+m.id,'Replan from findings'):''):''}</article>`).join('')||empty('Nothing here yet. Describe a feature to get a plan.')}</div>
 <aside><h2>New feature</h2><textarea id="goal-lab" aria-label="What should be built?" placeholder="e.g. Add a discount code to the checkout"></textarea>${labSelect('recipe',[['autonomous','Build what I describe (AI)'],['analysis','Check and fix my code'],['notifications','Template: notification inbox (free)'],['inventory','Template: list of my files (free)']],aiReady()?'autonomous':'analysis')}
 <label><input id="remote" type="checkbox" ${aiReady()?'checked disabled':''}> AI agents · sends your code, uses your budget</label><label><input id="suite" type="checkbox"> Run the project's own tests (Docker)</label>
 <details class="advanced"><summary>Advanced limits</summary><label>Time limit in seconds <input id="duration" type="number" min="1" placeholder="No limit"></label>
 <label>AI request limit <input id="call-count" type="number" min="0" placeholder="Account limits"></label>
 <label><input id="pause" type="checkbox"> Pause before checking (free runs only)</label></details>
 ${btn('create','Make a plan',true)}<p>You see the plan first. Nothing is built until you approve it, and nothing is saved until you check it.</p></aside></div>`
 }
 await paint();
 // Templates are free and local, and building from a description always needs AI.
 el.addEventListener('change',event=>{
  if(event.target.id!=='recipe')return;
  const recipe=event.target.value,remote=find('#remote');
  remote.disabled=recipe!=='analysis';
  remote.checked=recipe==='autonomous'||(recipe==='analysis'&&aiReady());
 });
 bind(async a=>{
   const [op,key]=a.split(':');
   if(state.draft?.dirty)throw Error('Save your code edits first.');
   if(op==='open'){state.run=await api('/runs/'+key);return route('overview')}
   const data={op,key};
   if(op==='create')Object.assign(data,{seconds:find('#duration').value===''?null:Number(find('#duration').value),calls:find('#call-count').value===''?null:Number(find('#call-count').value),goal:find('#goal-lab').value,recipe:find('#recipe').value,pause:find('#pause').checked,tests:find('#suite').checked,model:find('#remote').checked});
   if(op==='create'&&data.model){if(!state.session?.signed_in||guide.usage.sign_in)return signInDialog();if(guide.usage.error)throw Error(guide.usage.error)}
   if(op==='create'&&data.recipe==='autonomous'&&!confirm('Send your code to the AI now to make a plan? It uses your budget.'))return;
   if(op==='edit')data.plan=JSON.parse(find('#p'+key).value);
   if(op==='discard'&&!confirm('Discard this result? It can no longer be saved.'))return;
   if(op==='approve'&&!confirm('Build this plan now? AI plans use your budget.'))return;
   await api(endpoint,data);await paint();
   if(op==='edit')toast('The revised plan is saved.');
 })
}
