// Late-game frontier sweep: deepest clearable wave per tier for mid/peak/partial builds.
// Run from the repo root: node tools/frontier-sweep.js [tiers]. Analysis only.
// Alpha 0.9.0 deterministic thirty-tier endgame battle simulations.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('game.js','utf8');
function createWorld(seedValue=117){
 let seed=seedValue>>>0;
 const seededMath=Object.create(Math);
 seededMath.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 class Element{
  constructor(id){this.id=id;this.style={};this.dataset={};this.className='';this.classList={add(){},remove(){},toggle(){}};this.innerHTML='';this.textContent='';this.disabled=false;this.hidden=false;this.onclick=null;this.listeners={};this.scrollTop=0;this.width=960;this.height=540;}
  getContext(){return new Proxy({createLinearGradient(){return{addColorStop(){}}}},{get(obj,key){return obj[key]||(()=>{});},set(obj,key,value){obj[key]=value;return true;}});}
  addEventListener(type,cb){this.listeners[type]=cb;}
  querySelectorAll(){return[];}querySelector(){return null;}
 }
 const nodes=new Map(),el=id=>nodes.get(id)||(nodes.set(id,new Element(id)),nodes.get(id));
 class FakeImage{constructor(){this.complete=true;this.naturalWidth=120;this.naturalHeight=120;this.src='';}}
 const sandbox={Image:FakeImage,document:{getElementById:el,querySelectorAll:()=>[],addEventListener(){}},window:{__PK_TEST__:true,addEventListener(){}},
  localStorage:{getItem(){return null;},setItem(){}},Math:seededMath,Date,setTimeout:()=>0,clearTimeout(){},requestAnimationFrame(){},
  performance:{now:()=>1000},console,confirm(){return true;},Blob,URL:{createObjectURL(){return'blob:test';},revokeObjectURL(){}}};
 vm.runInNewContext(code,sandbox,{filename:'game.js'});
 const hooks=sandbox.window.__PK_TEST_TOOLS__;
 assert(hooks,'Game exposes test hooks');
 return {hooks,sandbox};
}
const gearSlots=['amulet','chest','helm','legs','boots','gauntlets','ring1','ring2','ring3','ring4'];
function buildProfile(hooks,peak=false){
 const p=hooks.p();
 const training=peak
  ?{power:1200,haste:500,fort:1000,crit:220,critDmg:500,pierce:250,regen:500,resist:200,multishot:40,range:350,boss:500,shock:150}
  :{power:300,haste:170,fort:450,crit:110,critDmg:110,pierce:100,regen:100,resist:100,multishot:24,range:100,boss:100,shock:45};
 const ascension=peak
  ?{vanguard:40,bastion:40,sunder:30,epoch:40,volley:36}
  :{vanguard:3,bastion:3,sunder:0,epoch:0,volley:0};
 Object.assign(p.training,training);Object.assign(p.ascension,ascension);
 p.level=peak?1000:180;
 Object.assign(p.skills,peak?{
  aim:5,quiver:5,penetrate:5,double:5,focus:5,storm:5,ember:5,frost:5,spark:5,inferno:5,hail:5,tempest:5,
  stone:5,mend:5,thorns:5,ward:5,bulwark:5,laststand:5,fortune:5,scavenger:5,wisdom:5,midas:5,salvage:5,prosperity:5
 }:{aim:5,quiver:5,penetrate:3,double:3,focus:3,stone:5,mend:3,ward:3,bulwark:3,fortune:3});
 Object.assign(p.stations,peak?{ballista:80,thunder:80,cryo:80,gravity:80,midas:80}:{ballista:20,thunder:10,cryo:10,gravity:10});
 Object.assign(p.research,{calibration:peak?15:10,masonry:peak?16:10,attunement:peak?12:6});
 Object.assign(p.legacy,peak?{siegebreaker:30,guardianOath:35,goldenTouch:40}:{siegebreaker:10,guardianOath:10,goldenTouch:5});
 p.inventory=[];p.equipped={};p.socketed={};
 gearSlots.forEach((slot,i)=>{
  const id='sim-gear-'+i;
  const underlying=slot.startsWith('ring')?'ring':slot;
  p.inventory.push({id,slot:underlying,rarity:peak?8:4,plus:peak?50:12});
  p.equipped[slot]=id;
 });
 return p;
}
function simulate({tier,wave,peak=false,crest=false,maxSeconds=40,seed=117}){
 const {hooks}=createWorld(seed);buildProfile(hooks,peak);
 if(crest)for(let t=17;t<=30;t++)hooks.p().dominionCrests[t]=t===30?3:4; // Final seal must be earned by finishing Tier XXX
 const run=hooks.run();
 run.phase='ready';run.wave=wave;run.tier=tier;run.speed=1;
 run.maxHealth=hooks.maxWall();run.health=run.maxHealth;
 hooks.beginWave();
 let maxEnemies=0,maxShots=0,maxParticles=0,maxFloats=0,seconds=0;
 for(let frame=0;frame<maxSeconds*20&&run.phase==='fighting';frame++){
  hooks.tick(.05);seconds=(frame+1)*.05;
  maxEnemies=Math.max(maxEnemies,run.enemies.length);
  maxShots=Math.max(maxShots,run.shots.length);
  maxParticles=Math.max(maxParticles,run.particles.length);
  maxFloats=Math.max(maxFloats,run.floats.length);
 }
 assert(maxEnemies<=24,'Bounded enemies per wave');
 assert(maxShots<=48,'Bounded projectiles per wave');
 assert(maxParticles<=140,'Bounded particle effects');
 assert(maxFloats<=28,'Bounded floating combat text');
 return {tier,wave,profile:peak?'endgame':'midgame',result:run.phase,seconds:+seconds.toFixed(1),survivingWall:Math.round(run.health),startingWall:run.maxHealth,
  escaped:run.breaches,enemyCount:run.total,maxEnemies,maxShots,maxParticles,maxFloats};
}
// --- frontier sweep (temporary analysis script) ---
function clears({tier,wave,profile}){
 const {hooks}=createWorld(117);buildProfile(hooks,profile!=='mid');
 if(profile==='peakCrest')for(let t=17;t<tier;t++)hooks.p().dominionCrests[t]=4;
 const run=hooks.run();
 run.phase='ready';run.wave=wave;run.tier=tier;run.speed=1;
 run.maxHealth=hooks.maxWall();run.health=run.maxHealth;
 hooks.beginWave();
 for(let f=0;f<45*20&&run.phase==='fighting';f++)hooks.tick(.05);
 return {ok:run.phase==='intermission'||run.phase==='completed',wallLeft:run.health/run.maxHealth};
}
function frontier(tier,profile){
 if(clears({tier,wave:10000,profile}).ok)return 10000;
 if(!clears({tier,wave:1,profile}).ok)return 0;
 let lo=1,hi=10000;
 while(hi-lo>Math.max(5,lo*.04)){const mid=Math.round(Math.sqrt(lo*hi));if(clears({tier,wave:mid,profile}).ok)lo=mid;else hi=mid;}
 return lo;
}
const tiers=(process.argv[2]||'1,4,8,12,16,17,18,20,22,24,26,28,29,30').split(',').map(Number);
const out={};
for(const profile of ['mid','peak','peakCrest']){out[profile]={};for(const t of tiers)out[profile][t]=frontier(t,profile);console.log(profile,JSON.stringify(out[profile]));}
// --- partial builds: fraction f of the way from midgame to peak ---
function buildFraction(hooks,f){
 buildProfile(hooks,false);const mid=JSON.parse(JSON.stringify(hooks.p()));
 const {hooks:h2}=createWorld(117);buildProfile(h2,true);const peak=JSON.parse(JSON.stringify(h2.p()));
 const p=hooks.p(),lerp=(a,b)=>Math.round((a||0)+((b||0)-(a||0))*f);
 for(const k of ['training','ascension','stations','research','legacy','skills'])for(const id of new Set([...Object.keys(mid[k]||{}),...Object.keys(peak[k]||{})]))p[k][id]=lerp(mid[k][id],peak[k][id]);
 p.level=lerp(mid.level,peak.level);
 p.inventory.forEach((g,i)=>{g.rarity=lerp(4,8);g.plus=lerp(12,50);});
}
function clearsF({tier,wave,f}){
 const {hooks}=createWorld(117);buildFraction(hooks,f);
 for(let t=17;t<tier;t++)hooks.p().dominionCrests[t]=4;
 const run=hooks.run();run.phase='ready';run.wave=wave;run.tier=tier;run.speed=1;
 run.maxHealth=hooks.maxWall();run.health=run.maxHealth;hooks.beginWave();
 for(let k=0;k<45*20&&run.phase==='fighting';k++)hooks.tick(.05);
 return run.phase==='intermission'||run.phase==='completed';
}
function frontierF(tier,f){
 if(clearsF({tier,wave:10000,f}))return 10000;if(!clearsF({tier,wave:1,f}))return 0;
 let lo=1,hi=10000;while(hi-lo>Math.max(5,lo*.04)){const m=Math.round(Math.sqrt(lo*hi));if(clearsF({tier,wave:m,f}))lo=m;else hi=m;}return lo;
}
for(const f of [.25,.5,.75,.9]){const row={};for(const t of tiers)row[t]=frontierF(t,f);console.log('f='+f,JSON.stringify(row));}
