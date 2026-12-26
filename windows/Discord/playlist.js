const labels={off:'tắt',one:'một bài',all:'cả hàng đợi'}
const title=j=>(j.file||j.label||'Tệp âm thanh').slice(0,115)
class Playlist{
 constructor(play,halt){
   this.play=play;this.halt=halt
   this.queue=[];this.current=null;this.mode='off';this.version=0
 }
 add(job){
   if(this.current){
     if(this.queue.length>=50)return 'Hàng đợi đã đủ 50 bài.'
     this.queue.push(job)
     return 'Đã thêm vào hàng đợi #'+this.queue.length+' • '+title(job)
   }
   this.begin(job)
   return 'Đang mở 🎵 '+title(job)
 }
 begin(job){
   this.current=job
   const id=++this.version
   this.play(job,ok=>{if(this.version===id)this.next(ok?'done':'error')})
 }
 next(reason='skip'){
   if(!this.current)return
   const last=this.current
   ++this.version
   this.current=null
   this.halt()
   if(reason==='done'&&this.mode==='one')return this.begin(last)
   if(reason!=='error'&&this.mode==='all'&&(reason==='done'||this.queue.length))this.queue.push(last)
   if(this.queue.length)this.begin(this.queue.shift())
   else this.stop()
 }
 timer(minutes){
   clearTimeout(this.timeout)
   this.deadline=0
   if(minutes){
     this.deadline=Date.now()+minutes*60000
     this.timeout=setTimeout(()=>this.stop(),minutes*60000)
     this.timeout.unref()
   }
 }
 stop(){
   this.timer(0);this.mode='off';this.queue=[];this.current=null
   ++this.version;this.halt()
 }
 summary(){
   if(!this.current)return 'Hàng đợi trống.'
   const lines=['🎵 '+title(this.current),'Lặp: '+labels[this.mode]+(this.deadline?' • Dừng <t:'+Math.floor(this.deadline/1000)+':R>':'')]
   this.queue.slice(0,12).forEach((song,i)=>lines.push((i+1)+'. '+title(song)))
   if(this.queue.length>12)lines.push('Còn '+(this.queue.length-12)+' bài.')
   return lines.join('\n')
 }
}
module.exports={Playlist,labels}
