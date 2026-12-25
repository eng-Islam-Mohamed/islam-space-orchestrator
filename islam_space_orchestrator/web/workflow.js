function pipelineStudio(el,base,bind){
 const btn=labButton,find=s=>el.querySelector(s),stages=['intake','review','security','architecture','performance','repair','tests','verify','judge'];
 const presets={full:stages,quick:['intake','review','architecture','verify'],tests:['intake','tests','verify']};
 function make(name){
  let last=['intake'],reviews=[];
  return {name,schema_version:1,mode:aiReady()?'hosted':'local',max_parallel:4,max_attempts:3,nodes:presets[name].map(stage=>{
   const needs=stage==='intake'?[]:last;
   if(stages.indexOf(stage)>0&&stages.indexOf(stage)<5){reviews.push(stage);return {stage,id:stage,needs:['intake']}}
   if(stage!=='intake')last=[stage];
   const node={id:stage,stage,needs:reviews.length?[...reviews]:needs};reviews=[];return node
  })}
 }
 let plan=make('full'),index=1,undo=[],redo=[],drag=-1,valid=false;
 const localKey='iso-plans:'+state.projectId;
 const versions=()=>JSON.parse(localStorage.getItem(localKey)||'[]');
 function update(fn){undo.push(structuredClone(plan));redo=[];fn();valid=false;paint()}
 function move(i,j){
  if(j<0||j>=plan.nodes.length||i<0)return;
  update(()=>{plan.nodes.splice(j,0,plan.nodes.splice(i,1)[0]);index=j})
 }
 function paint(){
  const nodes=plan.nodes;
  index=Math.min(index,nodes.length-1);
  const n=nodes[index];
  el.innerHTML=`<div class="tools">${Object.keys(presets).map(k=>btn('preset:'+k,{full:'All agents',quick:'Quick check',tests:'Tests only'}[k])).join('')}${btn('undo','Undo')}${btn('redo','Redo')}${btn('save','Save version')}${btn('export','Export JSON')}<label class="button">Import JSON<input type="file" class="sr-only" id="upload" accept=".json"></label></div>
  <div class="labgrid"><div class="fieldboard"><div class="legend">FLOW / ${esc(plan.name)} &nbsp; · &nbsp; ${nodes.length} NODES &nbsp; · &nbsp; ${plan.max_parallel} LOCAL WORKERS</div>
  <div class="tracks">${nodes.map((s,i)=>`<button draggable="true" data-lab="pick:${i}" class="track ${i===index?'selected':''}"><span>${String(i+1).padStart(2,'0')}</span><strong>${esc(AGENT_NAMES[s.stage]||s.stage)}</strong><small>${esc(s.needs.join(' + ')||'START')} → ${esc(s.id)}</small><span>${esc(s.when||'always')}</span></button>`).join('')}</div>
  <div class="tools">${btn('up','↑ Move')}${btn('down','↓ Move')}${btn('delete','Remove')}${labSelect('new-stage',stages.filter(s=>!nodes.some(n=>n.stage===s)))}${btn('add','Add stage')}</div></div>
  <aside><small>NODE / ${esc(n.id)}</small><h2>${esc(AGENT_NAMES[n.stage]||n.stage)}</h2><h3>Depends on</h3><div class="links">${nodes.filter(s=>s!==n).map(s=>`<label><input type="checkbox" value="${esc(s.id)}" ${n.needs.includes(s.id)?'checked':''}> ${esc(s.id)}</label>`).join('')}</div>
  <h3>Run condition</h3>${labSelect('condition',['always','findings','clean','tests_failed','quality_below'],n.when||'always')}
  <h3>Plan name</h3><input id="plan-name" value="${esc(plan.name)}"><div class="tools">Workers ${labSelect('workers',['1','2','3','4'],String(plan.max_parallel))} Attempts ${labSelect('attempts',['1','2','3'],String(plan.max_attempts||3))}</div>
  <label><input id="remote" type="checkbox" ${plan.mode==='hosted'?'checked':''}> Hosted AI · sends eligible code</label>
  <div class="tools">${btn('preview','Validate plan',true)}${valid?btn('execute','Start run'):''}</div>
  <div id="plan-note" role="status">${valid?'Validated · '+(plan.mode==='local'?'$0':'cost unknown'):'Validate before running.'}</div>
  <h3>Saved versions</h3>${versions().map((p,i)=>btn('load:'+i,p.name+' · v'+(versions().length-i))).join('')}</aside></div>`;
  el.querySelectorAll('.track').forEach((t,i)=>{t.ondragstart=()=>drag=i;t.ondragover=e=>e.preventDefault();t.ondrop=e=>{e.preventDefault();move(drag,i);drag=-1}});
  find('#upload').onchange=async e=>{try{
   const file=e.target.files[0];if(file.size>32000)throw Error('File too large');
   const text=await file.text();let given;
   try{given=JSON.parse(text)}catch{throw Error('This file is not a plan: it is not valid JSON.')}
   const parsed=await api('/validate',given);update(()=>{plan=parsed;index=0})
  }catch(err){toast(err.message,true)}};
  el.onchange=e=>{
   const t=e.target;
   if(t.id==='upload'||t.id==='new-stage')return;
   update(()=>{
    if(t.id==='condition')n.when=t.value;
    if(t.id==='workers')plan.max_parallel=Number(t.value);
    if(t.id==='attempts')plan.max_attempts=Number(t.value);
    if(t.id==='plan-name')plan.name=t.value;
    if(t.id==='remote')plan.mode=t.checked?'hosted':'local';
    if(t.closest('.links'))n.needs=Array.from(el.querySelectorAll('.links input:checked'),v=>v.value)
   })
  }
 }
 paint();
 bind(async a=>{
  const [op,id]=a.split(':');
  if(op==='pick'){index=Number(id);paint();find('.selected').focus()}
  if(op==='preset'||op==='load')update(()=>{plan=op==='preset'?make(id):versions()[id];index=0});
  if(op==='up'||op==='down')move(index,index+(op==='up'?-1:1));
  if(op==='delete'&&plan.nodes.length>2)update(()=>{const [removed]=plan.nodes.splice(index,1);for(const n of plan.nodes)n.needs=n.needs.filter(v=>v!==removed.id)});
  if(op==='add'&&find('#new-stage').value)update(()=>{const stage=find('#new-stage').value;plan.nodes.push({stage,id:stage,needs:[]});index=plan.nodes.length-1});
  if(op==='undo'||op==='redo'){
   const [src,dest]=op==='undo'?[undo,redo]:[redo,undo];if(src.length){dest.push(plan);plan=src.pop();valid=false;paint()}
  }
  if(['preview','export','save','execute'].includes(op)){
    const p=await api('/validate',plan);
    if(op==='export')return labSave(p,'pipeline');
    if(op==='save')localStorage.setItem(localKey,JSON.stringify([p,...versions()].slice(0,12)));
    if(op==='execute'){
     if(!valid||state.draft?.dirty)throw Error('Save edits and validate first.');
     if(p.mode==='hosted'&&!confirm('Send eligible source in paid batches to hosted AI and use budget?'))return;
     state.run=await api('/runs',{project_id:state.projectId,version:project().version,plan:p,model:p.mode==='hosted'});return route('overview')
    }
    valid=true;plan=p;paint()
  }
 })
}
