const platforms=[
 ['YouTube Music','https://music.youtube.com/search?q='],
 ['Spotify','https://open.spotify.com/search/'],
 ['Apple Music','https://music.apple.com/vn/search?term='],
 ['SoundCloud','https://soundcloud.com/search/sounds?q='],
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
 const url='https://itunes.apple.com/search?country=VN&entity=song&limit=3&term='+encodeURIComponent(name.slice(0,160))
 const result=await metadata(url).catch(()=>null)
 return (result?.results||[]).filter(x=>x.trackName&&x.artistName).map(x=>({title:x.trackName,artist:x.artistName,url:x.trackViewUrl}))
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
   if(url&&url.length<=512&&buttons.length<5)buttons.push({type:2,style:5,label,url})
 }
 if(original)add('Mở bản gốc',original)
 const top=results[0]
 if(top?.url?.startsWith('https://music.apple.com/'))add('Nghe trên Apple Music',top.url)
 if(query)for(const [label,base] of platforms){
   if(top?.url?.startsWith('https://music.apple.com/')&&label==='Apple Music')continue
   add(label,base+query)
 }
 const lines=results.map(x=>('• '+x.title+' — '+x.artist).slice(0,160))
 const content=[lines.length?'Kết quả tìm kiếm':name?'🎵 '+name.slice(0,180):'Liên kết nhạc',...lines,
  'Các nút bên dưới mở ứng dụng nghe nhạc. Để phát trong voice, gửi tệp bằng /play file hoặc liên kết thư viện trong Cecilia.'].join('\n')
 return {content,allowedMentions:{parse:[]},components:buttons.length?[{type:1,components:buttons}]:[]}
}
module.exports={domains,search,describe,choices}

