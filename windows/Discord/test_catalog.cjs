process.env.CECILIA_TEST_OFFLINE='1'
const assert=require('node:assert/strict')
const {handle}=require('./calls')
const catalog=require('./catalog')
async function play(q){
 let msg
 const m={author:{id:'other'},attachments:new Map(),reply:async data=>msg=data}
 assert.equal(await handle(m,q),true)
 return msg
}
;(async()=>{
 const old=global.fetch
 global.fetch=async url=>({ok:true,json:async()=>url.includes('oembed')?{title:'Nhạc thử'}:{results:[{artistName:'Ví dụ',trackName:'Nhạc thử'}]}})
 for(const url of ['https://music.youtube.com/watch?v=example','https://open.spotify.com/track/example','https://soundcloud.com/example/song','https://music.apple.com/vn/album/example/1?i=2','https://zingmp3.vn/bai-hat/Nhac-Thu/example.html']){
  const res=await catalog.discover(url)
  assert.equal(res.components[0].components[0].url,url)
  assert.match(res.content,/Nhạc thử|Nhac Thu/)
 }
 const res=await catalog.discover('Nhạc thử')
 assert.equal(res.components[0].components.length,5)
 assert.match(res.content,/Ví dụ/)
 global.fetch=old
 console.log('Search and 5 link cases OK')
})().catch(e=>{console.error(e);process.exitCode=1})
