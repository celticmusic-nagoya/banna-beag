'use strict';
// BB-SEO-03: in-memory review core only. No network, DOM, cookies, storage,
// Google ID or live adapter; reload starts unknown. Do not install in release.
const CANONICAL = 'https://celticmusic-nagoya.github.io/banna-beag/';
const instruments = ['bouzouki','harp','fiddle','bodhran','whistle','accordion','flute','concertina'];
const eventIds = ['market-1206','meieki-1224','meieki-1225'];
const platforms = ['instagram','x','youtube'];
const rules = Object.freeze({
  view_join: {once:true}, view_session: {once:true},
  view_event: {key:'event_id', values:eventIds, once:true},
  social_click: {key:'platform', values:platforms, once:false},
  line_click: {once:false},
  instrument_discovery: {key:'instrument',values:instruments,once:true},
  village_complete: {once:true}
});
function createReviewCore(sink) {
  if(typeof sink !== 'function') throw new TypeError('explicit local test sink required');
  let consent='unknown';
  const seen=new Set();
  return Object.freeze({
    status:()=>consent,
    choose(value) {
      if(value !== 'granted' && value !== 'denied') throw new TypeError('invalid choice');
      consent=value;
      // No queue, no replay and no clearing per-page dedupe on consent toggles.
    },
    emit(name,params={}) {
      if(consent!=='granted'||typeof name!=='string'||!Object.hasOwn(rules,name)) return false;
      if(!params||Object.getPrototypeOf(params)!==Object.prototype) return false;
      const r=rules[name], keys=Reflect.ownKeys(params);
      if(keys.length!==(r.key?1:0)|| (r.key && keys[0]!==r.key)) return false;
      const value=r.key?params[r.key]:undefined;
      if(r.key&&!r.values.includes(value)) return false;
      const id=JSON.stringify([name,value]);
      if(r.once&&seen.has(id))return false;
      const payload=Object.freeze(r.key?{page_location:CANONICAL,[r.key]:value}:{page_location:CANONICAL});
      // Mark before calling sink to prevent reentry or duplicate retries.
      if(r.once)seen.add(id);
      try {sink(Object.freeze({name,params:payload}));return true;} catch {return false;}
    }
  });
}
module.exports={createReviewCore};
