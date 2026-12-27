const assert=require('node:assert/strict')
const {EventEmitter}=require('node:events')
const V=require('@discordjs/voice')
const {handle}=require('./slash'),calls=require('./calls'),music=require('./open_music')
const {suggest}=require('./songs')
const tracks=require('./open-music.json')
async function main(){
 for(const t of tracks){
   assert.equal(t.license,new URL(t.url).hostname==='upload.wikimedia.org'?'CC0':'Public domain')
   assert(['upload.wikimedia.org','www.tomlehrersongs.org'].includes(new URL(t.url).hostname))
   assert.ok(music.pick(t.title))
 }
 assert.equal(music.pick('ánh trăng').label,'Beethoven — Moonlight Sonata')
 assert.equal(music.pick('this song does not exist'),null)
 let options
 await suggest({commandName:'play',user:{id:'guest'},options:{getFocused:()=> 'nocturne'},respond:async x=>{options=x}})
 assert(options.some(x=>x.name.includes('Nocturne')))
 if(!process.argv.includes('--live'))return
 const ch={id:'c'},replies=[]
 let s,packets=0
 const player=new EventEmitter()
 player.stop=()=>{}
 const ready=new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>reject(Error('no audio')),22000)
   player.play=track=>{
     track.playStream.on('error',reject)
     track.playStream.on('data',chunk=>{
       if(chunk.length>0&&++packets===30){clearTimeout(timer);resolve()}
     })
   }
 })
 const i={user:{id:'guest'},member:{voice:{channel:ch}},guild:{},inGuild:()=>true,isChatInputCommand:()=>true,commandName:'play',
 deferReply:async()=>{},editReply:async p=>replies.push(p),options:{getString:k=>k==='query'?(process.argv[3]||'Moonlight Sonata'):null,getAttachment:()=>null}}
 try{
   await handle(i,{},()=>s,async()=>{s={uid:'guest',ch,conn:{state:{status:V.VoiceConnectionStatus.Ready}},player}})
   await ready
   assert(replies.length&&!replies.some(r=>r.components))
   console.log('Voice encoder received packets:',packets,replies[0].content)
 }finally{calls.endMusic(s)}
}
main().then(()=>console.log('Online music tests OK:',tracks.length)).catch(e=>{console.error(e);process.exitCode=1})
