// Real browser touch, both directions of the physical Arméra chairlift.
const s=window.__ski,result={passed:true,checks:[],warnings:[]},wait=ms=>new Promise(r=>setTimeout(r,ms));
function check(label,pass,details={}){result.checks.push({label,passed:!!pass,...details});if(!pass)throw Error(label);}
async function until(pred,label,ms=45000){const t=performance.now()+ms;while(performance.now()<t){if(pred())return;await wait(150);}throw Error('Timed out: '+label);}
const btn=()=>document.getElementById('fr-lift-action');
const visible=()=>{const b=btn();return b&&!b.hidden&&!b.disabled&&b.getBoundingClientRect().width>0;};
async function press(action,dir){
  await until(()=>visible()&&btn().dataset.action===action&&btn().dataset.direction===dir,action+' '+dir);
  const b=btn(),r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
  check(action+' '+dir+' hit target',r.width>=44&&r.height>=44&&b.contains(document.elementFromPoint(x,y)));
  await tap(x,y,100);
}
try{
  check('Full mapped piste inventory',FR_RESORT.fullDomain&&AVZ_DATA.pistes.length===277&&AVZ_DATA.pistes.filter(p=>p.k==='connection').length===8&&AVZ_DATA.courses.length===83);
  await s.ui().go();await until(()=>s.ui().state==='run'&&s.map.seen,'route picker');
  const free=s.map.items.find(it=>it.kind==='free');check('Free route available',!!free);
  s.map.go('free',free.i);s.map.open(false);s.app().paused=false;
  await until(()=>!s.avz.pickOpen&&s.game().mode==='run'&&s.map.state().mode==='free'&&btn(),'free mode');
  s.tod('day');await until(()=>s.avz.lift&&!s.avz.lift.closed()&&s.town.car?.lifts?.length,'daytime lifts');
  const l=s.map.lifts.find(l=>l.osmId===48520886);
  const cars=s.town.car.lifts.filter(q=>q.id===l?.id);
  check('Single physical bidirectional Arméra lift',l&&Math.abs(l.a1-l.a0)<20&&cars.length===1,{lift:l?.n,drop:l?.a1-l?.a0});
  for(const [index,dir] of [[0,'forward'],[1,'reverse']]){
    const b=l.p[index?l.p.length-1:0],target=l.p[index?0:l.p.length-1];
    let fixture=null;
    for(const r of [6,12,20,28])for(let i=0;i<16;i++){
      const x=b[0]+r*Math.cos(i*Math.PI/8),z=b[1]+r*Math.sin(i*Math.PI/8);
      if(s.avz.wall(x,z,1.8))continue;
      if(s.map.lifts.some(q=>q.id!==l.id&&q.a1-q.a0>20&&Math.hypot(q.p[0][0]-x,q.p[0][1]-z)<r+2))continue;
      fixture=[x,z];break;
    }
    check('Safe test position '+dir,!!fixture);
    s.game().relocate(...fixture);
    await until(()=>visible()&&btn().dataset.action==='board'&&btn().dataset.liftId===l.id&&btn().dataset.direction===dir,'board '+dir);
    await press('board',dir);
    await until(()=>s.map.test.riding()&&visible()&&btn().dataset.action==='summit','ride '+dir);
    const ride=s.town.car.ride,pos=s.avz.lift.pos();
    check('Native Arméra ride '+dir,ride?.L?.id===l.id&&ride.reverse===(dir==='reverse')&&pos.every(Number.isFinite)&&Math.hypot(pos[0]-b[0],pos[2]-b[1])<120,{pos,start:b});
    await snap('02-armera-'+dir);
    await press('summit',dir);
    await until(()=>!s.map.test.riding()&&!s.avz.hold,'arrived '+dir);
    const p=s.game().s.p;
    check('Arrival at opposite valley station '+dir,Math.hypot(p[0]-target[0],p[2]-target[1])<=320&&Math.hypot(p[0]-target[0],p[2]-target[1])<Math.hypot(p[0]-b[0],p[2]-b[1]),{position:p.slice(),target});
    await snap('03-armera-'+dir+'-arrival');
  }
  check('Simulation ready after both transfers',s.game().mode==='run'&&s.app().ready&&!s.map.test.riding());
}catch(e){result.passed=false;result.warnings.push(String(e.stack||e));}
return result;
