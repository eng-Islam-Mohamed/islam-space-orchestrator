import * as v from 'vscode';
import {spawn,ChildProcess,SpawnOptionsWithoutStdio} from 'node:child_process';
import * as path from 'node:path';
import {homedir} from 'node:os';
import {existsSync} from 'node:fs';

const MISSING='Islam Space was not found on this computer. Install it, then restart VS Code. If it is in another place, set islamSpace.executable.';

// The usual file ending of each language, for a document that is not saved yet.
const ENDINGS:Record<string,string>={python:'py',javascript:'js',javascriptreact:'jsx',typescript:'ts',typescriptreact:'tsx',java:'java',c:'c',cpp:'cpp',
 csharp:'cs',go:'go',rust:'rs',php:'php',ruby:'rb',swift:'swift',kotlin:'kt',scala:'scala',dart:'dart',lua:'lua',perl:'pl',r:'r',julia:'jl',sql:'sql',
 shellscript:'sh',powershell:'ps1',bat:'bat',groovy:'groovy',clojure:'clj',fsharp:'fs',vb:'vb','objective-c':'m','objective-cpp':'mm',haskell:'hs',
 elixir:'ex',erlang:'erl',html:'html',css:'css',scss:'scss',sass:'sass',less:'less',vue:'vue',svelte:'svelte',coffeescript:'coffee',handlebars:'hbs',
 razor:'cshtml',pug:'pug',jade:'pug',ipynb:'ipynb'};
