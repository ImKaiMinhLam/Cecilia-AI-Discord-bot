const assert=require('node:assert/strict')
const owner=process.env.DISCORD_OWNER_ID='123456789123456789'
process.env.MYDAY_SYNC_CODE='x'.repeat(32)
const {create}=require('../myday')
let sent=[],replies=[],jobs=[],claimed=false
async function rpc(r){
 jobs.push(r.op)
 if(r.op==='poll')return {items:[['a','Tập đàn']]}
 if(r.op==='claim'){const ok=!claimed;claimed=true;return {ok}}
 if(r.op==='release'){claimed=false;return {ok:true}}
 if(r.op==='chat')return {reply:'Đã cập nhật'}
}
const b=create(rpc)
const msg={author:{id:owner},channel:{sendTyping:async()=>{}},reply:async t=>replies.push(t)}
const client={isReady:()=>true,users:{send:async (id,m)=>sent.push([id,m.content])}}
;(async()=>{
 assert.equal(await b.handle({...msg,guild:{}},'thêm lịch'),false)
 assert.equal(await b.handle({...msg,author:{id:'other'}},'lịch hôm nay'),false)
 assert.equal(await b.handle(msg,'xem lịch https://example.org'),false)
 assert.equal(await b.handle(msg,'chào bạn'),false)
 assert.equal(jobs.length,0)
 for(const q of ['Thêm lịch học lúc 9h mai','Dời sang 10 giờ nhé','Đổi tên thành học đàn','Nhắc trước 20 phút'])assert(await b.handle(msg,q))
 assert.equal(replies.length,4)
 await b.poll(client);await b.poll(client)
 assert.deepEqual(sent,[[owner,'⏰ Tập đàn']])
 claimed=false
 await b.poll({...client,users:{send:async()=>{throw Error()}}})
 assert.equal(claimed,false)
 await b.poll(client)
 assert.equal(sent.length,2)
 console.log('Owner DM, follow-up, reminder, retry, dedup OK')
})()

