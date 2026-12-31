// Dream Workshop · 原创古风墙地材质。纯 Canvas、米制纹理，无外部图片。
'use strict'
const DreamNativeSurfaces=(()=>{
 const entry=(id,type,name,p)=>({id,type,name,variants:p.map(([name,color])=>({name,color}))})
 const entries=[
  entry('bluestone','floor','青石砖',[['烟雨青','#8c9691'],['墨岩灰','#65716f'],['溪岸暖灰','#a6a59a']]),
  entry('rosewood','floor','古木地板',[['紫檀','#69483d'],['老榆木','#9a7854'],['乌金木','#4f4540']]),
  entry('chinese-panel','wall','中式木作护墙',[['月白紫檀','#e8dfcb'],['青瓷胡桃','#c2cbbd'],['茶烟榆木','#d9c8a7']]),
  entry('ink-plaster','wall','云纹浅灰墙',[['烟岚','#cbd0c8'],['雪月','#e7e3d9'],['雨青','#a8b7b5']]),
  entry('euro-marble','floor','欧式棋盘大理石',[['象牙墨晶','#ece4d3'],['米白烟灰','#e0d6c2'],['奶油鼠尾草','#e8dec6']]),
  entry('euro-boiserie','wall','法式线框护墙',[['象牙金','#eee7d6'],['灰绿香槟','#bcc8bb'],['雾蓝银','#b8c8d0']])
 ]
 const facades=[{id:'courtyard-plaster',name:'黛白院墙',cat:'组合',pattern:'courtyard-plaster',skirt:'ashlar',lower:'#8b9189',trim:'#505c59',initial:0,
 tones:[{name:'黛瓦月白',color:'#e0ded2'},{name:'雨后霜灰',color:'#c6ccc5'},{name:'暖雪',color:'#e9decb'}]},
 {id:'euro-limestone',name:'欧式浅色石砌外墙',cat:'古典',pattern:'euro-limestone',skirt:'ashlar',lower:'#b7aa94',trim:'#ddcfb5',initial:0,tones:[{name:'暖象牙石',color:'#e4d8bd'},{name:'巴黎灰',color:'#c9c6b8'},{name:'奶油砂岩',color:'#dfc6a1'}]}]
 const accents={
  bluestone:[['#b0b9af','#596763'],['#929d96','#424f4d'],['#c4c0b0','#696b62']],
  rosewood:[['#a67b58','#3e2b27'],['#c39d6e','#584330'],['#82705c','#302b2a']],
  'chinese-panel':[['#593a30','#8d5b42'],['#4d5145','#737c61'],['#755236','#ae875d']],
  'ink-plaster':[['#697e78','#afb8b0'],['#8e8b80','#ccc8ba'],['#607d7c','#8b9f9f']],
  'euro-marble':[['#434640','#aaa294'],['#686663','#b2a69a'],['#788879','#b9ad95']],
  'euro-boiserie':[['#c3a76b','#e0d2b6'],['#b6a57b','#b1b9a5'],['#c0c7ca','#a5b7c0']]
 }
 const byId=new Map(entries.map(e=>[e.id,e])), cache=new Map(), textures=new WeakMap()
 const hex=(c,f)=>typeof c==='string'&&/^#?[0-9a-f]{6}$/i.test(c)?'#'+c.slice(-6).toLowerCase():f
 const rgb=c=>[parseInt(c.slice(1,3),16),parseInt(c.slice(3,5),16),parseInt(c.slice(5,7),16)]
 const clamp=n=>Math.max(0,Math.min(255,n))
 const tone=(c,n)=>'rgb('+rgb(c).map(v=>Math.round(clamp(v+n))).join(',')+')'
 const lerp=(a,b,t)=>a+(b-a)*t
 const tau=2*Math.PI
 const mod=(x,n)=>((x%n)+n)%n
 function hash(x,y,k=57){let h=Math.imul(x+911,374761393)^Math.imul(y+233,668265263)^k;h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967295}
 function noise(x,y,n,m,k){const X=Math.floor(x),Y=Math.floor(y),u=x-X,v=y-Y,a=u*u*(3-2*u),b=v*v*(3-2*v)
  const h=(i,j)=>hash(mod(i,n),mod(j,m),k)
  return lerp(lerp(h(X,Y),h(X+1,Y),a),lerp(h(X,Y+1),h(X+1,Y+1),a),b)-.5
 }
 function canvasOf(w,h){const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;return canvas}
 function paint(canvas,fn){const w=canvas.width,h=canvas.height,c=canvas.getContext('2d',{alpha:false}),img=c.createImageData(w,h),d=img.data
  for(let j=0,p=0;j<h;j++)for(let i=0;i<w;i++,p+=4){const [base,n]=fn(i/(w-1),j/(h-1),i,j);d[p]=clamp(base[0]+n);d[p+1]=clamp(base[1]+n);d[p+2]=clamp(base[2]+n);d[p+3]=255}
  c.putImageData(img,0,0);return c
 }
 function stone(canvas,base,trim,lower,columns=3,rows=6){
  const B=rgb(base),L=rgb(lower),H=rgb(trim)
  return paint(canvas,(x,y,i,j)=>{
   const jrow=Math.floor(y*rows),r=mod(jrow,rows),u=x*columns+(r%2)*.5,ci=Math.floor(u),ciw=mod(ci,columns),a=u-ci,b=y*rows-jrow
   const d=Math.min(a,1-a,b,1-b),p=hash(ciw,r,41)
   const fleck=noise(x*48,y*64,48,64,59)*10+noise(x*12,y*16,12,16,47)*12+noise(x*4,y*8,4,8,44)*10+noise(x*103,y*127,103,127,77)*8
   if(d<.013)return [L, fleck*.75-10]
   if(a<.026||b<.026)return [H,fleck-8]
   if(a>.974||b>.974)return [B,fleck-20]
   return [B,(p-.5)*24+fleck]
  })
 }
 function wood(canvas,base,trim,lower){
  const B=rgb(base),L=rgb(lower),H=rgb(trim),count=10,length=3
  return paint(canvas,(x,y)=>{
   // 行间错缝；同一板的倾斜纹理由周期噪声和波纹构成。
   const row=Math.floor(y*count),r=mod(row,count),b=y*count-row,offset=hash(r,9,111),p=x*length+offset,col=Math.floor(p),a=p-col,ci=mod(col,length)
   const broad=noise(x*5,y*90,5,90,53)*22,warp=noise(x*5,y*12,5,12,82)*3
   const grain=Math.sin(tau*(y*101+warp*.5+Math.sin(x*tau*2)*.8))*3+Math.sin(tau*(y*197+warp))*1.8+broad+noise(x*23,y*160,23,160,13)*12
   const swirl=noise(x*13,y*38,13,38,64)
   if(b<.017||a<.005)return [L,grain*.24-10]
   if(b<.033||a<.013)return [H,grain*.3-10]
   if(b>.985||a>.989)return [B,grain-22]
   return [B,(hash(ci,r,92)-.5)*35+grain+(Math.abs(swirl)>.34?-8:0)]
  })
 }
 function plaster(canvas,base,accent){
  const B=rgb(base),A=rgb(accent)
  return paint(canvas,(x,y)=>{
   const weather=noise(x*4,y*6,4,6,31)*8+noise(x*9,y*13,9,13,50)*5+noise(x*53,y*71,53,71,55)*8
   const wash=Math.max(0,noise(x*3,y*4,3,4,77)-.22)*.18
   return [B.map((b,i)=>b+(A[i]-b)*wash),weather]
  })
 }
 function clouds(c,w,h,trim,subtle=.14){
  c.save();c.scale(w/512,h/768);c.strokeStyle=trim;c.globalAlpha=subtle;c.lineWidth=1.8;c.lineCap='round';c.lineJoin='round'
  // 两排交错的手绘灵芝如意云头，边缘复制保证横纵重复。
  for(let j=-1;j<=3;j++)for(let i=-1;i<=2;i++){
   const x=i*256+(j%2)*128,y=j*384+110
   c.save();c.translate(x,y)
   c.beginPath();c.moveTo(-100,22);c.bezierCurveTo(-65,22,-56,-15,-26,-11);c.bezierCurveTo(-18,-43,19,-41,28,-12);c.bezierCurveTo(40,-32,77,-24,73,-1);c.bezierCurveTo(102,-16,118,6,103,22);c.bezierCurveTo(75,43,36,25,36,13);c.bezierCurveTo(36,1,56,-1,54,10);c.stroke()
   c.beginPath();c.moveTo(-67,31);c.bezierCurveTo(-20,50,7,28,11,16);c.bezierCurveTo(17,0,-7,-11,-13,3);c.bezierCurveTo(-19,17,-2,23,1,12);c.stroke();c.restore()
  }
  c.restore()
 }
 function panels(canvas,base,trim,lower){
  const c=plaster(canvas,base,lower),w=canvas.width,h=canvas.height
  c.save();c.scale(w/512,h/768)
  const rect=(x,y,w,h,col)=>{c.fillStyle=col;c.fillRect(x,y,w,h)}
  const beam=(x,y,w,h,col)=>{
   rect(x,y,w,h,tone(col,-19));rect(x+3,y+3,w-6,h-6,col);rect(x+3,y+3,w-6,2,tone(col,24));rect(x+3,y+3,2,h-6,tone(col,13));rect(x+3,y+h-5,w-6,2,tone(col,-17))
  }
  rect(0,528,512,240,lower)
  for(const x of [-22,234,490])beam(x,0,44,768,trim)
  for(const y of [0,86,514,718])beam(0,y,512,50,trim)
  for(const x of [43,299]){
   beam(x,574,170,119,trim);rect(x+12,586,146,95,tone(lower,-6))
   c.strokeStyle=tone(lower,23);c.lineWidth=3;c.strokeRect(x+21,595,128,77)
   c.strokeStyle=tone(trim,14);c.lineWidth=2;c.strokeRect(x+26,600,118,67)
   // 中式回纹边框：单折线四角，中央留白，保持缩略图清晰。
   for(const a of [-1,1])for(const b of [-1,1]){
    c.save();c.translate(x+85+a*56,633+b*30);c.scale(a,b)
    c.beginPath();c.moveTo(-29,0);c.lineTo(0,0);c.lineTo(0,-23);c.lineTo(-20,-23);c.lineTo(-20,-8);c.lineTo(-7,-8);c.stroke();c.restore()
   }
  }
  c.restore();clouds(c,w,h,trim,.07)
  return c
 }
 function marble(canvas,base,trim,lower){
  const B=rgb(base),A=rgb(trim),L=rgb(lower)
  return paint(canvas,(x,y,i,j)=>{
   const a=x*4-Math.floor(x*4),b=y*4-Math.floor(y*4),d=Math.min(a,1-a,b,1-b)
   const dark=(Math.floor(x*4)+Math.floor(y*4))%2, color=dark?A:B
   const wave=Math.sin(Math.PI*2*(x*3+y*4+noise(x*7,y*6,7,6,81)*.85))
   const vein=Math.pow(1-Math.abs(wave),12)*(dark?27:-35)
   const fleck=noise(x*42,y*37,42,37,19)*7+noise(x*11,y*13,11,13,32)*9
   if(d<.009)return [L,fleck-10]
   if(a<.018||b<.018)return [color,fleck+14]
   if(a>.985||b>.985)return [color,fleck-14]
   return [color,vein+fleck]
  })
 }
 function europeanPanels(canvas,base,trim,lower){
  const c=plaster(canvas,base,lower),w=canvas.width,h=canvas.height
  c.save();c.scale(w/512,h/768)
  function rect(x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h)}
  function mould(x,y,w,h,r=0){
   for(const [n,col,th] of [[0,tone(trim,-24),5],[5,tone(trim,26),4],[11,trim,3],[15,tone(trim,-12),1.5]]){
    c.strokeStyle=col;c.lineWidth=th;c.beginPath();c.roundRect(x+n,y+n,w-2*n,h-2*n,Math.max(0,r-n/2));c.stroke()
   }
  }
  rect(0,542,512,226,lower);rect(0,523,512,14,tone(trim,-20));rect(0,537,512,11,tone(trim,21));rect(0,550,512,5,tone(trim,-12))
  rect(0,0,512,22,trim);rect(0,20,512,5,tone(trim,24));rect(0,744,512,24,tone(trim,-2));rect(0,741,512,4,tone(trim,23))
  mould(36,56,440,440,20);mould(55,75,402,402,15)
  mould(43,578,426,137,9)
  // Restrained gilded anthemion and corner scrollwork, not copied ornament.
  c.strokeStyle=trim;c.fillStyle=trim;c.lineWidth=2;const cx=256,cy=104
  for(const sign of [-1,1]){c.beginPath();c.moveTo(cx,cy+28);c.bezierCurveTo(cx+sign*38,cy+17,cx+sign*71,cy-14,cx+sign*84,cy+8);c.bezierCurveTo(cx+sign*94,cy+29,cx+sign*65,cy+32,cx+sign*65,cy+16);c.stroke()}
  for(let k=-2;k<=2;k++){c.save();c.translate(cx,cy+20);c.rotate(k*.29);c.beginPath();c.ellipse(0,-15,3.3,19,0,0,Math.PI*2);c.fill();c.restore()}
  c.restore();return c
 }
 function tile(id,v=0,colors={}){
  const d=byId.get(id);if(!d)return null
  if(!Number.isInteger(v)||!d.variants[v])v=0
  const [a,b]=accents[id][v],base=hex(colors.base,d.variants[v].color),trim=hex(colors.trim,a),lower=hex(colors.lower,b)
  const thumbnail=colors.thumbnail===true,key=[id,v,base,trim,lower].join('/')
  if(!thumbnail&&cache.has(key)){const r=cache.get(key);cache.delete(key);cache.set(key,r);return {...r}}
  const [w,h]=({bluestone:[2.4,2.4],rosewood:[3.6,2.2],'chinese-panel':[1.8,2.88],'ink-plaster':[2.4,3.6],'euro-marble':[2.4,2.4],'euro-boiserie':[1.65,2.88]})[id]
  const px=thumbnail?240:512,canvas=canvasOf(px,Math.round(px*h/w))
  if(id==='bluestone')stone(canvas,base,trim,lower)
  else if(id==='rosewood')wood(canvas,base,trim,lower)
  else if(id==='chinese-panel')panels(canvas,base,trim,lower)
  else if(id==='euro-marble')marble(canvas,base,trim,lower)
  else if(id==='euro-boiserie')europeanPanels(canvas,base,trim,lower)
  else {const c=plaster(canvas,base,lower);clouds(c,canvas.width,canvas.height,trim,.16)}
  const result={canvas,w,h,panel:false,trim,lower}
  if(!thumbnail){cache.set(key,result);if(cache.size>14)cache.delete(cache.keys().next().value)}
  return {...result}
 }
 function facadeTile(T,style){
  const d=facades.find(f=>f.id===style?.id);if(!d)return null
  let map=textures.get(T);if(!map){map=new Map();textures.set(T,map)}
  const colors=style.colors||{},base=hex(colors.base,d.tones[style.v]?.color||d.tones[0].color),lower=hex(colors.lower,d.lower),trim=hex(colors.trim,d.trim)
  const skirt=style.skirt??d.skirt,band=Number.isFinite(style.band)?Math.max(.25,Math.min(1.5,style.band)):.72
  const key=[d.id,base,lower,trim,skirt,band].join('/');if(map.has(key))return map.get(key)
  const ca=canvasOf(512,768),c=plaster(ca,base,lower),w=ca.width,h=ca.height
  if(d.id==='euro-limestone'){
   stone(ca,base,toneHex(base,18),toneHex(base,-31),4,12)
   // slim stringcourse across horizontal repeat, rather than fake window graphics.
   c.fillStyle=tone(trim,-13);c.fillRect(0,0,w,13);c.fillStyle=trim;c.fillRect(0,1,w,8);c.fillStyle=tone(trim,22);c.fillRect(0,1,w,2)
  }
  if(skirt!=='none'){
   const y=h-Math.round(band*160),sk=canvasOf(w,h)
   if(['lap','vertical','panel'].includes(skirt))wood(sk,lower,toneHex(lower,15),trim)
   else stone(sk,lower,toneHex(lower,20),toneHex(lower,-27),skirt==='brick'||skirt==='longbrick'?8:5,skirt==='brick'||skirt==='longbrick'?36:16)
   c.drawImage(sk,0,y,w,h-y,0,y,w,h-y)
   c.fillStyle=tone(trim,-15);c.fillRect(0,y-8,w,10);c.fillStyle=trim;c.fillRect(0,y-12,w,11)
   c.fillStyle=tone(trim,18);c.fillRect(0,y-12,w,2)
  }
  const result=new T.CanvasTexture(ca);result.colorSpace=T.SRGBColorSpace;result.wrapS=result.wrapT=T.RepeatWrapping;result.repeat.set(1/3.2,1/4.8);result.anisotropy=4
  map.set(key,result);if(map.size>32){const first=map.keys().next().value;map.get(first).dispose();map.delete(first)}
  return result
 }
 function toneHex(c,n){return '#'+rgb(c).map(v=>Math.round(clamp(v+n)).toString(16).padStart(2,'0')).join('')}
 return {entries,tile,facades,facadeTile}
})()
if(typeof globalThis!=='undefined')globalThis.DreamNativeSurfaces=DreamNativeSurfaces
if(typeof module==='object'&&module.exports)module.exports=DreamNativeSurfaces
