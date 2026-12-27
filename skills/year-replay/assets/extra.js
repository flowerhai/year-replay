// Aggregate-only B-side. Never put a private excerpt into a public theme.
function mix(a){
  const root=$('extras'), sum=arr=>arr.reduce((x,y)=>x+y,0);
  const peak=obj=>Object.entries(obj).sort((a,b)=>b[1]-a[1])[0];
  const md=d=>zh?Number(d.slice(5,7))+' 月 '+Number(d.slice(8,10))+' 日':d.slice(5,10);
  const entries=n=>number(n)+t(' 条',n===1?' entry':' entries');
  const themesOfDay=[['daily',t('发言','Entries')],['sessionsByDate',t('对话','Threads')],['tokens','Tokens']].filter(([k])=>a[k]&&Object.keys(a[k]).length);
  const [date,dn]=peak(a.daily), [streak,from,to]=a.streak;
  const timed=sum(a.hours), hour=a.hours.indexOf(Math.max(...a.hours));
  const clock=h=>pad(h)+':00', time=h=>clock(h)+'–'+pad(h)+':59';
  const dow=t(['周一','周二','周三','周四','周五','周六','周日'],['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']);
  const week=a.week.indexOf(Math.max(...a.week));
  const pct=(n,total)=>(100*n/total).toFixed(1)+'%';
  const voice=s.voice||[], exact=[...voice].sort((a,b)=>b[2]-a[2])[0];
  const quote=p=>t('「'+p+'」','“'+p+'”');
  const quiz=[];
  function question(prompt,items,labels,answer){
    const rank=items.map((n,i)=>[i,n]).sort((a,b)=>b[1]-a[1]);
    if(rank.length<3||rank[0][1]===rank[1][1])return;
    const choices=rank.slice(0,3).map(p=>p[0]).sort((a,b)=>a-b);
    quiz.push({prompt,choices:choices.map(i=>labels[i]),key:choices.indexOf(rank[0][0]),answer})
  }
  if(timed)question(t('你最常在哪个时段出没？','Which hour got the most entries?'),a.hours,a.hours.map((_,h)=>time(h)),
    time(hour)+'   /   '+entries(a.hours[hour])+'   ·   '+pct(a.hours[hour],timed));
  if(voice.length>=3)question(t('哪句话出现的次数最多？','Which phrase shows up most?'),voice.map(r=>r[1]),voice.map(r=>quote(r[0])),
    quote(voice[0][0])+'   /   '+entries(voice[0][1]));
  question(t('哪天最容易打开话匣子？','Which weekday got the most entries?'),a.week,dow,dow[week]+'   /   '+entries(a.week[week]));
  if(quiz.length&&count>=6){
    const box=$('quiz');box.hidden=false;
    let i=0,score=0;
    function ask(){
      box.replaceChildren();
      const q=quiz[i];
      make(box,'small','POP QUIZ   /   '+pad(i+1)+' — '+pad(quiz.length));
      make(box,'h3',q.prompt);
      const choices=make(box,'div',null,'choices'),result=make(box,'div',null,'result');
      result.setAttribute('aria-live','polite');
      q.choices.forEach((v,j)=>{
        const b=make(choices,'button',v);
        b.onclick=()=>{
          for(const btn of choices.children)btn.disabled=true;
          choices.children[q.key].classList.add('right');
          if(j===q.key)score++;
          const done=i===quiz.length-1;
          make(result,'span',(j===q.key?t('猜中了！ ','Got it! '):t('答案是 ','It was '))+q.answer);
          if(done)make(result,'strong',t('答对 ','Score ')+score+' / '+quiz.length);
          else make(result,'button',t('下一题 →','Next →')).onclick=()=>{i++;ask();box.querySelector('.choices button').focus({preventScroll:true})}
        }
      })
    }
    ask()
  }
  addTheme(t('最忙的一天','Peak day'),[md(date),t('发了 '+number(dn)+' 条',entries(dn))],t('全年单日最多','My busiest day on tape'));
  if(streak>1)addTheme(t('最长连击','Streak'),t(['连续 '+streak+' 天，','天天都来。'],[streak+' days','in a row.']),from+' — '+to);
  if(timed)addTheme(t('出没时间','Peak hour'),[t('我最常出没在','Find me at'),time(hour)],entries(a.hours[hour])+'   /   '+pct(a.hours[hour],timed));
  if(exact&&exact[2]>=2){
    const [phrase,total,alone]=exact;
    addTheme(t('复读机','On repeat'),t(['有 '+number(alone)+' 次，','我只说'+quote(phrase)],['Just '+quote(phrase),number(alone)+' times.']),
      t('算上长句，一共 '+number(total)+' 条。','In '+number(total)+' messages in all.'));
    if(alone>=4){
      put('pname',t('年度快捷键  /  ON REPEAT','MY SHORTCUT'));
      put('echo',quote(phrase));
      put('fact',t(number(total)+' 条发言里出现过这句话。其中 '+number(alone)+' 次，你打完这句就按了发送。',
        'It appeared in '+number(total)+' entries. In '+number(alone)+', that was the whole message.'));
      $('flavor').dataset.favorite=String(themes.length-1)
    }
  }
  if(a.threads){
    const [busy,n]=peak(a.sessionsByDate);
    addTheme(t('多线并行','Most threads'),[md(busy),t('聊了 '+n+' 个对话',n+' threads')],t('这天的聊天窗口有点忙。','My busiest day by thread count.'))
  }
  const box=make(root,'div',null,'mix');
  const calendar=make(box,'div',null,'calendar');
  const label=make(calendar,'div',null,'label');
  make(label,'small','01   /   REWIND');
  const tabs=make(label,'div',null,'tabs');
  const value=make(calendar,'h3'), details=make(calendar,'p');
  const grid=make(calendar,'div',null,'grid');
  grid.id='calendar';
  const detail=make(calendar,'p',null,'details');
  detail.setAttribute('aria-live','polite');
  const jump=make(calendar,'div',null,'related');
  const browse=make(calendar,'div',null,'browse');
  const earlier=make(browse,'button',t('← 上一个日期','← Previous date'));
  const later=make(browse,'button',t('下一个日期 →','Next date →'));
  function related(d){
    jump.replaceChildren();
    tracks.forEach((track,i)=>{
      if(track.quotes.some(q=>q.date===d)){
        const btn=make(jump,'button','▶  '+track.title);
        btn.onclick=()=>{play(i);$('stories').scrollIntoView()}
      }
    })
  }
  const dayInfo=d=>{
    const text=[d, entries(a.daily[d]||0)];
    if(a.sessionsByDate?.[d])text.push(a.sessionsByDate[d]+t(' 段对话',' threads'));
    if(a.tokens?.[d])text.push(number(a.tokens[d])+' tokens');
    return text.join('   ·   ')
  };
  function draw(metric){
    const values=a[metric], [best,n]=peak(values);
    [...tabs.children].forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.metric===metric)));
    value.textContent=md(best)+'   /   '+(metric==='tokens'?number(n)+' tokens':metric==='daily'?entries(n):n+t(' 段对话',' threads'));
    details.textContent=({daily:t('发言最多的一天。点亮的日期都可以翻看。','Most entries in one day. Select any colored date.'),
      tokens:t('用量最高的一天。仅统计可读的 Codex 计数。','Peak usage in recorded Codex counters.'),
      sessionsByDate:t('这一天，你在最多的对话里发了消息。','The most threads you wrote in on one day.')})[metric];
    grid.replaceChildren();
    const cells=[];
    let currentDay=best;
    function select(cell,d){
      cells.forEach(b=>b.classList.toggle('selected',b===cell));
      detail.textContent=dayInfo(d);currentDay=d;related(d)
    }
    for(let m=1;m<=12;m++){
      const row=make(grid,'div');
      make(row,'small',pad(m));
      const last=new Date(Date.UTC(year,m,0)).getUTCDate();
      for(let day=1;day<=last;day++){
        const d=year+'-'+pad(m)+'-'+pad(day), v=values[d];
        const el=make(row,v?'button':'i');
        if(v){
          cells.push(el);
          el.style.background=v===n?red:'rgba(37,74,201,'+(.25+.75*Math.sqrt(v/n))+')';
          el.dataset.day=d;el.title=dayInfo(d);el.setAttribute('aria-label',el.title);
          el.onclick=el.onfocus=()=>select(el,d);
          el.onpointerenter=()=>{detail.textContent=dayInfo(d)};
          el.onpointerleave=()=>{const selected=grid.querySelector('.selected');if(selected)detail.textContent=selected.title};
          if(d===best)select(el,d)
        }
      }
    }
    function move(delta){
      const i=cells.findIndex(b=>b.dataset.day===currentDay);
      cells[(i+cells.length+delta)%cells.length].click()
    }
    earlier.onclick=()=>move(-1);later.onclick=()=>move(1);browse.hidden=cells.length<2
  }
  for(const [key,name] of themesOfDay){
    const btn=make(tabs,'button',name);
    btn.dataset.metric=key;btn.onclick=()=>draw(key)
  }
  if(themesOfDay.length===1)tabs.hidden=true;
  draw('daily');
  const clockBox=make(box,'div',null,'clockBox');
  make(clockBox,'small','02   /   '+(timed?'24 HOURS':'7 DAYS'));
  const bar=timed?a.hours:a.week, top=Math.max(...bar),idx=bar.indexOf(top);
  const readout=make(clockBox,'h3');
  const counts=make(clockBox,'p');
  const plot=make(clockBox,'div',null,'plot');
  plot.id='clock';
  bar.forEach((v,i)=>{
    const b=make(plot,'button'),line=make(b,'i');
    const label=timed?time(i):dow[i];
    b.setAttribute('aria-label',label+' · '+entries(v));
    line.style.height=Math.max(1,100*v/top)+'%';
    if(v===top)line.style.background=red;
    make(b,'small',timed?(i%4?'':pad(i)):(zh?dow[i].slice(-1):dow[i].slice(0,2)));
    b.onfocus=b.onclick=b.onpointerenter=()=>{
      readout.textContent=label+'   /   '+entries(v);
      counts.textContent=(v===top?t('最高峰 · ','Peak · '):'')+pct(v,timed||count)+t(timed?' 的带时间发言':' 的全年记录',timed?' of timed entries':' of entries')
    };
    if(i===idx)b.onclick()
  });
  make(clockBox,'p',t('全年'+dow[week]+'的发言最多，共 '+a.week[week]+' 条。',dow[week]+' led with '+entries(a.week[week])+'.')+
    (timed&&timed<count?t(' 其中有 '+(count-timed)+' 条全年记录缺少时刻，小时图已略过。',' Hourly chart excludes '+(count-timed)+' date-only entries.'):''));
  const facts=make(root,'div',null,'facts');
  function fact(label,num,explain){
    const slot=make(facts,'div');make(slot,'small',label);make(slot,'b',num);make(slot,'p',explain)
  }
  if(streak>1)fact(t('最长连击','Longest streak'),streak+t(' 天',' days'),from.slice(5)+' — '+to.slice(5));
  const burst=a.burst;
  if(burst&&burst[0]>1)fact(t('最热闹的十分钟','Busiest ten minutes'),entries(burst[0]),
    burst[1].slice(5,10)+'  '+burst[1].slice(11,19)+' – '+(burst[1].slice(0,10)===burst[2].slice(0,10)?'':burst[2].slice(5,10)+'  ')+burst[2].slice(11,19));
  if(a.longest)fact(t('聊得最长的一次','Longest thread'),entries(a.longest),t('同一段对话里你的发言','Your entries in one thread'));
  if(a.gap&&a.gap[0]>1)fact(t('最久的一次回坑','Longest comeback'),a.gap[0]+t(' 天',' days'),a.gap[1].slice(5)+' → '+a.gap[2].slice(5)+t(' 又聊起同一段对话',' · same thread'));
  if(a.metered){
    const total=sum(Object.values(a.tokens));
    const [peakDay,v]=peak(a.tokens);
    const p=make(root,'div',null,'meter');
    make(p,'small','CODEX  /  TOKENS');
    make(p,'b',number(total));
    make(p,'p',t('有用量记录的 '+a.metered+' 段对话，单日最高在 '+md(peakDay)+'，记录了 '+number(v)+' tokens。',a.metered+' metered threads. Peak on '+peakDay+' with '+number(v)+' tokens.'));
    if(a.cacheMeasured){
      const ratio=pct(a.cacheHits,a.cacheMeasured);
      make(p,'p',t('其中有 '+number(a.cacheMeasured)+' tokens 可区分缓存，缓存输入占 '+ratio+'。',ratio+' cached input across '+number(a.cacheMeasured)+' tokens with cache data.'))
    }
    if(peakDay!==date&&a.daily[peakDay]&&a.daily[peakDay]<dn&&a.tokens[date]&&v/a.tokens[date]>1.05){
      const multiple=(v/a.tokens[date]).toFixed(1);
      make(p,'p',t('那天你发了 '+a.daily[peakDay]+' 条。'+md(date)+' 发了 '+dn+' 条。'+md(peakDay)+' 的用量却是 '+md(date)+' 的 '+multiple+' 倍。',
        entries(a.daily[peakDay])+' on the token peak, versus '+entries(dn)+' on '+date+'. The quieter day used '+multiple+'× the tokens.'))
    }
    make(p,'p',t('按日志时间累计，含缓存输入和模型输出。长上下文可以反复计入，不能据此估算费用或工时。','Recorded counters include cached context and output. Context can be processed repeatedly. This does not measure billing or hours worked.'))
  }
  if(voice.length||report.refrains?.length){
    const part=make(root,'div',null,'verse');
    make(part,'small','03   /   ON REPEAT');
    make(part,'h3',t('听着耳熟吗？','Sound familiar?'));
    const solo=report.refrains?.length?report.refrains:voice.filter(p=>p[2]>1).sort((a,b)=>b[2]-a[2]).slice(0,3).map(([w,,n])=>[w,n]);
    if(solo.length){
      const row=make(part,'div',null,'lines');
      for(const [phrase,n] of solo){
        const line=make(row,'p');
        make(line,'b',quote(phrase));make(line,'span',t('只发这一句 × ','Whole message × ')+number(n))
      }
    }
    if(voice.length){
      make(part,'p',t('这些词各出现在多少条发言里？同一条里重复三次也只算一次。','Entries containing each phrase, counted once per entry.'));
      const chart=make(part,'div',null,'voice');
      for(const [phrase,n] of voice.slice(0,8)){
        const row=make(chart,'div');
        make(row,'span',phrase);
        make(make(row,'div'),'i').style.width=100*n/voice[0][1]+'%';
        make(row,'b',number(n))
      }
    }
  }
  if(a.threads){
    const part=make(root,'div',null,'outcome');
    make(part,'small','04   /   LAST TAKE');
    make(part,'h3',t('聊到最后，收尾了吗？','How did the threads end?'));
    make(part,'p',number(a.threads)+t(' 段对话',' threads')+(a.folders?'   ·   '+a.folders+t(' 个 Codex 工作目录',' Codex folders'):''));
    const stack=make(part,'div',null,'stack'), list=make(part,'div',null,'legend');
    stack.setAttribute('aria-hidden','true');
    const keys=[
      ['done',t('有交付信号','Delivery reported'),'#254ac9'],
      ['partial',t('有交付也有缺口','Mixed results'),'#e89924'],
      ['open',t('仍有阻碍','Blocker reported'),'#d8401f'],
      ['stopped',t('中断或报错','Interrupted'),'#874761'],
      ['talk',t('以问答结束','Q&A'),'#548479'],
      ['unknown',t('结果不明','Unclear'),'#88877f']
    ];
    for(const [code,name,color] of keys){
      const v=a.outcomes[code]||0;
      if(v){
        const chunk=make(stack,'i');
        chunk.style.width=100*v/a.threads+'%';chunk.style.background=color
      }
      const label=make(list,'div');make(label,'i').style.background=color;
      make(label,'span',name);make(label,'b',number(v))
    }
    make(part,'p',t('每段对话只看最后一轮。根据助手回复里的完成、受阻、待验证等措辞和中断事件粗分。没有明确结果归入「结果不明」。同一项目可能横跨多段对话，一段也可能办了好几件事。这些数字不能当作验收过的项目数。',
      'Estimated from the last exchange per thread using delivery, blocker and interruption signals. A thread can span many tasks, and a project can have many threads. These counts cannot verify completed projects.'))
  }
  const foot=make(root,'button',t('挑一张分享卡 ↗','Choose a share card ↗'),'ink');
  foot.onclick=$('share').onclick;
  const method=$('method');
  if(s.before)method.textContent+='\n'+t('仅统计此时刻之前的记录 · ','Entries before ')+s.before;
  for(const [source,c] of Object.entries(s.coverage||{})){
    method.textContent+='\n'+source+' · '+t('发现 '+c.found+' 份文件，压缩 '+(c.compressed||0)+' 份，'+(c.matched||0)+' 份含当年发言。',c.found+' files, '+(c.compressed||0)+' compressed, '+(c.matched||0)+' with in-year entries.');
    for(const [k,name] of [['archived',t('其中归档','archived matches')],['automation',t('排除自动任务','automation excluded')],['subagent',t('排除子代理','subagents excluded')],['exec',t('排除批处理','exec excluded')],['failed',t('读取失败','failed')]]){
      if(c[k])method.textContent+=' '+name+' × '+c[k]
    }
  }
  if(a.maskedLinks)method.textContent+='\n'+t(a.maskedLinks+' 条纯链接发言仅计次数和时间。',a.maskedLinks+' link-only entries count toward activity only.');
  if(timed)method.textContent+='\n'+t('小时统计使用 '+timed+' 条有时刻的记录。十分钟按连续的 600 秒窗口统计，右端点不含。','Hourly data uses '+timed+' timed entries. Rolling 600-second window, end excluded.');
  if(a.metered)method.textContent+='\n'+t('Codex 按会话累计计数器的增量求和。首条或计数器重置时用单次值，没有累计数据时用可读的逐次用量。只统计本年有发言的会话。','Codex uses cumulative deltas within each thread, last usage at start/reset and per-call totals when snapshots are absent. Requires an in-year entry.');
  if(Object.keys(s.skipped).length){
    $('partial').hidden=false;
    put('partial',t('这盘回放有缺口。请查看页尾「来源和统计方式」里的跳过项。','Partial coverage. See Sources & counting for skipped items.'));
    const badge=t('部分记录','Partial');
    $('edition').textContent+='   /   '+badge;
    themes.forEach(row=>row[1]=badge+' · '+row[1])
  }
}
if(s.activity)mix(s.activity);
