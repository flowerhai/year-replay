// A hand-drawn Type I cassette, shared by the player and the local PNG encoder.
const ink='#161b26', paper='#fff6da', red='#f44c20', blue='#244ac9';
const sans='"Helvetica Neue",Arial,"PingFang SC","Microsoft YaHei",sans-serif';
function box(c,x,y,w,h,r,fill,border,width=1){
  c.beginPath();
  r=Math.min(r,w/2,h/2);
  c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);
  c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath();
  if(fill){c.fillStyle=fill;c.fill()}
  if(border){c.strokeStyle=border;c.lineWidth=width;c.stroke()}
}
function circle(c,x,y,r,fill,border,width=1){
  c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fillStyle=fill;c.fill();
  if(border){c.strokeStyle=border;c.lineWidth=width;c.stroke()}
}
function label(c,text,x,y,size,color,weight=700,face=sans,max=1200){
  c.fillStyle=color;c.font=weight+' '+size+'px '+face;c.fillText(text,x,y,max)
}
function grain(c,w,h,n){
  let seed=939;
  function next(){seed=seed*16807%2147483647;return seed/2147483647}
  c.save();
  for(let i=0;i<n;i++){
    c.fillStyle=i%2?'rgba(55,35,16,.095)':'rgba(255,255,245,.14)';
    c.fillRect(next()*w,next()*h,1.3,1.6);
  }
  c.restore()
}
function tape(c,year,side,entries,days,angle=0){
  c.save();
  const a=side==='A',shell=a?blue:'#e74922',shade=a?'#0c266f':'#982911';
  let g=c.createLinearGradient(70,0,250,510);
  g.addColorStop(0,a?'#476cee':'#f86939');g.addColorStop(.45,shell);g.addColorStop(1,a?'#142e9b':'#c43514');
  box(c,6,12,808,504,32,shade,'#101c44',4);
  box(c,6,4,808,504,32,g,'#101b3c',4);
  box(c,11,9,798,492,28,null,'#ffffff65',3);
  box(c,20,18,780,472,22,null,shade,2);
  for(let i=0;i<78;i++){
    [27,774].forEach(x=>box(c,x,60+i*4.9,19,2,1,i%2?'#ffffff55':shade))
  }
  box(c,51,31,718,370,25,shade,'#fff6e455',2);
  box(c,58,38,704,374,20,paper,'#0b215a',3);
  c.save();c.clip();
  box(c,58,148,704,198,0,ink);
  [red,'#ff832e','#ffba33',paper,shell].forEach((color,i)=>{
    box(c,54,181+i*25,712,25.5,0,color)
  });
  box(c,78,56,64,65,7,ink);
  label(c,side,90,107,50,paper,900);
  label(c,'YEAR REPLAY',160,91,34,ink,900);
  label(c,a?'PERSONAL RECORDINGS':'ACTIVITY MIX',162,117,17,ink,700,'monospace');
  label(c,String(year),493,120,96,a?blue:red,900,sans,241);
  box(c,74,133,668,3,0,ink);
  box(c,159,161,502,177,87,paper,ink,6);
  box(c,169,171,482,157,78,'#101522',ink,4);
  box(c,304,199,210,100,16,'#596071','#2c3546',4);
  c.save();c.clip();
  for(const x of [252,568]){
    for(let r=x===252?163:130;r>42;r-=3.2){
      circle(c,x,249,r,'#251f25','#483530',1)
    }
  }
  box(c,300,200,225,100,0,'#07163930');
  for(let i=0;i<9;i++)box(c,353+i*14,240,2,i%2?13:22,0,'#fffbdbcc');
  c.restore();
  for(const x of [252,568]){
    c.save();c.translate(x,249);c.rotate(angle+(x===252?.4:0));
    circle(c,0,0,65,'#262d3b','#555e6b',2);circle(c,0,0,55,'#f3ead4','#0b101b',4);
    circle(c,0,0,43,'#121a2d','#929593',3);
    for(let i=0;i<6;i++){box(c,-7,-46,14,19,2,'#f7f0de');c.rotate(Math.PI/3)}
    circle(c,0,0,27,'#17203a');c.restore()
  }
  label(c,a?'AI  /  MIX':String(days)+' DAYS',80,390,30,ink,900,sans,198);
  label(c,a?'TYPE I   •   NORMAL BIAS':String(entries)+' ENTRIES',296,388,17,ink,700,'monospace',248);
  for(let i=0;i<49;i++)box(c,580+3.13*i,362,1+(i*i%7)%3,31,0,ink);
  grain(c,810,490,22500);
  c.restore();
  for(let i=0;i<9;i++){
    for(const x of [59,655])box(c,x,431+i*5,106,2,1,'#ffffff30')
  }
  c.beginPath();c.moveTo(170,505);c.lineTo(201,413);c.quadraticCurveTo(203,403,216,403);
  c.lineTo(604,403);c.quadraticCurveTo(617,403,620,413);c.lineTo(650,505);c.closePath();
  c.fillStyle=shell;c.fill();c.strokeStyle=shade;c.lineWidth=4;c.stroke();
  box(c,210,415,400,2,1,'#ffffff60');
  for(const x of [237,583])circle(c,x,469,16,'#111932','#ffffff77',3);
  for(const x of [306,514])box(c,x-14,441,28,29,5,'#111932','#ffffff55',3);
  for(const [x,y] of [[36,34],[784,34],[36,475],[784,475],[410,449]]){
    circle(c,x,y,14,shade,'#ffffff44',2);circle(c,x,y,10,'#c1c8cd',ink,2);
    c.save();c.translate(x,y);c.rotate(x*.22);box(c,-7,-2,14,4,1,ink);box(c,-2,-7,4,14,1,ink);c.restore()
  }
  c.restore()
}
function drawCard(canvas,{year,count,days,heading,tag,zh,demo}){
  const c=canvas.getContext('2d');
  c.save();c.fillStyle='#f7f2e5';c.fillRect(0,0,1600,1000);
  grain(c,1600,1000,72000);
  for(const x of [80,108]){
    c.beginPath();c.moveTo(x,72);c.lineTo(x+29,92);c.lineTo(x,112);c.fillStyle=red;c.fill()
  }
  label(c,'Year Replay',155,108,46,ink,850);
  label(c,demo?'DEMO   /   '+year:'AI MIX   /   '+year,1210,106,36,ink,700,'monospace',308);
  box(c,80,149,1440,3,0,ink);
  circle(c,94,263,11,red);label(c,zh?'我的 AI 年度回放':'MY YEAR WITH AI',122,275,36,ink,750);
  let size=134;
  while(size>45){
    c.font='900 '+size+'px '+sans;
    if(heading.every(t=>c.measureText(t).width<=684))break;
    size-=2
  }
  heading.forEach((line,i)=>label(c,line,75,469+i*(size+25),size,i?red:ink,900,sans,684));
  label(c,tag,82,741,34,ink,600,sans,680);
  c.save();c.translate(1142,487);c.rotate(-.162);c.scale(.874,.874);c.translate(-410,-260);
  c.shadowColor='#0d102156';c.shadowBlur=35;c.shadowOffsetY=26;
  box(c,11,13,798,497,30,ink);c.shadowColor='transparent';tape(c,year,'A',count,days);c.restore();
  box(c,80,829,1440,3,0,ink);
  label(c,zh?days+' 天   /   '+count+' 条记录':days+' DAYS   /   '+count+' ENTRIES',80,921,40,ink,750,sans,640);
  label(c,'github.com/flowerhai/year-replay',837,917,34,ink,600,'monospace',685);
  c.restore()
}
