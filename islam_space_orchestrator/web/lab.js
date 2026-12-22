"use strict";
function labPage(){
 const subtitle={map:"How your files depend on each other.",pipeline:"Choose which agents run, and in what order. The normal plan is already set for you.",mission:"Describe something new. You approve the plan before anything is built.",memory:"Rules the agents follow, and files they must never change."};
 return head(titles[state.tab],subtitle[state.tab],button("projects","Switch project","box"))+
 (project()?'<section id="lab" aria-live="polite"></section>':empty('Import a project to begin.'));
}
const labButton=(key,text,primary=false)=>`<button type="button" class="button ${primary?'primary':''}" data-lab="${esc(key)}">${esc(text)}</button>`;
const labSelect=(id,options,current)=>`<select id="${id}" aria-label="${id}">${options.map(x=>[].concat(x)).map(([value,label=value])=>`<option value="${esc(value)}" ${current===value?'selected':''}>${esc(label)}</option>`).join('')}</select>`;
function labSave(data,name){
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
async function labMount(){
 const el=get("#lab"),pid=state.projectId,base='/projects/'+pid;
 const find=s=>el.querySelector(s),btn=labButton;
 const bind=fn=>el.onclick=async e=>{
   const target=e.target.closest('[data-lab]'); if(!target)return;
   try{await fn(target.dataset.lab,target)}catch(err){toast(err.message,true)}
 };
 if(state.tab==='map'){
   const key='map:'+pid+':'+project().version;
   let focus=sessionStorage.getItem(key)||'',offset=0,query='',scale=1,x=0,y=0,seq=0;
   el.innerHTML=`<div class="tools"><input aria-label="Search graph" id="lookup" placeholder="File, symbol, language or folder">${labSelect('depth',['1','2','3','4','5'],'2')}${btn('search','Search')}${btn('minus','−')}${btn('plus','+')}${btn('reset','Fit')}</div><div id="lens"></div>`;
   async function draw(){
    const epoch=++seq;
    const g=await api(base+'/graph?'+new URLSearchParams({focus,query,offset,depth:find('#depth').value}));
    if(epoch!==seq)return;
    const n=g.focus;
    if(!n){focus='';sessionStorage.removeItem(key);if(g.total){offset=0;return draw()}find('#lens').innerHTML=empty('No matches. Try another file or symbol.');return}
    sessionStorage.setItem(key,n.id);
    const jump=f=>btn('file:'+f,f);
    const upstream=[...new Set(g.edges.filter(e=>e.target===n.id&&e.source!==n.id).map(e=>e.source))];
    const downstream=[...new Set(g.edges.filter(e=>e.source===n.id&&e.target!==n.id).map(e=>e.target))];
    const groups=[upstream.slice(0,6),[n.id],downstream.slice(0,6)];
    const parts=groups.flatMap((group,j)=>group.map((f,i)=>({f,j,x:115+j*245,y:205+58*(i-(group.length-1)/2)})));
    const short=f=>f.length>22?'…'+f.slice(-21):f;
    find('#lens').innerHTML=`<div class="labgrid"><div><section class="fieldboard">
    <div class="legend">DEPENDANTS  /  ${upstream.length} &nbsp; · &nbsp; FOCUS &nbsp; · &nbsp; DEPENDENCIES  /  ${downstream.length}</div>
    <svg class="network" viewBox="0 0 720 420" role="img" aria-label="Dependency graph. Use the file list below for keyboard navigation."><g>
    ${parts.filter(p=>p.j!==1).map(p=>`<path d="M${p.x} ${p.y} C 360 ${p.y} 360 205 360 205"/>`).join('')}
    ${parts.map(p=>`<g data-lab="file:${esc(p.f)}" transform="translate(${p.x} ${p.y})"><rect class="${p.j===1?'chosen':''}" x="-103" y="-21" width="206" height="42" rx="7"/><text y="5" text-anchor="middle">${esc(short(p.f))}</text></g>`).join('')}
    </g></svg></section><div class="tools">${btn('back','Previous')}${offset+1}–${offset+g.files.length} / ${g.total} ${btn('next','Next')}</div>
    <div class="tools">${g.files.map(jump).join('')}</div></div>
    <aside><small>REVISION ${g.version}  /  ${esc(n.language)}</small><h2>${esc(n.id)}</h2>${btn('line:1','Open source',true)}
    <h3>Symbols</h3>${n.symbols.map(s=>btn('line:'+s.line,s.name+' · L'+s.line+' / '+s.source)).join('')||'No definitions indexed'}
    <h3>Impact paths</h3>${g.impact.map(path=>`<p>${path.map(esc).join(' ← ')}</p>`).join('')||'No dependent found'}
    <h3>Evidence</h3>${g.edges.map(e=>`<p>${esc(e.source)} → ${esc(e.target)} · ${esc(e.kind)} / ${esc(e.confidence)} ${esc(e.name)}</p>`).join('')}
    <p>Possible tests · ${(g.relations||[]).filter(r=>r.kind==='test_candidate').map(r=>esc(r.source)).join(', ')||'None indexed'}</p>
    <p>Unresolved imports · ${(n.unresolved_imports||[]).map(esc).join(', ')||'None'} ${n.incomplete?' · Partial parse':''}</p>
    <p>Unresolved calls · ${n.unresolved.length} / Cycles · ${g.cycles.length}</p></aside></div>`;
    const svg=find('svg.network');let last;
    svg.onpointerdown=e=>{if(!e.target.closest('[data-lab]')){svg.setPointerCapture(e.pointerId);last=e}};
    svg.onpointermove=e=>{if(last){x+=e.clientX-last.clientX;y+=e.clientY-last.clientY;last=e;transform()}};
    svg.onpointerup=svg.onpointercancel=()=>last=null;transform();
   }
   function transform(){find('.network>g')?.setAttribute('transform',`translate(${360+x} ${205+y}) scale(${scale}) translate(-360 -205)`)}
   find('#lookup').onkeydown=e=>{if(e.key==='Enter')find('[data-lab=search]').click()};
   bind(async a=>{
    if(a.startsWith('line:')){
     await loadEditor(sessionStorage.getItem(key));await route("studio");
     const code=get('#code'),pos=code.value.split('\n').slice(0,Number(a.slice(5))-1).reduce((s,l)=>s+l.length+1,0);
     code.focus();code.setSelectionRange(pos,pos);code.scrollTop=Math.max(0,(Number(a.slice(5))-3)*parseFloat(getComputedStyle(code).lineHeight));return
    }
    if(a==='plus'||a==='minus'||a==='reset'){
      scale=a==='reset'?1:Math.max(.5,Math.min(3,scale+(a==='plus'?.2:-.2)));if(a==='reset')x=y=0;return transform()
    }
    if(a.startsWith('file:'))focus=a.slice(5);
    else{focus='';query=find('#lookup').value;offset=a==='back'?Math.max(0,offset-40):a==='next'?offset+40:0}
    await draw();
   });return draw();
 }
 if(state.tab==='memory'){
   let items=await api(base+'/memory',{}),key='';
   const kinds={rule:'Rule',protect:'Protected',note:'Note',suggestion:'Suggestion'};
   const about=i=>[i.kind==='suggestion'?(i.approved?'Suggestion, used as a rule':'Suggestion, not used yet'):kinds[i.kind],'Changed '+dated(i.updated),...(i.expires?[(Date.parse(i.expires)<Date.now()?'Ended ':'Ends ')+dated(i.expires)]:[])].join(' · ');
   function paint(){
    el.innerHTML=`<div class="labgrid"><div class="stack"><div class="tools">${btn('export','Export rules')}<small>${items.length} saved</small></div>
    ${items.map(i=>`<article><small>${esc(about(i))}</small><h3>${esc(i.text)}</h3><div class="tools">${i.kind==='suggestion'&&!i.approved?btn('pin:'+i.id,'Use as a rule'):''}${btn('edit:'+i.id,'Edit')}${btn('forget:'+i.id,'Delete')}</div></article>`).join('')||empty('No rules yet.')}</div>
    <aside><h2>${key?'Edit':'New rule'}</h2>${labSelect('kind',[['rule','Rule to follow'],['protect','File or folder to protect'],['note','Note for yourself'],['suggestion','Suggestion']])}<textarea id="decision" placeholder="e.g. Keep prices in EUR. To protect a file, type its path."></textarea><label>Stop using it after (optional)<input id="expiry" type="date"></label>${btn('add','Save rule',true)}<p>The agents get your rules in every AI analysis. A protected file is never changed. Notes are only for you.</p></aside></div>`;
   } paint();bind(async a=>{
    if(a==='export')return labSave(items,'project-decisions');
    const [op,id]=a.split(':');
    // The form asks for a day. The rule stays in use until the end of that day.
    const until=()=>{const day=find('#expiry').value,old=items.find(i=>i.id===key)?.expires||'';return day&&old.startsWith(day)?old:day&&day+'T23:59:59+00:00'};
    if(op==='edit'){key=id;paint();const i=items.find(i=>i.id===id);find('#decision').value=i.text;find('#kind').value=i.kind;find('#expiry').value=i.expires.slice(0,10);find('#decision').focus();return}
    if(op==='forget'&&!confirm('Delete this entry?'))return;
    items=await api(base+'/memory',{op:op==='add'&&key?'edit':op,key:id||key,kind:find('#kind').value,text:find('#decision').value,expires:until()});key='';paint()
   });return
 }
 if(state.tab==='pipeline')return pipelineStudio(el,base,bind);
 if(state.tab==='mission')return missionStudio(el,base,bind);
}
