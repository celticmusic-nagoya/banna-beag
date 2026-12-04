// Diagnostic-only comparison. responsive image variant has not been approved.
const {chromium}=require('playwright');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch();
 const results=[];
 for(const width of [320,390,1024,1440]){
   const byVariant={};
   for(const [name,port] of [['baseline',8769],['experiment',8768]]){
     const page=await browser.newPage({viewport:{width,height:844},deviceScaleFactor:width<=390?1.75:1,reducedMotion:'reduce'});
     const errors=[];page.on('pageerror',e=>errors.push(e.message));
     await page.clock.setFixedTime(new Date('2026-12-04T12:00:00+09:00'));
     await page.goto('http://localhost:'+port+'/');
     await page.locator('.village-poster img').evaluate(i=>i.decode());
     const bounds=await page.locator('.village-scene').boundingBox();
     const sections={};
     let activitySource='';
     for(const id of ['about','session','events','gallery','join']){
       const node=page.locator('#'+id);
       await node.scrollIntoViewIfNeeded();
       await node.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(i=>{i.loading='eager';return i.decode()})));
       await page.evaluate(()=>document.fonts.ready);
       // Wait for content-visibility to resolve after scrolling.
       await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
       const v=await node.evaluate(e=>({height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width,overflow:e.scrollWidth>e.clientWidth+2,visible:[...e.querySelectorAll('h2,a,figcaption')].filter(x=>x.getClientRects().length&&getComputedStyle(x).display!=='none').length}));
       sections[id]=v;
       if(id==='about')activitySource=await node.locator('.village-activity img').evaluate(i=>({src:i.currentSrc.split('/').pop(),width:i.getBoundingClientRect().width,pixels:i.naturalWidth}));
       await node.screenshot({path:'v25-benchmark/'+name+'-'+width+'-'+id+'.png',animations:'disabled'});
     }
     await page.locator('.village-spot').first().scrollIntoViewIfNeeded();
     await page.locator('.village-spot').first().click({force:true});
     await page.locator('#village-tooltip').waitFor({state:'visible'});
     const tooltip=await page.locator('#village-tooltip h2').innerText();
     await page.keyboard.press('Escape');
     const noOverflow=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
     byVariant[name]={bounds,sections,tooltip,noOverflow,errors,activitySource};
     await page.close();
   }
   const b=byVariant.baseline,e=byVariant.experiment;
   const geometry=Object.keys(b.sections).every(id=>Math.abs(b.sections[id].height-e.sections[id].height)<=2&&Math.abs(b.sections[id].width-e.sections[id].width)<=2&&b.sections[id].visible===e.sections[id].visible&&!e.sections[id].overflow);
   const sourceOK=width<=390?e.activitySource.src==='hero-session-mobile-v25-720.webp':e.activitySource.src===b.activitySource.src;
   const pass=geometry&&sourceOK&&b.noOverflow&&e.noOverflow&&e.errors.length===0&&b.errors.length===0&&b.tooltip===e.tooltip&&Math.abs(b.bounds.height-e.bounds.height)<=1&&Math.abs(b.bounds.width-e.bounds.width)<=1;
   results.push({width,pass,geometry,...byVariant});
 }
 await browser.close();
 const result={pass:results.every(r=>r.pass),results};
 fs.writeFileSync('v25-benchmark/visual-smoke.json',JSON.stringify(result,null,2));console.log('V25_SMOKE',JSON.stringify(result));
})().catch(e=>{console.error(e);process.exit(1)});
