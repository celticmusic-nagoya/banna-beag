const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const base='http://127.0.0.1:8765/',out='seo-work/evidence',results=[];
(async()=>{const browser=await chromium.launch();try{
for(const width of [320,390,768,1440]){
const p=await browser.newPage({viewport:{width,height:900},timezoneId:'America/Los_Angeles',reducedMotion:'reduce'});const errors=[];p.on('pageerror',e=>errors.push(e.message));try{
await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());await p.clock.setFixedTime(new Date('2026-12-10T10:00:00+09:00'));await p.goto(base+'baseline/');const before=await p.locator('main').innerText();const title=await p.title(),oldEvents=await p.locator('#event-structured-data').textContent();
await p.goto(base+'candidate/');assert.equal(await p.locator('main').innerText(),before);assert.equal(await p.title(),title);assert.equal(await p.locator('#event-structured-data').textContent(),oldEvents);
assert.equal(await p.locator('meta[name="description"]').getAttribute('content'),"Banna Beagは名古屋のアイリッシュ音楽サークルです。毎月第2水曜日19:00〜21:00に栄のアイリッシュパブ「カーラ」で定例セッションを開催。楽器や経験を問わず、初心者も聴くだけの方も歓迎です。");assert.equal(await p.locator('meta[property="og:description"]').getAttribute('content'),"名古屋・栄でアイリッシュ音楽を楽しむBanna Beag。毎月第2水曜日にカーラで定例セッションを開催。初めての方や聴くだけの方も歓迎です。");assert.equal(await p.locator('meta[name="twitter:description"]').getAttribute('content'),"名古屋・栄でアイリッシュ音楽を楽しむBanna Beag。毎月第2水曜日にカーラで定例セッションを開催。初めての方や聴くだけの方も歓迎です。");
assert.equal(await p.locator('link[rel="canonical"]').getAttribute('href'),'https://celticmusic-nagoya.github.io/banna-beag/');const org=await p.locator('script[type="application/ld+json"]').evaluateAll(ns=>ns.map(n=>JSON.parse(n.textContent)).find(n=>n['@type']==='Organization'));assert.equal(org.areaServed.containedInPlace.name,'愛知県');assert.equal(org.sameAs.length,3);assert.equal(org['@id'],org.url+'#organization');
assert.equal(await p.locator('.next-event').getAttribute('data-event-state'),'meieki-1224');assert(await p.locator('.monthly-top').isVisible());assert.equal(await p.locator('#curragh-top-date').evaluate(e=>e.hidden),true);assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));assert.deepEqual(errors,[]);await p.screenshot({path:out+'/top-'+width+'.png',animations:'disabled'});results.push({width,status:'PASS'});
}finally{await p.close()}
}
}finally{fs.writeFileSync(out+'/browser.json',JSON.stringify(results,null,2));await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1})
