const platforms=[
 ['YouTube Music','https://music.youtube.com/search?q='],
 ['Spotify','https://open.spotify.com/search/'],
 ['Apple Music','https://music.apple.com/vn/search?term='],
 ['SoundCloud','https://soundcloud.com/search/sounds?q='],
 ['Deezer','https://www.deezer.com/search/'],
 ['TIDAL','https://listen.tidal.com/search?q='],
 ['Bandcamp','https://bandcamp.com/search?item_type=t&q='],
 ['Amazon Music','https://music.amazon.com/search/'],
 ['NhacCuaTui','https://www.nhaccuatui.com/tim-kiem?q='],
 ['Zing MP3','https://zingmp3.vn/tim-kiem/tat-ca?q=']
]
const domains=/(^|\.)(youtube\.com|youtu\.be|spotify\.com|spotify\.link|soundcloud\.com|music\.apple\.com|deezer\.com|zingmp3\.vn|nhaccuatui\.com|tidal\.com|bandcamp\.com|music\.amazon\.com)$/i
const cache=new Map()
async function metadata(url){
 const old=cache.get(url)
 if(old&&old.expires>Date.now())return old.data
 const r=await fetch(url,{signal:AbortSignal.timeout(4500),redirect:'error'})
 if(!r.ok)return null
 const data=await r.json()
 if(cache.size>100)cache.clear()
 cache.set(url,{data,expires:Date.now()+600000})
 return data
}
async function search(name){
 const q=encodeURIComponent(name.trim().slice(0,150))
 if(!q)return []
 const [youtube,apple,deezer]=await Promise.all([
   require('./youtube_metadata').search(name),
   metadata('https://itunes.apple.com/search?country=VN&entity=song&limit=4&term='+q).catch(()=>null),
   metadata('https://api.deezer.com/search/track?limit=4&q='+q).catch(()=>null)
 ])
 const results=new Map()
 const a=apple?.results||[],d=deezer?.data||[]
 function add(title,artist,source,url){
   if(!title||!artist)return
   const key=(title+' '+artist).normalize('NFC').toLowerCase()
   const row=results.get(key)||{title,artist}
   row[source]=url
   results.set(key,row)
 }
 for(let i=0;i<4;i++){
   add(youtube[i]?.title,youtube[i]?.artist,'videoId',youtube[i]?.videoId)
   add(a[i]?.trackName,a[i]?.artistName,'url',a[i]?.trackViewUrl)
   add(d[i]?.title,d[i]?.artist?.name,'deezer',d[i]?.link)
 }
 return [...results.values()].slice(0,4)
}
function page(url){
 return new Promise(resolve=>{
   const p=require('node:child_process').spawn((process.platform==='win32'?'.venv/Scripts/python.exe':'python3'),['-X','utf8','media.py'],{windowsHide:true,timeout:10000})
   let data=''
   p.stdout.on('data',b=>{data+=b})
   p.stderr.resume()
   p.on('error',()=>resolve({}));p.stdin.on('error',()=>resolve({}))
   p.on('close',()=>{try{resolve(JSON.parse(data))}catch{resolve({})}})
   p.stdin.end(JSON.stringify({music_page:url}))
 })
}
async function lookup(u){
 if(u.username||u.password||!['https:','http:'].includes(u.protocol))return {}
 if(domains.test(u.hostname)){
   const info=await describe(u).catch(()=>null)
   if(info?.title)return info
 }
 return page(u.href)
}
async function discover(text){
 const input=text.trim()
 if(!input)return {content:'Nhập tên bài, nghệ sĩ hoặc liên kết nhé.'}
 if(!/^https?:\/\//i.test(input))return choices(input,null,await search(input))
 let u
 try{u=new URL(input)}catch{return {content:'Link chưa hợp lệ.'}}
 if(u.username||u.password)return {content:'Hãy dùng link không chứa thông tin đăng nhập.'}
 const info=await lookup(u)
 if(info.direct)return {content:'Đây là link tệp âm thanh. Dùng /play với tệp bạn có quyền phát.'}
 return byTitle(info,u.href)
}
async function byTitle(info,link){
 const query=[info?.title,info?.artist].filter(Boolean).join(' ')
 return choices(query,link,query?await search(query):[])
}
async function describe(u){
 const host=u.hostname
 const safe=new URL(u.href)
 safe.hash=''
 for(const k of [...safe.searchParams.keys()])if(!['v','i'].includes(k))safe.searchParams.delete(k)
 if(host==='music.apple.com'||host.endsWith('.music.apple.com')){
   const id=safe.searchParams.get('i')||safe.pathname.split('/').pop()
   if(/^\d+$/.test(id)){
     const row=(await metadata('https://itunes.apple.com/lookup?country=VN&id='+id))?.results?.[0]
     if(row?.trackName)return {title:row.trackName,artist:row.artistName}
   }
 }
 if(/(^|\.)deezer\.com$/.test(host)){
   const id=safe.pathname.match(/\/track\/(\d+)/)?.[1]
   if(id){
     const row=await metadata('https://api.deezer.com/track/'+id)
     if(row?.title)return {title:row.title,artist:row.artist?.name}
   }
 }
 const endpoint=host==='open.spotify.com'?'https://open.spotify.com/oembed':
   /(^|\.)soundcloud\.com$/.test(host)?'https://soundcloud.com/oembed':
   /(^|\.)(youtube\.com|youtu\.be)$/.test(host)?'https://www.youtube.com/oembed':null
 if(endpoint){
   if(host==='music.youtube.com'||host==='m.youtube.com')safe.hostname='www.youtube.com'
   const row=await metadata(endpoint+'?format=json&url='+encodeURIComponent(safe.href))
   if(row?.title)return {title:row.title.slice(0,200),artist:row.author_name}
 }
 if(/(^|\.)(zingmp3\.vn|nhaccuatui\.com|bandcamp\.com)$/.test(host)){
   const slug=safe.pathname.match(/\/(?:bai-hat|track)\/([^/]+)/i)?.[1]
   if(slug)return {title:decodeURIComponent(slug.split('.')[0]).replace(/-/g,' ')}
 }
 return null
}
function choices(name,original,results=[]){
 const query=encodeURIComponent((name||'').slice(0,150))
 const buttons=[]
 function add(label,url){
   if(url&&url.length<=512&&buttons.length<15)buttons.push({type:2,style:5,label,url})
 }
 if(original)add('Mở bản gốc',original)
 const top=results[0]
 if(top?.videoId)add('YouTube Music','https://music.youtube.com/watch?v='+top.videoId)
 if(top?.url?.startsWith('https://music.apple.com/'))add('Nghe trên Apple Music',top.url)
 if(top?.deezer?.startsWith('https://www.deezer.com/'))add('Nghe trên Deezer',top.deezer)
 if(query)for(const [label,base] of platforms){
   if(top?.url?.startsWith('https://music.apple.com/')&&label==='Apple Music')continue
   if(top?.deezer?.startsWith('https://www.deezer.com/')&&label==='Deezer')continue
   if(top?.videoId&&label==='YouTube Music')continue
   add(label,base+query)
 }
 const lines=results.map(x=>('• '+x.title+' — '+x.artist).slice(0,160))
 const content=[lines.length?'Kết quả tìm kiếm':name?'🎵 '+name.slice(0,180):'Liên kết nhạc',...lines,
  'Các nút bên dưới mở ứng dụng nghe nhạc. Để phát trong voice, gửi tệp kèm tin nhắn “phát nhạc” trong DM hoặc liên kết thư viện trong Cecilia.'].join('\n')
 return {content,allowedMentions:{parse:[]},components:[0,5,10].filter(i=>i<buttons.length).map(i=>({type:1,components:buttons.slice(i,i+5)}))}
}
module.exports={domains,search,describe,choices,discover,lookup,byTitle}

