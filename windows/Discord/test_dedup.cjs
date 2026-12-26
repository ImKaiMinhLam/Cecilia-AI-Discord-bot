const {sync}=require('./sync-commands'),{defs}=require('./slash'),assert=require('node:assert/strict')
const {Routes}=require('discord.js')
const commands=[...defs,{name:'stopmusic',type:1,id:'11'},{name:'clearqueue',type:1,id:'12'},{name:'stopmusic',type:2,id:'13'},{name:'another',type:1,id:'14'}]
const rest={get:async url=>url===Routes.currentApplication()?{}:commands,delete:async url=>{const i=commands.findIndex(x=>x.id&&url===Routes.applicationCommand('123',x.id));assert(i>=0);commands.splice(i,1)}}
;(async()=>{
 assert.equal(new Set(defs.map(x=>x.name)).size,20)
 for(let i=0;i<2;i++)await sync(rest,'123',defs,console.log)
 assert.deepEqual(commands.filter(x=>x.id).map(x=>x.id),['13','14'])
})().catch(e=>{console.error(e);process.exitCode=1})
