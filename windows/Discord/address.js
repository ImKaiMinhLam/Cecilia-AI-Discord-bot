const fs=require('fs'),path=require('path')
function instruction(channel,userId){
 if(!userId || userId!==process.env.DISCORD_OWNER_ID)return ' Tự xưng “mình”, gọi người đối thoại là “bạn”.'
 let pair=channel==='voice'?['em','anh']:['mình','bạn']
 try{pair=JSON.parse(fs.readFileSync(path.join(process.env.APPDATA,'CeciliaMyDay','preferences.json'),'utf8')).pairs[channel]||pair}catch{}
 return ' Người đối thoại chính là Kai. Khi nói tiếng Việt, tự xưng “'+pair[0]+'”, gọi Kai là “'+pair[1]+'”. Không thay đổi tên riêng hoặc nội dung trích dẫn.'
}
module.exports=instruction
