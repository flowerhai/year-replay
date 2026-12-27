'use strict';
const $=id=>document.getElementById(id);
const report=JSON.parse($('data').textContent), {stats:s,tracks,title,deck,demo,raw}=report, zh=report.lang==='zh';
const {year,count,days,monthly,echoes}=s, t=(cn,en)=>zh?cn:en;
const words={
  share:t('分享卡片','Share card'),play:t('开始回放','Play stories'),flip:t('点磁带，翻到另一面','Tap the tape to flip'),
  days:t('有记录的日子','days with entries'),count:t('条记录','entries'),span:t('个活跃月','active months'),
  stories:t('年度选集','Track list'),notes:t('看记录摘录','Read excerpts'),rhythm:t('这一年的节奏','Your rhythm'),
  scope:t('来源和统计方式','Sources & counting'),reveal:t('在图片和文案里加上私人标题','Include my private title on the card and in the caption'),
  save:t('保存 PNG','Save PNG'),copy:t('复制配文','Copy caption')
};
function put(id,text){$(id).textContent=text}
function make(parent,tag,txt,cls){
  const el=document.createElement(tag);parent.appendChild(el);
  if(txt!=null)el.textContent=txt;
  if(cls)el.className=cls;
  return el
}
const pad=n=>String(n).padStart(2,'0'), number=n=>n.toLocaleString(zh?'zh-CN':'en-US');
document.documentElement.lang=zh?'zh-CN':'en';
document.title=year+' · Year Replay'+(demo?' / Demo':'');
document.querySelectorAll('[data-i]').forEach(e=>e.textContent=words[e.dataset.i]);
put('stamp',demo?'DEMO   /   '+year:'VOL. '+year);
put('edition',(demo?t('虚构样例  /  ','FICTIONAL DEMO  /  '):'')+year+t('  ·  我的 AI 年度回放','  /  MY YEAR WITH AI'));
put('h1',title[0]);put('h2',title[1]);put('deck',deck);
const probe=document.createElement('canvas').getContext('2d');probe.font='900 100px '+sans;
let units=Math.max(...title.map(str=>probe.measureText(str).width/100));
if(units>5.2){
  $('cover').style.setProperty('--headline','clamp(32px,'+Math.min(6.6,39/units)+'vw,'+Math.round(556/units)+'px)');
  $('cover').style.setProperty('--mobile','max(30px,'+Math.min(15,85/units)+'vw)')
}
put('days',number(days));put('count',number(count));put('span',monthly.filter(Boolean).length);
if(count>=10000)$('count').style.fontSize='clamp(18px,3.4vw,42px)';
put('n',pad(tracks.length)+' '+(tracks.length===1?'TRACK':'TRACKS'));
put('privacy',demo?t('虚构样例 · 无真实聊天记录','Fictional demo · No real chats'):t('私人回放 · 请只分享预览过的卡片','Private replay · Review your card before sharing'));
const max=Math.max(...monthly);
monthly.forEach((n,i)=>{
  for(let j=0;j<7;j++){
    const line=make($('wave'),'i');
    line.style.height=(5+Math.round(95*n/max*(.48+.52*Math.abs(Math.cos(i*4+j*2)))))+'%';
    if(n===max)line.style.background=red
  }
  const slot=make($('bars'),'div');
  slot.title=year+'-'+pad(i+1)+' · '+number(n);
  make(slot,'b',n);let col=make(slot,'i');
  if(String(n).length>3)slot.firstElementChild.classList.add('tall');
  col.style.height=(n?Math.max(n/max*69,1):.5)+'%';
  if(n===max||!n)col.style.background=n?red:'#c7c6bf';
  make(slot,'span',pad(i+1))
});
put('peak',t('单月最多 '+number(max)+' 条记录','Monthly peak · '+number(max)+(max===1?' entry':' entries')));
put('range',s.first+'  —  '+s.last+'   /   '+s.tz);
let heading,tag;
if(echoes.length){
  const [phrase,n]=echoes[0], quote=zh?'「'+phrase+'」':'“'+phrase+'”';
  put('pname',t('反复出现的词  /  ON REPEAT','ON REPEAT'));
  put('echo',quote);
  put('fact',t('在 '+number(n)+' 条记录里读到了它。'+(echoes.length>1?'还有'+echoes.slice(1).map(([p,v])=>'「'+p+'」'+number(v)+' 条').join('、')+'。':''),
    'Found in '+number(n)+' entries.'+(echoes.length>1?' Also in rotation: '+echoes.slice(1).map(([p,v])=>'“'+p+'” × '+v).join(', ')+'.':'')));
  heading=zh?[n+' 条里都有',quote]:['On repeat:',quote];
  tag=t('每条发言只算一次。',n+' entries with this phrase.')
}else{
  put('pname',t('记忆切片  /  MIX','IN THE MIX'));
  put('echo',t(days+' 天',days+(days===1?' day':' days')));
  put('fact',t('从 '+s.first+' 到 '+s.last+'，挑了 '+tracks.length+' 段回忆放进这盘磁带。',
    tracks.length+' tracks from '+s.first+' to '+s.last+'.'));
  heading=zh?['我的 '+year+'，','录了 '+days+' 天。']:['My '+year,days+(days===1?' day.':' days.')];
  tag=t('这一盘，装着 '+tracks.length+' 段回忆。',tracks.length+(tracks.length===1?' track on tape.':' tracks on tape.'))
}
const sources=Object.entries(s.sources).map(([k,v])=>k+' × '+v).join(' · ');
const skip=Object.entries(s.skipped).map(([k,v])=>k+' × '+v).join(' · ');
put('method',sources+'\n'+(report.portable?t(
 '按输入的日期和行数统计。重复行也会计入。口头禅来自预设的固定短语，每行只查前 220 字，每个短语最多计入一次。摘录可能含有私人信息。',
 'Counts dated input lines, including repeats. Preset phrases count once per line in the first 220 characters. Excerpts may contain private information.'):t(
  '统计所选资料中有日期、可辨认的用户发言或笔记。相同来源、时间及处理后摘录只记一次。月份空白仅代表未读到记录。口头禅按预设短语在每条记录前 220 字内的命中计数，每条至多一次。摘录可能已截短或遮盖，私人信息仍可能保留。',
  'Counts dated user entries or notes from the chosen sources. Matching source, time and cleaned excerpt count once. Gaps mean no records found. Phrases use a fixed shortlist, once per entry in the first 220 characters. Excerpts may be shortened or masked and may still contain private details.'))+
  (skip?'\n'+t('跳过项','Skipped')+' · '+skip:''));