export function activate(ctx:v.ExtensionContext){
 const issues=v.languages.createDiagnosticCollection('Islam Space');
 const out=v.window.createOutputChannel('Islam Space');
 const previews=new Map<string,string>();
 const doc=(name:string,contents:string)=>{
  const uri=v.Uri.from({scheme:'iso-preview',path:'/'+name,query:String(previews.size)});
  previews.set(uri.toString(),contents);return uri;
 };
 let child:ChildProcess|undefined,server:ChildProcess|undefined,address='';
 let proposal:{document:v.TextDocument,version:number,after:string,before:string,editable:boolean,path:string,previewed:boolean}|undefined;
 ctx.subscriptions.push(issues,out,v.workspace.registerTextDocumentContentProvider('iso-preview',{provideTextDocumentContent:u=>previews.get(u.toString())||''}),{dispose(){child?.kill();server?.kill();previews.clear()}});
 const command=(id:string,fn:()=>Promise<unknown>)=>ctx.subscriptions.push(v.commands.registerCommand('iso.'+id,async()=>{
  try{
   if(!v.workspace.isTrusted)throw Error('Trust this workspace to use Islam Space.');
   return await fn();
  }catch(e){console.error(String(e));void v.window.showErrorMessage(e instanceof Error?e.message:String(e));return false}
 }));
 function exe(){
  const name=v.workspace.getConfiguration('islamSpace').get<string>('executable','islam');
  if(name!=='islam'&&!path.isAbsolute(name))throw Error('Set an absolute CLI path.');
  return name;
 }
 // On Windows the app is started by a text file, islam.cmd, which cannot run without a shell. Start its Python directly.
 function start(args:string[],options:SpawnOptionsWithoutStdio){
  const name=exe();
  if(process.platform==='win32'){
   const places=path.isAbsolute(name)?[name]:(process.env.PATH||'').split(';').filter(Boolean).flatMap(p=>['.exe','.cmd'].map(end=>path.join(p.replace(/"/g,''),name+end)));
   const found=places.find(p=>existsSync(p));
   if(found?.toLowerCase().endsWith('.cmd')){
    // The file sits beside its Python, or in a folder that every window searches. Then Python is in the usual place.
    const beside=path.join(path.dirname(found),'..','python','python.exe'),usual=path.join(process.env.LOCALAPPDATA||path.join(homedir(),'AppData','Local'),'Programs','IslamSpace','python','python.exe');
    return spawn(existsSync(beside)?beside:usual,['-I','-X','utf8','-m','islam_space_orchestrator.cli',...args],options);
   }
  }
  return spawn(name,args,options);
 }
 function launch(args:string[],input:string){
  if(child)throw Error('Cancel the current run first.');
  return new Promise<any>((resolve,reject)=>{
   const proc=start(['space','orchestrator',...args],{shell:false,windowsHide:true,cwd:homedir(),env:{...process.env,PYTHONUTF8:'1'}});
   child=proc;let data='',trouble='';
   proc.stdout.on('data',b=>{data+=b;if(data.length>32000000)proc.kill()}).setEncoding('utf8');
   proc.stderr.setEncoding('utf8').on('data',b=>{trouble=(trouble+b).slice(-2000)});proc.stdin.on('error',()=>{});proc.stdin.end(input);
   proc.on('error',()=>reject(Error(MISSING)));
   proc.on('close',code=>{
    child=undefined;
    if(proc.killed)return reject(Error('Cancelled'));
    try{const reply=JSON.parse(data);if(input&&reply.version!==1)throw Error();
     const run=input?reply.run:reply;if(!run.id||!run.findings)throw Error();resolve(run)
    }catch{reject(Error(trouble.replace(/\s+/g,' ').trim()||'Islam Space gave no result (exit code '+code+'). Update it, then try again.'))}
   })
  })
 }
 async function analyze(mode:string){
  const e=v.window.activeTextEditor;
  if(!e)throw Error('Open a source document first.');
  const d=e.document,sel=e.selection,version=d.version,before=d.getText();
  const selection=mode==='selection';
  if(selection&&sel.isEmpty)throw Error('Select code first.');
  let file=path.basename(d.fileName);
  if(d.isUntitled&&!path.extname(file)){
   const ending=ENDINGS[d.languageId];
   if(!ending)throw Error('Choose the language of this document, or save it with the ending of its language, such as .py.');
   file+='.'+ending;
  }
  const root=v.workspace.getWorkspaceFolder(d.uri);
  if(mode==='workspace'&&(!root||root.uri.scheme!=='file'||v.workspace.textDocuments.some(t=>t.isDirty&&v.workspace.getWorkspaceFolder(t.uri)===root)))throw Error('Save this local folder first.');
  proposal=undefined;
  const run=mode==='workspace'?await launch(['run','--repo',root!.uri.fsPath,'--workflow','review','--json'],''):
   await launch(['editor'],JSON.stringify({version:1,workflow:mode==='tests'?'tests':'repair',files:{[file]:selection?d.getText(sel):before}}));
  if(d.version!==version)throw Error('Document changed. Run again.');
  issues.clear();
  const groups=new Map<string,v.Diagnostic[]>();
  for(const i of run.findings){
   const line=Math.max(0,i.line-1+(selection?sel.start.line:0));
   const list=groups.get(i.path)||[];
   list.push(new v.Diagnostic(new v.Range(line,0,line,200),i.title+' · '+i.detail,v.DiagnosticSeverity.Warning));groups.set(i.path,list)
  }
  for(const [p,list] of groups)issues.set(mode==='workspace'?v.Uri.joinPath(root!.uri,p):d.uri,list);
  out.appendLine(run.id+' · '+run.status+' · '+run.findings.length+' findings · '+run.changes.length+' changes');
  const change=run.changes[0];
  if(change){
   const editable=change.path===file&&run.status==='completed';
   const after=selection&&change.path===file?before.slice(0,d.offsetAt(sel.start))+change.after+before.slice(d.offsetAt(sel.end)):change.after;
   proposal={document:d,version,after,before:change.path===file?before:'',editable,path:change.path,previewed:false};
  }
  void v.window.showInformationMessage('Islam Space · '+run.findings.length+' findings · '+run.changes.length+' proposals');
  return run.id
 }
 for(const [id,mode] of Object.entries({analyzeSelection:'selection',analyzeFile:'file',analyzeWorkspace:'workspace',generateTests:'tests'}))command(id,()=>analyze(mode));
 command('showDiff',async()=>{
  const p=proposal;if(!p)throw Error('No proposal. Analyze a document first.');
  await v.commands.executeCommand('vscode.diff',doc(p.path,p.before),doc(p.path,p.after),'Islam Space · '+p.path);
  p.previewed=true;return true
 });
 command('acceptChange',async()=>{
  const p=proposal;
  if(!p?.editable||!p.previewed||p.document.isClosed||p.version!==p.document.version)throw Error('Review an up-to-date editable diff first.');
  if(await v.window.showWarningMessage('Edit '+p.path+' without saving?',{modal:true},'Apply')!=='Apply')return false;
  const editor=await v.window.showTextDocument(p.document);
  if(p.version!==p.document.version||proposal!==p)throw Error('Document changed.');
  const result=await editor.edit(b=>b.replace(new v.Range(p.document.positionAt(0),p.document.positionAt(p.before.length)),p.after));
  if(result)proposal=undefined;
  return result
 });
 command('cancel',async()=>child?.kill());
 command('openDashboard',async()=>{
  // A second click opens the page again.
  if(server){if(address)await v.env.openExternal(v.Uri.parse(address));return}
  address='';
  server=start(['space','orchestrator','--web'],{cwd:homedir(),windowsHide:true,shell:false});
  server.on('error',()=>v.window.showErrorMessage(MISSING));server.on('close',()=>server=undefined);
  server.stdout?.on('data',b=>{address=/http:\/\/127\.0\.0\.1:\d+/.exec(String(b))?.[0]||address});server.stderr?.resume()
 })
}
