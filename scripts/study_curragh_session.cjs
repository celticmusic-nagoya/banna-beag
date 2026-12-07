const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch(),results=[];
 for(const width of [320,390,760,761,1440]){
 const page=await browser.newPage({viewport:{width,height:844},timezoneId:'America/Los_Angeles',reducedMotion:'reduce'});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.clock.setFixedTime(new Date('2026-12-07T20:00:00+09:00'));await page.goto('http://127.0.0.1:8765/');
 const card=page.locator('#curragh-session'),t=page.locator('#curragh-next-date');
 await card.scrollIntoViewIfNeeded();await page.waitForFunction(()=>document.querySelector('#curragh-next-date').checkVisibility({contentVisibilityAuto:true}));
 assert.match(await t.innerText(),/12月9日（水）19:00〜21:00/);
 assert(await card.evaluate(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&[...e.querySelectorAll('p,h3,a,time')].every(n=>n.scrollWidth<=n.clientWidth+2||getComputedStyle(n).display==='inline')}));
 assert(await card.locator('a').evaluateAll(a=>a.every(e=>e.getBoundingClientRect().height>=44)));
 assert.deepEqual(await card.locator('a').evaluateAll(a=>a.map(e=>e.getAttribute('href'))),['https://maps.app.goo.gl/1pcu7BqHrbAmijGT6?g_st=ac','https://www.instagram.com/the_curragh_irishpub/','https://www.instagram.com/nagoya_irish/']);
 assert(await card.locator('a').evaluateAll(a=>a.every(e=>e.target==='_blank'&&e.relList.contains('noopener')&&e.relList.contains('noreferrer'))));
 assert.equal(await card.locator('a[href*="the-curragh-irishpub.com"]').count(),0);
 assert.equal(await page.locator('#tsukurite-circus').evaluate(e=>e.parentElement.id),'past-events');
 assert.equal(await page.locator('.next-event').getAttribute('data-event-state'),'meieki-1224');
 await card.screenshot({path:'evidence/session-'+width+'.png'});
 for(const [instant,expected,state] of [['2026-12-09T18:59:59+09:00','2026-12-09','次回'],['2026-12-09T19:00:00+09:00','2026-12-09','開催中'],['2026-12-09T20:59:59+09:00','2026-12-09','開催中'],['2026-12-09T21:00:00+09:00','2027-01-13','次回予定'],['2027-01-13T21:00:00+09:00','2027-02-10','次回予定'],['2028-02-09T21:00:00+09:00','2028-03-08','次回予定']]){
 await page.clock.setFixedTime(new Date(instant));await page.evaluate(()=>dispatchEvent(new Event('pageshow')));
 assert.equal(await t.getAttribute('datetime'),expected+'T19:00:00+09:00');assert.equal(await card.locator('[data-curragh-state]').innerText(),state);
 }
 assert.deepEqual(errors,[]);results.push({width,boundaries:6,pass:true});await page.close();
 }
 await browser.close();fs.writeFileSync('evidence/browser.json',JSON.stringify(results,null,2));console.log('CURRAGH_SESSION_PASS',results);
})().catch(e=>{console.error(e);process.exit(1)});
