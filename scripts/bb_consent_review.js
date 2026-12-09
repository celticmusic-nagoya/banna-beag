'use strict';
// REVIEW ONLY. No GA adapter, no network or visitor records.
(()=>{
 const key='bb-review-consent-v1';
 const panel=document.getElementById('bb-review-consent');
 const status=panel.querySelector('[role=status]');
 const events=[];
 const core=createReviewCore(e=>events.push(e));
 const stored=()=>{try{const s=localStorage.getItem(key);return s==='granted'||s==='denied'?s:'denied';}catch{return 'denied';}};
 const refresh=()=>{
   const val=stored();core.choose(val);
   status.textContent=val==='granted'?'同意済み（検証用）':'アクセス解析は停止中（検証用）';
   panel.dataset.consent=val;
   panel.querySelector('[data-count]').textContent=String(events.length);
 };
 function choose(val){
   try{localStorage.setItem(key,val);}catch{core.choose('denied');}
   refresh();
 }
 panel.addEventListener('click',e=>{
   const b=e.target.closest('button[data-choice]');
   if(b)choose(b.dataset.choice);
 });
 window.addEventListener('storage',e=>{if(e.key===key||e.key===null)refresh();});
 window.addEventListener('pageshow',refresh);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
 // Explicit test trigger; no replay, no actual instrumentation installed.
 panel.querySelector('[data-test-event]').addEventListener('click',()=>{
   refresh();
   core.emit('line_click');
   refresh();
 });
 refresh();
})();
