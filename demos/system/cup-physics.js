/* The cup lift: one planned motion, and the forces it would need.

   Used by the cup demo and by the front page, and sampled by verify/ood_robot_grasp/verify_grasp.py.
   Nothing here draws. */
window.CupPhysics=(()=>{
'use strict';
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.sqrt(dot(a,a)), unit=a=>mul(a,1/norm(a));
const clamp=(a,l=0,h=1)=>Math.min(h,Math.max(l,a));
const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],PI=Math.PI;
const R=.042, mass=.32, gravity=9.81, mu=.55;

// A box-filtered quintic smoothstep gives C³ approach, closure,
// load transfer and retraction with exact rest outside each phase.
function travel(u){return u*u*u*(10+u*(-15+6*u))}
function travelInt(u){return u**4*(2.5-3*u+u*u)}
function horizontalInt(u){
  return u<=0?0:u>=1?u-.5:u>.5?u-.5+travelInt(1-u):travelInt(u);
}
function move(t,start,end){
  if(t<=start)return 0;
  if(t>=end)return 1;
  const w=.025,u=(t-start)/(end-start)*(1+2*w);
  return clamp((horizontalInt(u)-horizontalInt(u-2*w))/(2*w));
}
// Symmetric minimum-jerk flight. Quintic B-spline control points
// (metres, not sampled poses) from constrained least squares on the
// integrated squared jerk, with 30 Hz RMS <= 7.48 and peak <= 21.65.
// Short knots resolve the load transitions. Four repeated controls
// enforce zero v, a and jerk at rest. At the apex x is odd about
// the midpoint and y even, with matching derivatives through order 4.
const knots=[0,0,0,0,0,0,.001,.006,.010,.016,.024,.032,.050,.090,.16,.30,.50,.70,.70,.70,.70,.70,.70];
const controls=[
  [0,0],
  [0,0],
  [0,0],
  [0,0],
  [3.391774797301128e-06,8.490566727276105e-06],
  [3.184385985377514e-05,7.956487385904487e-05],
  [0.0001217425882627382,0.0003066608285443376],
  [0.0002394538851761552,0.0006003527162342093],
  [0.0004058539307298104,0.001022721418594219],
  [0.001060240416807995,0.002637359183660343],
  [0.003485898956010536,0.008490474168236561],
  [0.01285692675348529,0.02976301269012172],
  [0.04266264671082923,0.08918230271345859],
  [0.09418891231833709,0.1646608171010814],
  [0.1521756667813029,0.2094908548715013],
  [0.197391888927101,0.22056],
  [0.22,0.22056],
];
// Differentiate the basis analytically, then apply de Boor's algorithm
// to position and acceleration on the same knot span.
function derivative(points,degree,offset){
  return points.slice(1).map((p,i)=>{
    const scale=degree/(knots[i+degree+1+offset]-knots[i+1+offset]);
    return p.map((x,j)=>(x-points[i][j])*scale);
  });
}
const accelerations=derivative(derivative(controls,5,0),4,1);
function spline(t,span,points,degree){
  const d=points.slice(span-5,span-5+degree+1).map(p=>p.slice());
  for(let level=1;level<=degree;level++){
    for(let j=degree;j>=level;j--){
      const i=span-degree+j;
      const u=(t-knots[i])/(knots[i+degree-level+1]-knots[i]);
      for(let k=0;k<2;k++)d[j][k]=(1-u)*d[j-1][k]+u*d[j][k];
    }
  }
  return d[degree];
}
function motion(t){
  if(t<=.85||t>=2.25)return {cup:[t<=.85?-.22:.22,.07,.14],ax:0,ay:0};
  const u=Math.min(t-.85,2.25-t,.7), sign=t<=1.55?1:-1;
  let span=5;
  while(span<controls.length-1 && u>=knots[span+1])span++;
  const [x,y]=spline(u,span,controls,5);
  const [ax,ay]=spline(u,span,accelerations,3);
  return {cup:[sign*(x-.22),.07+y,.14],ax:sign*ax,ay};
}
function pose(time){
  const t=clamp(time,0,3);
  const {cup,ax,ay}=motion(t);
  const approach=1-move(t,0,.55), retract=move(t,2.53,3);
  const center=add(cup,[0,.071*approach+.055*retract,-.02*(approach+retract)]);
  const gap=R+.026*(1-move(t,.55,.69)+move(t,2.39,2.53));
  const lPad=sub(center,mul(X,gap)), rPad=add(center,mul(X,gap));
  const wrist=add(center,[0,.134,-.078]);
  const base=[0,0,-.22], shoulder=add(base,[0,.22,0]);
  // Elbow-up solution in the vertical plane of the yawed shoulder.
  const d=sub(wrist,shoulder), length=norm(d), dir=unit(d);
  const up=unit(sub(Y,mul(dir,dir[1])));
  const along=(.34**2-.30**2+length**2)/(2*length);
  const elbow=add(shoulder,add(mul(dir,along),mul(up,Math.sqrt(.34**2-along**2))));

  // Each side carries half the vertical load (zero net torque).
  // Opposed normals are pinchForceN ± m*ax/2. Allow margin even
  // on the less loaded side. Table carries weight during handoff.
  const loaded=clamp(move(t,.69,.84)-move(t,2.26,2.39));
  const tangential=mass*(gravity+ay), differential=mass*ax/2;
  const required=1.35*tangential/(2*mu)+Math.hypot(differential,.005);
  // Preload for the endpoint acceleration envelope (3.4 vertical,
  // 1.35 lateral, m/s²), then blend into instantaneous load control.
  const preload=1.35*mass*(gravity+3.4)/(2*mu)+mass*1.35/2;
  const blend=move(Math.min(t-.85,2.25-t),.025,.105);
  const pinchForceN=loaded*(preload+(required-preload)*blend);
  const state={base,shoulder,elbow,wrist,lPad,rPad,cup,cupTilt:0,pinchForceN};
  return {state,usage:pinchForceN>0?loaded**2*tangential/(2*mu*pinchForceN):0};
}

// ---------------------------------------------------------------------------
// The check. grip scales the squeeze only; the motion never changes.
// ---------------------------------------------------------------------------
const CRACK=12, SAFE_USE=.92, GHOST_LIMIT=.15, LAST=3;
/** Forces on the cup at time t: squeeze per pad, friction per pad, and any lift that no real contact explains. */
function forces(t,grip=1){
  const {state:s,usage}=pose(t), demand=usage*mu*s.pinchForceN;      // friction each pad must supply
  const squeeze=s.pinchForceN*grip, most=mu*squeeze, given=Math.min(demand,most);
  const airborne=s.cup[1]>.0703;
  return {s,squeeze,demand,given,used:squeeze>1e-9?demand/most:0,needed:demand/mu,ghost:airborne?2*(demand-given)/mass:0};
}
/** What verify_grasp.py measures, the way it measures it: 91 frames, with acceleration taken from the positions it can see. */
function audit(grip=1){
  const a={force:0,used:0,ghost:0,gap:0,lift:0,slipFrom:null,slipTime:0};
  const seen=i=>pose(i/30).state.cup;
  for(let i=0;i<=90;i++){
    const f=forces(i/30,grip), s=f.s;
    a.force=Math.max(a.force,f.squeeze); a.lift=Math.max(a.lift,s.cup[1]-.07);
    if(s.cup[1]-.07>.003){
      const [p,q,n]=[seen(i-1),s.cup,seen(i+1)], lift=mass*(gravity+(n[1]-2*q[1]+p[1])*900), side=mass*(n[2]-2*q[2]+p[2])*900;
      const load=Math.hypot(lift,side), most=2*mu*f.squeeze, used=load/most;
      a.used=Math.max(a.used,used); a.ghost=Math.max(a.ghost,Math.max(0,load-most)/mass);
      a.gap=Math.max(a.gap,...[s.lPad,s.rPad].map(p=>Math.abs(norm(sub(p,s.cup))-R)));
      if(used>1){ a.slipFrom??=i/30; a.slipTime+=1/30; }
    }
  }
  return a;
}

/** What verify_grasp.py samples: always at the verified grip. */
const getState=t=>pose(t).state;
return {add,sub,mul,dot,cross,norm,unit,clamp,X,Y,Z,PI,R,H:.14,mass,gravity,mu,travel,move,pose,forces,audit,getState,CRACK,SAFE_USE,GHOST_LIMIT,LAST};
})();
window.getState=window.CupPhysics.getState;
