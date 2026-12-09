// Review-only: compare the immutable R26 and SEO candidate on the same runner.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const out = 'seo-work/evidence';
const url = 'http://127.0.0.1:8765/';
const widths = [320,360,375,390,414,430,480,600,700,701,768,900,1024,1280,1440];
const capture = new Set([320,390,768,1024,1440]);
const records = [];
async function open(browser, version, width, date='2026-12-09T11:40:00+09:00') {
  const ctx = await browser.newContext({viewport:{width,height:900},hasTouch:width<=700,isMobile:width<=700,timezoneId:'America/Los_Angeles',reducedMotion:'reduce'});
  const page=await ctx.newPage();
  const errors=[], failed=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.url().startsWith(url)&&r.status()>=400)failed.push(r.url());});
  await page.route('**/*',r=>r.request().url().startsWith(url)?r.continue():r.abort());
  await page.clock.setFixedTime(new Date(date));
  await page.goto(url+version+'/',{waitUntil:'load'});
  await page.locator('.next-event').waitFor();
  await page.evaluate(()=>document.fonts.ready);
  return {ctx,page,errors,failed};
}
async function revealSection(page, selector, probe) {
  await page.locator(selector).evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));
  await page.waitForFunction(s=>{const e=document.querySelector(s);return e&&e.checkVisibility({contentVisibilityAuto:true})&&e.getBoundingClientRect().width>0},probe);
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
}
async function snapshot(page) {
  return page.evaluate(()=>({
    title:document.title,
    description:document.querySelector('meta[name=description]').content,
    ogTitle:document.querySelector('meta[property="og:title"]').content,
    canonical:document.querySelector('link[rel=canonical]').href,
    jsonld:[...document.querySelectorAll('script[type="application/ld+json"]')].map(e=>JSON.parse(e.textContent)),
    anchors:[...document.querySelectorAll('a[href]')].map(e=>e.getAttribute('href')),
    images:[...document.querySelectorAll('img')].map(e=>[e.getAttribute('src'),e.getAttribute('alt')]),
    h1:document.querySelector('h1').textContent,
    lead:document.querySelector('.village-lead').textContent,
    intro:document.querySelector('.session-intro').textContent,
    spots:document.querySelectorAll('.village-spot').length,
    viewport:document.documentElement.clientWidth,
    overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,
    event:document.querySelector('.next-event').dataset.eventState,
    archived:!!document.querySelector('#past-events #tsukurite-circus'),
    lineOptional:document.querySelector('.line-optional').textContent
  }));
}
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
   for(const width of widths){
     const a=await open(browser,'baseline',width), b=await open(browser,'candidate',width);
     try {
       const x=await snapshot(a.page), y=await snapshot(b.page);
       for(const k of ['canonical','jsonld','anchors','images','h1','spots','event','archived','lineOptional']) assert.deepEqual(y[k],x[k],width+' '+k);
       assert.equal(y.title,'Banna Beag | 名古屋のアイリッシュ音楽サークル・セッション');
       assert.equal(y.ogTitle,y.title);
       assert.match(y.description,/初心者も聴くだけの参加も歓迎/);
       assert.equal(y.lead,x.lead);
       assert.deepEqual(await b.page.locator('#about > p').allTextContents(),['01 / WHO WE ARE','Banna Beagは、名古屋のアイリッシュ音楽コミュニティです。楽器や経験を問わず、誰もがアイリッシュ音楽を楽しめる場をつくっています。','An Irish traditional music community in Nagoya, Japan, welcoming all instruments and experience levels.','公園や屋内でセッションを開き、地域のイベントやマルシェでも演奏しています。']);
       assert.deepEqual(await b.page.locator('#join .join-intro p').allTextContents(),['セッションの日程や活動の情報は、このサイトや公式SNSでご確認いただけます。','どんな楽器でも、初めての方でも歓迎です。演奏せず、音楽を聴くだけの参加もどうぞ。']);
       assert.equal(y.intro,'アイリッシュセッションは、楽器を持ち寄り、アイルランドの伝統曲を一緒に奏でる場です。曲の進め方や演奏のスタイルには、セッションごとの慣習があります。');
       assert.deepEqual(await b.page.locator('#session .columns article h3').allTextContents(),['セッションごとの慣習','楽器も、経験も、自由に。']);
       assert.deepEqual(await b.page.locator('#session .columns article p').allTextContents(),['ギターやバウロンなどの伴奏楽器は、一人ずつの演奏が好まれる場もあります。初めて訪れるセッションでは、その場の慣習を知ることも大切です。','Banna Beagでは、楽器の種類や、同じ楽器を演奏する人数に制限を設けていません。ギターが何本集まっても、アイリッシュ音楽では馴染みのない楽器でも歓迎します。','お互いの音を聴き合いながら、誰もが気軽に音楽を楽しめる場所を。そんな思いからBanna Beagは生まれました。']);
       assert(y.overflow<=Math.max(1,x.overflow),width+' overflow '+y.overflow);
       assert.equal(y.event,'meieki-1224');assert(y.archived);
       if(capture.has(width)){
         for(const [label,p] of [['baseline',a.page],['candidate',b.page]]){
           await p.screenshot({path:out+'/'+label+'-'+width+'-hero.png',animations:'disabled'});
           await p.locator('#session').evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));
           // Wait for the lazy activity photo before screenshot, including at desktop widths.
           await p.waitForFunction(()=>{const i=document.querySelector('#session figure img');return i&&i.complete&&i.naturalWidth>0;});
           await p.locator('#session figure img').first().evaluate(i=>i.decode());
           await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
           await p.screenshot({path:out+'/'+label+'-'+width+'-session.png',animations:'disabled'});
           await p.locator('#session .columns').screenshot({path:out+'/'+label+'-'+width+'-session-columns.png',animations:'disabled'});
           await p.locator('#about').scrollIntoViewIfNeeded();
           await p.locator('#about figure img').evaluate(i=>i.decode());
           await p.locator('#about').screenshot({path:out+'/'+label+'-'+width+'-about.png',animations:'disabled'});
           // Materialize preceding auto-content sections so document offsets settle.
           for(const section of ['#about','#session','#events','#join']){
             await revealSection(p,section,section+' h2');
           }
           await p.locator('#join h2').scrollIntoViewIfNeeded();
           await p.waitForFunction(()=>{const e=document.querySelector('#join h2'),r=e.getBoundingClientRect();return e.checkVisibility({contentVisibilityAuto:true})&&r.top>=0&&r.bottom<=innerHeight;});
           await p.screenshot({path:out+'/'+label+'-'+width+'-join-top.png',animations:'disabled'});
           // Explicit centering after deferred layout settles; retry geometry rather than wait on a stale scroll position.
           const cta=p.locator('.community-cta');
           let geometry;
           for(let attempt=0;attempt<5;attempt++){
             await cta.evaluate(e=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'}));
             await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
             geometry=await cta.evaluate(e=>{
               const r=e.getBoundingClientRect(),v=window.visualViewport;
               const top=v?.offsetTop??0,bottom=top+(v?.height??innerHeight);
               const x=r.left+r.width/2,y=r.top+r.height/2,hit=document.elementFromPoint(x,y);
               return {top:r.top,bottom:r.bottom,viewportTop:top,viewportBottom:bottom,scrollY:window.scrollY,visible:e.checkVisibility({contentVisibilityAuto:true}),hit:!!hit&&e.contains(hit),inside:r.top>=top-1&&r.bottom<=bottom+1};
             });
             if(geometry.visible&&geometry.hit&&geometry.inside)break;
           }
           fs.writeFileSync(out+'/'+label+'-'+width+'-join-geometry.json',JSON.stringify(geometry,null,2));
           await p.screenshot({path:out+'/'+label+'-'+width+'-join-bottom.png',animations:'disabled'});
           assert(geometry.visible&&geometry.hit&&geometry.inside,label+' '+width+' CTA geometry '+JSON.stringify(geometry));
           await cta.click({trial:true});
           await revealSection(p,'#join','#join h2');
           await p.locator('#join').screenshot({path:out+'/'+label+'-'+width+'-join.png',animations:'disabled'});
         }
       }
       for(const p of [a.page,b.page]){
         await p.locator('.village-spot[data-village="fiddle"]').scrollIntoViewIfNeeded();
         if(width<=700)await p.locator('.village-spot[data-village="fiddle"]').tap();
         else await p.locator('.village-spot[data-village="fiddle"]').hover();
         await p.locator('#village-tooltip').waitFor({state:'visible'});
         assert.match(await p.locator('#village-tooltip h2').textContent(),/フィドル/);
         await p.locator('#join').scrollIntoViewIfNeeded();
         assert(await p.locator('.community-cta').isVisible());
       }
       assert.deepEqual(b.errors,[]);assert.deepEqual(b.failed,[]);
       records.push({width,status:'PASS',baselineOverflow:x.overflow,candidateOverflow:y.overflow});
     }finally{await a.ctx.close();await b.ctx.close();}
   }
   for(const [date,state] of [['2026-12-06T15:29:59+09:00','market-1206'],['2026-12-06T15:30:00+09:00','meieki-1224'],['2026-12-24T18:40:00+09:00','meieki-1225'],['2026-12-25T19:00:00+09:00','none']]){
     const b=await open(browser,'candidate',390,date);
     try{assert.equal(await b.page.locator('.next-event').getAttribute('data-event-state'),state);assert.deepEqual(b.errors,[]);records.push({date,state,status:'PASS'});}finally{await b.ctx.close();}
   }
 }finally{fs.writeFileSync(out+'/browser-results.json',JSON.stringify(records,null,2));await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
