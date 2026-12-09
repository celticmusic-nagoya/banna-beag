const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
const root='http://127.0.0.1:8765/',out='monthly-work/evidence',results=[];
(async()=>{const b=await chromium.launch();try{
for(const width of [320,360,390,430,700,768,900,1024,1440]){
 const ctx=await b.newContext({viewport:{width,height:900},hasTouch:width<=700,isMobile:width<=700,timezoneId:'America/Los_Angeles',reducedMotion:'reduce'});
 try{const p=await ctx.newPage();const errors=[];p.on('pageerror',e=>errors.push(e.message));await p.route('**/*',r=>r.request().url().startsWith(root)?r.continue():r.abort());await p.clock.setFixedTime(new Date('2026-12-09T18:00:00+09:00'));await p.goto(root+'candidate/');
 const card=p.locator('#curragh-monthly');await card.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));await p.waitForFunction(()=>document.querySelector('#curragh-monthly h3').checkVisibility({contentVisibilityAuto:true}));
 assert.equal(await card.count(),1);assert.match(await card.textContent(),/毎月第2水曜日 19:00〜21:00/);assert(await p.locator('#curragh-confirmed-date').isVisible());assert.equal(await card.locator('a').count(),2);
 assert.deepEqual(await card.locator('a').evaluateAll(a=>a.map(e=>e.getAttribute('href'))),['https://maps.app.goo.gl/1pcu7BqHrbAmijGT6?g_st=ac','https://www.instagram.com/the_curragh_irishpub?knvt=Ym9pZWMyZ2p3ajEz']);
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));assert(await card.locator('a').evaluateAll(a=>a.every(e=>e.getBoundingClientRect().height>=44)));for(const a of await card.locator('a').all())await a.click({trial:true});
 assert.equal(await p.locator('.next-event').getAttribute('data-event-state'),'meieki-1224');assert.equal(await p.locator('#past-events #tsukurite-circus').count(),1);
 await card.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));await card.screenshot({path:out+'/monthly-'+width+'.png',animations:'disabled'});assert.deepEqual(errors,[]);results.push({width,status:'PASS'});
 }finally{await ctx.close();}
}
for(const [date,hidden,event] of [['2026-12-09T20:59:59+09:00',false,'meieki-1224'],['2026-12-09T21:00:00+09:00',true,'meieki-1224'],['2026-12-24T18:40:00+09:00',true,'meieki-1225'],['2026-12-25T19:00:00+09:00',true,'none'],['2027-01-13T19:00:00+09:00',true,'none']]){
 const p=await b.newPage({timezoneId:'America/Los_Angeles'});try{await p.route('**/*',r=>r.request().url().startsWith(root)?r.continue():r.abort());await p.clock.setFixedTime(new Date(date));await p.goto(root+'candidate/');assert.equal(await p.locator('#curragh-confirmed-date').evaluate(e=>e.hidden),hidden);assert.equal(await p.locator('#curragh-monthly').evaluate(e=>e.parentElement.id),'events');assert.equal(await p.locator('.next-event').getAttribute('data-event-state'),event);results.push({date,status:'PASS'});}finally{await p.close();}
}
}finally{fs.writeFileSync(out+'/results.json',JSON.stringify(results,null,2));await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
