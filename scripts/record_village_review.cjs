const assert = require('node:assert/strict');
const { mkdir, writeFile } = require('node:fs/promises');
const { join } = require('node:path');
const { chromium } = require('playwright');

const origin = process.argv[2] || 'http://localhost:8766/';
const output = process.argv[3] || 'village-video-review';
const players = ['whistle', 'flute', 'harp', 'fiddle', 'bodhran', 'dancer',
  'accordion', 'concertina', 'bouzouki', 'clap', 'stout'];

async function spritesMatch(page, active) {
  await page.waitForFunction(keys => [...document.querySelectorAll('[data-character]')].every(sprite => {
    if (!sprite.hasAttribute('src')) return false;
    return sprite.complete && sprite.naturalWidth > 0 &&
      sprite.getAttribute('src') === (keys.includes(sprite.dataset.character) ? sprite.dataset.motion : sprite.dataset.still);
  }), active);
}

async function record(browser, name, width, height) {
  const size = {width, height};
  const touch = name === 'phone';
  const files = join(output, name);
  await mkdir(files, {recursive:true});
  const context = await browser.newContext({ viewport:size, hasTouch:touch,
    isMobile:touch, reducedMotion:'no-preference', recordVideo:{dir:files, size} });
  const page = await context.newPage();
  const video = page.video();
  const events = [];
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const start = Date.now();
  const event = label => events.push({label, ms:Date.now()-start});
  try {
    await page.goto(origin);
    event('initial page');
    const scene = page.locator('.village-scene');
    await scene.scrollIntoViewIfNeeded();
    await scene.screenshot({path:join(files,'poster.png')});
    const fairy = page.locator('.village-fairy');
    await fairy.waitFor({state:'visible',timeout:17000});
    event('leprechaun appeared');
    await fairy.waitFor({state:'hidden',timeout:17000});
    event('leprechaun departed');
    const remaining = 35000 - (Date.now()-start);
    if (remaining > 0) await page.waitForTimeout(remaining);
    event('end of ambient observation');
    for (const instrument of players) {
      const button = page.locator(`[data-village="${instrument}"]`);
      await button.focus();
      await page.keyboard.press('Enter');
      await spritesMatch(page,[instrument]);
      event('solo '+instrument);
      await page.waitForTimeout(1450);
      await scene.screenshot({path:join(files,'solo-'+instrument+'.png')});
      await page.keyboard.press('Escape');
    }
    await spritesMatch(page,players);
    event('all playing');
    await page.waitForTimeout(3500);
    await scene.screenshot({path:join(files,'all.png')});
    const toggle = page.locator('.village-session-toggle');
    await toggle.click();
    await spritesMatch(page,[]);
    event('stopped');
    await scene.screenshot({path:join(files,'stopped.png')});
    await page.waitForTimeout(1000);
    await toggle.click();
    await spritesMatch(page,players);
    event('resumed');
    await page.waitForTimeout(1800);
    await page.setViewportSize(touch ? {width:1024,height:768} : {width:390,height:844});
    await page.waitForFunction(layout => document.querySelector('.layered-village').dataset.layout===layout,
      touch ? 'landscape' : 'portrait');
    await spritesMatch(page,players);
    event('resized with session playing');
    await scene.screenshot({path:join(files,'resized.png')});
    await page.waitForTimeout(1500);
    assert.deepEqual(errors,[]);
  } finally {
    const original = await video.path();
    await context.close();
    const { rename } = require('node:fs/promises');
    await rename(original,join(files,'session.webm'));
    await writeFile(join(files,'timeline.json'),JSON.stringify(events,null,2)+'\n');
  }
}

(async () => {
  const browser = await chromium.launch(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH} : {});
  try {
    await record(browser,'desktop',1440,900);
    await record(browser,'phone',390,844);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode=1; });
