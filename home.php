<?php
// Show Manager panel for FPP's own home page (index.php). menu.inc adds this as
// a <script> on that page when it's turned on (System tab → FPP home page).
// It only ever adds one box above FPP's own status area; nothing of FPP's is
// changed, and the box isn't added at all until Show Manager has answered.
header('Content-Type: application/javascript; charset=utf-8');
header('Cache-Control: no-cache');
$AJAX = 'plugin.php?plugin=' . basename(__DIR__) . '&page=ajax.php&nopage=1';
$APP  = 'plugin.php?_menu=status&plugin=' . basename(__DIR__) . '&page=app.php';
?>
(function(){
'use strict';
if(window.__smHome)return;window.__smHome=true;
const AJAX=<?= json_encode($AJAX) ?>,APP=<?= json_encode($APP) ?>;
let box=null,d=null,skew=0,fails=0,busy=false,picked=false,timer=null;
const $=s=>box.querySelector(s);
const CSS=`
#smh{border:1px solid var(--fpp-border,rgba(127,127,127,.3));border-left:5px solid var(--smh-c,#8a939c);border-radius:10px;padding:14px 18px;margin:0 0 16px;background:var(--fpp-bg-card,#fff);color:var(--fpp-text-primary,#212529);font-size:14px;line-height:1.45}
#smh *{box-sizing:border-box}
#smh .smh-top{display:flex;flex-wrap:wrap;gap:14px 28px;align-items:center}
#smh .smh-now{flex:2 1 230px;min-width:0}
#smh .smh-next{flex:2 1 230px;min-width:0}
#smh .smh-state{font-weight:800;font-size:19px;color:var(--smh-t,inherit)}
#smh .smh-lbl{font-size:12px;opacity:.7}
#smh .smh-big{font-weight:700;font-size:19px;font-variant-numeric:tabular-nums}
#smh .smh-sub{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;opacity:.85}
#smh .smh-act{flex:0 1 auto;display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end;align-items:center}
#smh button,#smh a.smh-b,#smh select{font:inherit;font-weight:600;border:1px solid rgba(127,127,127,.45);border-radius:7px;padding:7px 13px;min-height:38px;background:transparent;color:inherit;text-decoration:none;cursor:pointer;display:inline-flex;align-items:center}
#smh select{appearance:auto;max-width:220px;font-weight:400;background:var(--fpp-bg-card,#fff);color:var(--fpp-text-primary,#212529)}
#smh button:hover:not(:disabled),#smh a.smh-b:hover{background:rgba(127,127,127,.15)}
#smh button:focus-visible,#smh a:focus-visible,#smh select:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
#smh button:disabled{opacity:.45;cursor:default}
#smh .smh-go{background:#1e7e34;border-color:#1e7e34;color:#fff}
#smh .smh-go:hover:not(:disabled){background:#196a2c}
#smh .smh-stop{background:#c82333;border-color:#c82333;color:#fff}
#smh .smh-stop:hover:not(:disabled){background:#a71d2a}
#smh .smh-info{display:flex;flex-wrap:wrap;gap:4px 20px;margin-top:10px;padding-top:9px;border-top:1px solid rgba(127,127,127,.22);font-size:13px}
#smh .smh-info>span:empty{display:none}
#smh .smh-alert{font-weight:700;margin-top:9px}
#smh .smh-links{margin-left:auto;display:flex;gap:14px}
#smh .smh-links button{border:0;padding:0;min-height:0;text-decoration:underline;font-weight:400}
[data-bs-theme=dark] #smh .smh-state,[data-bs-theme=dark] #smh .smh-alert{filter:brightness(1.7)}
@media(max-width:640px){#smh .smh-act{justify-content:flex-start}#smh .smh-links{margin-left:0}}
`;
function build(){
  const anchor=document.querySelector('.mainContainer h1.statusTitle')||document.querySelector('.mainContainer h1');
  if(!anchor)return false;
  const st=document.createElement('style');st.textContent=CSS;document.head.appendChild(st);
  box=document.createElement('section');box.id='smh';box.setAttribute('aria-label','Show Manager');
  box.innerHTML=`
  <div class="smh-top">
    <div class="smh-now"><div class="smh-lbl">Show Manager</div><div class="smh-state" role="status"></div><div class="smh-sub smh-what"></div></div>
    <div class="smh-next"><div class="smh-lbl smh-nl">Next show</div><div class="smh-big smh-cd"></div><div class="smh-sub smh-nw"></div></div>
    <div class="smh-act">
      <select class="smh-pl" aria-label="Playlist to run"></select>
      <button type="button" class="smh-go">Run show</button>
      <button type="button" class="smh-stop">Stop show</button>
      <button type="button" class="smh-en">Turn back on</button>
      <a class="smh-b" href="${APP}">Open Show Manager</a>
    </div>
  </div>
  <div class="smh-alert" hidden></div>
  <div class="smh-info"><span class="smh-wx"></span><span class="smh-fx"></span><span class="smh-more"></span>
    <span class="smh-links"><button type="button" class="smh-d1">Disable for 1 hour</button><button type="button" class="smh-dt">Disable for tonight</button></span></div>`;
  anchor.insertAdjacentElement('afterend',box);
  $('.smh-pl').onchange=()=>{picked=true;};
  $('.smh-go').onclick=()=>{const pl=$('.smh-pl').value;if(pl&&confirm('Run "'+pl+'" now, with the full show fades and levels?'))act('trigger_show&playlist='+encodeURIComponent(pl),'Starting…',r=>r.scheduler_running===false?'The scheduler isn\'t running, so the show won\'t start.':'');};
  $('.smh-stop').onclick=()=>{if(confirm('Stop the show that\'s running now?'))act('stop_playlist','Stopping…');};
  $('.smh-en').onclick=()=>act('set_disabled&mode=off','Turning back on…');
  $('.smh-d1').onclick=()=>{if(confirm('Stop everything and keep shows off for 1 hour?'))act('set_disabled&mode=1h','Disabling…');};
  $('.smh-dt').onclick=()=>{if(confirm('Stop everything and keep shows off until 4:00 AM?'))act('set_disabled&mode=tonight','Disabling…');};
  return true;
}
async function get(q){const r=await fetch(AJAX+'&action='+q,{cache:'no-store'});if(!r.ok)throw new Error('HTTP '+r.status);return r.json();}
async function act(q,msg,check){
  if(busy)return;busy=true;$('.smh-state').textContent=msg;
  try{const r=await get(q);const e=r.error||(check&&check(r));if(e)alert(e);}
  catch(e){alert('That didn\'t work: '+e.message);}
  busy=false;setTimeout(poll,1500);
}
function set(sel,t){const e=$(sel);if(e.textContent!==t)e.textContent=t;}
function show(sel,on){$(sel).style.display=on?'':'none';}
function fmt(s){s=Math.max(0,Math.round(s));const D=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60);
  return D?D+'d '+h+'h':h?h+'h '+m+'m':m?m+'m '+(s%60)+'s':s+'s';}
function tick(){
  if(!box||!d||fails>2)return;
  const n=d.next[0];
  if(!n){set('.smh-cd','None scheduled');return;}
  const left=n.ts-(Date.now()/1000+skew);
  set('.smh-cd',left>0?'in '+fmt(left):'now');
  if(left<-2&&!busy&&left>-3)poll();
}
function render(){
  const held=d.weather&&d.weather.hold&&d.weather.hold.enforced&&(d.weather.hold.skip||d.weather.hold.stop);
  let c='#8a939c',s='Idle',w='';
  if(!d.scheduler){c='#c82333';s='Scheduler stopped';w='Shows won\'t start. Restart it from Show Manager\'s System tab.';}
  else if(d.disabled_label){c='#c82333';s='Disabled';w='Until '+d.disabled_label;}
  else if(d.playing==='show'){c='#b45309';s='Show running';w=d.now_playing;}
  else if(d.playing==='music'){c='#1e7e34';s='Background music';w=d.now_playing;}
  else if(d.playing==='unknown'){c='#c82333';s='FPP isn\'t answering';}
  box.style.setProperty('--smh-c',held&&s==='Idle'?'#c82333':c);box.style.setProperty('--smh-t',s==='Idle'?'inherit':c);
  if(!busy)set('.smh-state',s);
  set('.smh-what',w||'');
  const n=d.next[0];
  set('.smh-nl',held?'Next show (on weather hold)':d.disabled_label?'Next show (if turned back on)':'Next show');
  set('.smh-nw',n?n.label+' · '+n.name:'Nothing in the next 31 days');
  const isShow=d.playing==='show';
  show('.smh-stop',isShow);show('.smh-en',!!d.disabled_label);
  show('.smh-go',!isShow&&!d.disabled_label);show('.smh-pl',!isShow&&!d.disabled_label&&d.playlists.length>0);
  $('.smh-go').disabled=!d.playlists.length||!d.scheduler;
  show('.smh-links',!d.disabled_label);
  const sel=$('.smh-pl'),key=d.playlists.join('\n');
  if(sel.dataset.k!==key){const old=sel.value;sel.replaceChildren(...d.playlists.map(p=>new Option(p,p)));sel.dataset.k=key;if(d.playlists.includes(old))sel.value=old;}
  if(!picked&&n&&d.playlists.includes(n.name)&&document.activeElement!==sel)sel.value=n.name;
  const x=d.weather,r=v=>Math.round(v);
  set('.smh-wx',!x?'':!x.live?'Weather station offline':[x.temp_f!=null?r(x.temp_f)+'°F':'',x.wind_mph!=null?'wind '+r(x.wind_mph)+' mph':'',x.rain_rate_mmh>0?'rain '+x.rain_rate_mmh+' mm/h':''].filter(Boolean).join(', '));
  set('.smh-fx',d.locks?(d.locks.on.length?'Fixtures on: '+d.locks.on.join(', '):'Fixtures off'):'');
  set('.smh-more',d.today_left?d.today_left+' more show'+(d.today_left>1?'s':'')+' today':'No more shows today');
  const a=$('.smh-alert'),h=x&&x.hold;
  if(h){const what=h.stop?'shows and background stopped':h.skip?'scheduled shows skipped':'brightness set to '+h.brightness+'%';
    a.hidden=false;a.style.color=h.enforced?'#c82333':'#b45309';
    set('.smh-alert',(h.enforced?'Weather hold: '+what:'Weather alert (monitor only, nothing held)')+'. '+h.reasons.join('; '));}
  else a.hidden=true;
  box.style.opacity='';
}
async function poll(){
  clearTimeout(timer);
  if(!document.hidden){
    try{
      const j=await get('home_status');
      if(!Array.isArray(j.next))throw new Error('bad reply');
      d=j;fails=0;skew=j.now-Date.now()/1000;
      if(box||build()){render();tick();}
    }catch(e){
      fails++;
      if(box&&fails>2&&!busy){box.style.setProperty('--smh-c','#c82333');box.style.setProperty('--smh-t','#c82333');box.style.opacity='.65';
        set('.smh-state','Show Manager isn\'t answering');set('.smh-what','This may be out of date. FPP\'s own controls below still work.');set('.smh-cd','—');}
    }
  }
  clearTimeout(timer);timer=setTimeout(poll,5000);
}
function start(){poll();setInterval(tick,1000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll();});}
document.readyState==='loading'?document.addEventListener('DOMContentLoaded',start):start();
})();
