'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const url='http://127.0.0.1:8765/consent-prototype/';
const evidence='seo-work/evidence';
(async()=>{
 const browser=await chromium.launch();
 const results=[];
 try{
  for(const width of [320,390,768,1440]){
   const ctx=await browser.newContext({viewport:{width,height:900},hasTouch:width<=700,isMobile:width<=700,reducedMotion:'reduce'});
   const external=[],errors=[];
   await ctx.route('**/*',r=>{if(r.request().url().startsWith('http://127.0.0.1:8765/'))return r.continue();external.push(r.request().url());return r.abort();});
   async function open(){const p=await ctx.newPage();p.on('pageerror',e=>errors.push(e.message));await p.goto(url,{waitUntil:'load'});return p;}
   const a=await open(), panel=p=>p.locator('#bb-review-consent');
   const state=async(p,s)=>{await p.waitForFunction(v=>document.querySelector('#bb-review-consent').dataset.consent===v,s);};
   const count=async(p,n)=>assert.equal(await panel(p).locator('[data-count]').textContent(),String(n));
   const click=async(p,sel)=>panel(p).locator(sel).click();
   await state(a,'denied');await click(a,'[data-test-event]');await count(a,0);
   await click(a,'[data-choice=granted]');await state(a,'granted');await count(a,0);
   await click(a,'[data-test-event]');await count(a,1);
   const b=await open();await state(b,'granted');await count(b,0);
   await click(b,'[data-choice=denied]');await state(b,'denied');await state(a,'denied');
   await click(a,'[data-test-event]');await count(a,1);
   await a.reload();await state(a,'denied');await count(a,0);
   await click(a,'[data-test-event]');await count(a,0);
   await click(a,'[data-choice=granted]');await state(b,'granted');
   await a.evaluate(()=>localStorage.clear());await state(b,'denied');await click(a,'[data-test-event]');await state(a,'denied');await count(a,0);
   assert(await a.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));
   await panel(a).scrollIntoViewIfNeeded();
   await panel(a).screenshot({path:evidence+'/consent-'+width+'.png'});
   assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
   results.push({width,status:'PASS',externalRequests:external.length});
   await ctx.close();
  }
  const blocked=await browser.newContext();
  await blocked.addInitScript(()=>{Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked storage');}});});
  await blocked.route('**/*',r=>r.request().url().startsWith('http://127.0.0.1:8765/')?r.continue():r.abort());
  const p=await blocked.newPage();await p.goto(url);await p.locator('[data-choice=granted]').click();await p.locator('[data-test-event]').click();
  assert.equal(await p.locator('#bb-review-consent').getAttribute('data-consent'),'denied');assert.equal(await p.locator('[data-count]').textContent(),'0');
  results.push({storageBlocked:'PASS'});await blocked.close();
 }finally{fs.writeFileSync(evidence+'/consent-browser.json',JSON.stringify(results,null,2));await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