let side='A',current=0;
function paint(angle=0){
  const c=$('tape').getContext('2d');c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,820,520);
  tape(c,year,side,count,days,angle);
  $('flip').setAttribute('aria-label',t('磁带 '+side+' 面，点击翻面','Tape side '+side+', flip'));
}
paint();
const quiet=matchMedia('(prefers-reduced-motion: reduce)');
$('flip').onclick=()=>{
  if($('flip').classList.contains('turn'))return;
  $('flip').classList.add('turn');
  setTimeout(()=>{
    side=side==='A'?'B':'A';paint(1.7);$('flip').classList.remove('turn');
    $('flip').setAttribute('title',side==='B'?words.rhythm:words.stories)
  },quiet.matches?0:230)
};
function play(idx){
  current=idx;
  let item=tracks[idx];
  put('which','TRACK '+pad(idx+1)+'   /   '+item.quotes[0].date.replaceAll('-','.')+(item.quotes[0].time?'  '+item.quotes[0].time:''));
  put('name',item.title);put('body',item.body);$('notes').open=false;$('notes').hidden=raw;
  $('quotes').replaceChildren();
  item.quotes.forEach(q=>{
    const block=make($('quotes'),'blockquote');
    make(block,'small',q.date+(q.time?' '+q.time:'')+'   /   '+q.source);
    make(block,'div',q.text)
  });
  $('progress').replaceChildren();
  Array.from($('list').children).forEach((b,i)=>{
    b.setAttribute('aria-current',i===idx?'true':'false');
    if(i===idx)$('list').scrollLeft=b.offsetLeft-$('list').firstElementChild.offsetLeft;
    let dot=make($('progress'),'i');if(i<=idx)dot.style.background=red
  });
  $('prev').disabled=!idx;
  put('nextlabel',idx===tracks.length-1?t('翻到 B 面','Side B'):t('下一段','Next'))
}
tracks.forEach((track,i)=>{
  const btn=make($('list'),'button');
  make(btn,'span',pad(i+1),'mono');btn.append(document.createTextNode(track.title));
  btn.onclick=()=>play(i)
});
play(0);
$('prev').onclick=()=>{if(current)play(current-1)};
$('next').onclick=()=>{
  if(current===tracks.length-1){side='B';paint();$('rhythm').scrollIntoView();return}
  play(current+1);
  if($('stories').getBoundingClientRect().top<0)$('stories').scrollIntoView()
};
const themes=[];
function addTheme(name,lines,caption){
  make($('flavor'),'option',name).value=String(themes.length);
  themes.push([lines,caption])
}
addTheme(t('年度封面','Annual mix'),heading,tag);
$('flavor').onchange=refresh;
function refresh(){
  const custom=$('reveal').checked;
  $('flavor').disabled=custom;
  const [pick,detail]=themes[$('flavor').selectedIndex]||themes[0];
  const lines=custom?title:pick;
  const note=custom?(!$('partial').hidden?t('部分记录 · ','Partial · '):'')+t('年度选集  /  '+tracks.length+' 段回忆','Personal mix  /  '+tracks.length+' tracks'):detail;
  drawCard($('card'),{year,count,days,heading:lines,tag:note,zh,demo});
  $('card').setAttribute('aria-label',lines.join(' ')+'. '+note);
  put('warning',custom?t('标题已加入。请检查人名、公司名和敏感细节。','Title included. Check for names and private details.'):
    t('仅包含统计、固定短语和项目地址。请只发卡片，完整 HTML 含私人摘录。','Only stats, preset phrases and the project URL. Keep the HTML private.'));
  $('caption').value=(demo?t('【虚构样例】','[Fictional demo] '):'')+lines.join(zh?'':' ')+
    (custom?'':'\n'+note)+t('\n我的 '+year+' AI 年度回放。换你猜猜，自己最常对 AI 说什么？','\nMy '+year+' with AI. What do you say on repeat?')+
    '\nhttps://github.com/flowerhai/year-replay';
  $('caption').hidden=true;put('status','')
}
$('share').onclick=$('share2').onclick=()=>{
  $('reveal').checked=false;$('flavor').selectedIndex=Number($('flavor').dataset.favorite||0);refresh();$('dialog').showModal()
};
$('close').onclick=()=>$('dialog').close();
$('reveal').onchange=refresh;
$('save').onclick=()=>{
  const link=document.createElement('a');link.download='year-replay-'+year+(demo?'-demo':'')+'.png';
  link.href=$('card').toDataURL('image/png');link.click();
  put('status',t('已请求下载 PNG。','PNG download requested.'))
};
$('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText($('caption').value);put('status',t('配文已复制。','Caption copied.'))}
  catch{ $('caption').hidden=false;$('caption').select();put('status',t('请手动复制上面的文字。','Select and copy the text above.')) }
};
