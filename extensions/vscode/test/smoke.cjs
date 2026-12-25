const v=require("vscode"),fs=require("node:fs"),assert=require("node:assert");
exports.run=async()=>{
 const log=msg=>fs.appendFileSync(process.env.ISO_TEST_LOG,msg+'\n');
 try{
 const ext=v.extensions.getExtension('islam-space-local.islam-space-studio');
 await ext.activate();log("Extension activated");
 const doc=await v.workspace.openTextDocument(v.Uri.joinPath(v.workspace.workspaceFolders[0].uri,'مثال invoice.py'));
 const editor=await v.window.showTextDocument(doc);
 const cmd=c=>v.commands.executeCommand('iso.'+c);
 assert(await cmd('analyzeFile'));log("Analyze file passed");
 editor.selection=new v.Selection(new v.Position(0,0),doc.positionAt(doc.getText().length));
 assert(await cmd('analyzeSelection'));log("Analyze selection passed");
 assert(await cmd('showDiff'));log("Diff opened");
 const edit=new v.WorkspaceEdit();edit.insert(doc.uri,new v.Position(0,0),'# draft\n');
 await v.workspace.applyEdit(edit);
 assert.strictEqual(await cmd('acceptChange'),false);log("Stale acceptance rejected");
 await v.commands.executeCommand('workbench.action.revertAndCloseActiveEditor');
 await v.window.showTextDocument(doc);await v.commands.executeCommand('workbench.action.files.revert');
 assert(await cmd('generateTests'));log("Generate tests passed");
 assert(await cmd('analyzeWorkspace'));log("Analyze workspace passed");
 const running=cmd('analyzeFile');
 await new Promise(r=>setTimeout(r,40));
 await cmd('cancel');assert.strictEqual(await running,false);log('Cancellation passed');
 // A document that is not saved yet gets the usual ending of its language.
 for(const [language,content] of [['php','<?php echo 1;\n'],['shellscript','echo 1\n'],['sql','select 1;\n']]){
  await v.window.showTextDocument(await v.workspace.openTextDocument({language,content}));
  assert(await cmd('analyzeFile'),language);
 }
 await v.window.showTextDocument(await v.workspace.openTextDocument({language:'plaintext',content:'hello\n'}));
 assert.strictEqual(await cmd('analyzeFile'),false);log('Unsaved documents passed');
 log("PASS");
 }catch(e){log(String(e));throw e}
}
