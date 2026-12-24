const fs=require('fs'),path=require('path')
function instruction(channel){
 let pair=channel==='voice'?['em','anh']:['mình','bạn']
 try{pair=JSON.parse(fs.readFileSync(path.join(process.env.APPDATA,'CeciliaMyDay','preferences.json'),'utf8')).pairs[channel]||pair}catch{}
 return ' Khi nói tiếng Việt, tự xưng “'+pair[0]+'”, gọi người đối thoại là “'+pair[1]+'”. Không thay đổi tên riêng hoặc nội dung trích dẫn.'
}
module.exports=instruction
