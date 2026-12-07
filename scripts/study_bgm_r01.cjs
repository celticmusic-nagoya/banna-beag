const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
const browser=await chromium.launch({args:['--autoplay-policy=user-gesture-required']});
const results=[];
for(const width of [320,390,760,761,1440]){
 const page=await browser.newPage({viewport:{width,height:width===1440?900:844},hasTouch:width<=760,isMobile:width<=760});
 const errors=[],requests=[];page.on('pageerror',e=>errors.push(e.message));page.on('request',q=>{if(q.url().includes('bgm-fiddle-de-dee'))requests.push(q.url())});
 await page.goto('http://127.0.0.1:8765/');
 const b=page.locator('.village-bgm'),a=page.locator('#village-bgm');
 assert.equal(await a.getAttribute('src'),null);assert.equal(await a.getAttribute('autoplay'),null);
 assert.equal(await b.getAttribute('aria-pressed'),'false');assert.equal(requests.length,0);
 assert(await b.evaluate(e=>{const r=e.getBoundingClientRect();return r.height>=44&&r.width>=44&&r.left>=0&&r.right<=innerWidth}));
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await b.scrollIntoViewIfNeeded();
 await page.screenshot({path:'evidence/bgm-off-'+width+'.png'});
 if(width<=760)await b.tap();else{await b.focus();await page.keyboard.press('Enter')}
 await page.waitForFunction(()=>{const a=document.querySelector('#village-bgm');return !a.paused&&a.currentTime>.2&&a.duration>100},{},{timeout:15000});
 assert.equal(await b.getAttribute('aria-pressed'),'true');assert(requests.length>0);
 const media=await a.evaluate(e=>({duration:e.duration,currentTime:e.currentTime,volume:e.volume,loop:e.loop,readyState:e.readyState}));
 assert(media.loop&&media.readyState>=2);
 await page.screenshot({path:'evidence/bgm-on-'+width+'.png'});
 await b.click();assert(await a.evaluate(e=>e.paused));assert.equal(await b.getAttribute('aria-pressed'),'false');
 await b.click();await page.waitForFunction(()=>!document.querySelector('#village-bgm').paused);
 await page.locator('.reel-player').evaluate(e=>e.open=true);await page.waitForFunction(()=>document.querySelector('#village-bgm').paused);
 assert.equal(await b.getAttribute('aria-pressed'),'false');
 assert.equal(errors.length,0);results.push({width,media,requests:requests.length,errors,pass:true});await page.close();
}
await browser.close();fs.writeFileSync('evidence/browser.json',JSON.stringify(results,null,2));console.log('BGM_R01_BROWSER_PASS',JSON.stringify(results));
})().catch(e=>{console.error(e);process.exit(1)});
