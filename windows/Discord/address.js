const fs=require('fs'),path=require('path')
function instruction(channel,userId){
 if(!userId || userId!==process.env.DISCORD_OWNER_ID)return ' Tự xưng “mình”, gọi người đối thoại là “bạn”.'
 let pair=channel==='voice'?['em','anh']:['mình','bạn']
 try{pair=JSON.parse(fs.readFileSync(path.join(process.env.APPDATA,'CeciliaMyDay','preferences.json'),'utf8')).pairs[channel]||pair}catch{}
 return ' Người đối thoại chính là Kai. Khi nói tiếng Việt, tự xưng “'+pair[0]+'”, gọi Kai là “'+pair[1]+'”. Viết đúng từng chữ của cách gọi trên, không đổi dấu hoặc viết tắt. Khi được hỏi cách xưng hô, trả lời “'+pair[0]+' xưng '+pair[0]+' và gọi Kai là '+pair[1]+' ạ.” Giữ nguyên nội dung trích dẫn.'
}
module.exports=instruction

