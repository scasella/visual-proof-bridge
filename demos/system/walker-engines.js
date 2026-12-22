/* The four walker engines (Arm A-D) and the live 13-segment Newtonian audit.
   Poses and renderers are exact copies of demos/walkers/*.html; verify/verify_all.py holds them to zero pixel difference.
   Used by walker_compare.html and index.html. The last argument, K, draws a sharper picture on a canvas K times the size,
   for a still frame; K = 1 is the verified one. */
window.WalkerEngines = (() => {
  'use strict';

  // =========================================================================
  // ARM A — Exact verified pose & renderer from demos/walkers/arm_a.html
  // =========================================================================
  function createArmA(canvas, K = 1) {
    const ctx = canvas.getContext('2d');
    const {sin,cos,PI,sqrt,hypot} = Math;
    const add=(a,b)=>a.map((v,i)=>v+b[i]), mul=(a,k)=>a.map(v=>v*k);
    const sub=(a,b)=>add(a,mul(b,-1)), mix=(a,b,u)=>add(a,mul(sub(b,a),u));
    const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
    const unit=a=>mul(a,1/hypot(...a));
    const ease=u=>u*u*u*(10+u*(-15+6*u));
    function getPose(t) {
      const phase=PI*(t-.06), swing=cos(phase), speed=.56;
      const pelvis=[-.032*sin(phase),.914-.025*cos(2*phase),speed*t];
      const chest=add(pelvis,[0,.485,.034]);
      const p={pelvis,chest,head:add(chest,[0,.268,.018])};
      for(const side of [-1,1]){
        const id=side<0?'l':'r';
        const clock=t-(side+1)/2, stride=Math.floor(clock/2)*2;
        const u=Math.max(0,(clock-stride-1.12)/.88);
        const progress=ease(Math.max(0,Math.min(1,(u-.12)/.76)));
        const lift=.122*sin(PI*u)**2;
        const ankle=[side*.092,.08+lift,speed*(t-clock+stride+.56+2*progress)];
        const pitch=-.21*sin(2*PI*u)*sin(PI*u)**2;
        const toe=add(ankle,[0,.19*sin(pitch)-.08*cos(pitch),.19*cos(pitch)+.08*sin(pitch)]);
        const yaw=.16*swing;
        const hip=add(pelvis,[side*.104*cos(yaw),0,-side*.104*sin(yaw)]);
        const axis=sub(ankle,hip), n=unit(axis);
        const bend=unit(sub([0,0,1],mul(n,n[2])));
        const knee=add(mix(hip,ankle,.5),mul(bend,sqrt(.45**2-dot(axis,axis)/4)));
        const shoulder=add(chest,[side*.206*cos(yaw),.019,side*.206*sin(yaw)]);
        const angle=side*.38*swing-.14;
        const elbow=add(shoulder,[side*.032,-.29*cos(angle),.29*sin(angle)]);
        const flex=angle+.33+.1*side*swing;
        const hand=add(elbow,[0,-.31*cos(flex),.31*sin(flex)]);
        for(const [name,pos] of Object.entries({Hip:hip,Knee:knee,Ankle:ankle,Toe:toe,Shoulder:shoulder,Elbow:elbow,Hand:hand}))
          p[id+name]=pos;
      }
      return p;
    }
    let camera = null;
    function setCamera(azimDeg, elevDeg, dist) {
      const a=azimDeg*PI/180, e=elevDeg*PI/180;
      camera={right:[cos(a),0,-sin(a)], up:[-sin(a)*sin(e),cos(e),-cos(a)*sin(e)],
        view:[sin(a)*cos(e),sin(e),cos(a)*cos(e)], dist};
    }
    const pearl=['#faffff','#b9d4df','#4b687e'], dark=['#536b83','#22334b','#091224'],
          orange=['#ffcf76','#ff7536','#972c22'], light=['#dbffff','#51fffa','#00a9ce'];
    function renderAt(t) {
      const p=getPose(t), {right,up,view,dist}=camera;
      const center=[p.pelvis[0],.89,p.pelvis[2]];
      function project(v){
        const d=sub(v,center), depth=dist-dot(d,view), k=735/depth;
        return [320+k*dot(d,right), 200-k*dot(d,up), depth, k];
      }
      function gradient(g,colors){ colors.forEach((c,i)=>g.addColorStop(i/(colors.length-1),c)); return g; }
      ctx.setTransform(K,0,0,K,0,0);
      ctx.fillStyle=gradient(ctx.createRadialGradient(320,175,10,320,190,390),['#23435a','#13273d','#091321']);
      ctx.fillRect(0,0,640,400);
      function line(a,b,color,w){ ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.strokeStyle=color; ctx.lineWidth=w; ctx.stroke(); }
      const base=Math.floor(center[2]*2);
      for(let i=-18;i<=18;i++)for(let j=base-18;j<=base+18;j++){
        const a=project([i/2,0,j/2]); if(a[2]<.2)continue;
        const fade=Math.max(0,1-hypot(i,j-center[2]*2)/17); if(!fade)continue;
        for(const x of [0,1]){
          const b=project([(i+x)/2,0,(j+1-x)/2]);
          if(b[2]>.2) line(a,b,'rgba(113,193,222,'+fade*.31+')',(x?j:i)%2?.55:1);
        }
      }
      function shadow(v,w,l,opacity){
        const [x,,z]=v; ctx.save();
        const o=project([x,0,z]), a=project([x+w,0,z]), b=project([x,0,z+l]);
        ctx.transform(a[0]-o[0],a[1]-o[1],b[0]-o[0],b[1]-o[1],o[0],o[1]);
        ctx.fillStyle=gradient(ctx.createRadialGradient(0,0,0,0,0,1),['rgba(0,5,16,'+opacity+')','rgba(0,5,16,0)']);
        ctx.fillRect(-1,-1,2,2); ctx.restore();
      }
      shadow(p.pelvis,.66,.86,.55);
      const parts=[];
      function ball(v,r,c){
        const [x,y,d,k]=project(v), s=r*k; if(d<=0)return;
        parts.push([d,()=>{
          ctx.fillStyle=gradient(ctx.createRadialGradient(x-s*.38,y-s*.48,0,x,y,s),c);
          ctx.beginPath(); ctx.arc(x,y,s,0,2*PI); ctx.fill();
        }]);
      }
      function shell(a,b,r,s,c){
        const [x,y,d,k]=project(a), [X,Y,D,K]=project(b); if(Math.min(d,D)<=0)return;
        parts.push([(d+D)/2,()=>{
          const len=hypot(X-x,Y-y), R=r*k, S=s*K, m=Math.max(R,S);
          ctx.save(); ctx.translate(x,y); ctx.rotate(Math.atan2(Y-y,X-x));
          ctx.fillStyle=gradient(ctx.createLinearGradient(0,-m,0,m),[c[2],c[1],c[0],c[1],c[2]]);
          ctx.beginPath(); ctx.arc(0,0,R,PI/2,PI*1.5); ctx.arc(len,0,S,-PI/2,PI/2); ctx.closePath(); ctx.fill(); ctx.restore();
        }]);
      }
      const {pelvis:h,chest:c,head:f}=p;
      shell(p.lHip,p.rHip,.084,.084,dark); shell(h,c,.081,.11,dark);
      shell(mix(h,c,.12),mix(h,c,.24),.109,.1,orange); shell(mix(h,c,.52),c,.114,.157,pearl);
      shell(p.lShoulder,p.rShoulder,.069,.069,dark); shell(c,f,.059,.054,dark); ball(f,.124,pearl);
      const offset=(x,y,z)=>add(f,[x,y,z]);
      shell(offset(-.053,0,.084),offset(.053,0,.084),.056,.056,dark);
      shell(offset(-.045,.003,.139),offset(.045,.003,.139),.009,.009,light);
      ball(add(c,[0,-.018,.145]),.044,dark); ball(add(c,[0,-.018,.177]),.024,light);
      for(const id of ['l','r']){
        const [hip,k,a,to,s,e,b]=['Hip','Knee','Ankle','Toe','Shoulder','Elbow','Hand'].map(n=>p[id+n]);
        const sign=id==='l'?-1:1;
        ball(offset(sign*.117,0,0),.036,orange);
        shadow(mix(a,to,.4),.155,.27,.88*Math.exp(-10*(a[1]-.08)));
        for(const [start,end,r,R,color] of [[hip,k,.083,.063,pearl],[k,a,.065,.042,pearl],[s,e,.058,.044,orange],[e,b,.052,.035,pearl]]){
          shell(start,end,r*.65,R*.77,dark); shell(mix(start,end,.23),mix(start,end,.77),r,R,color);
        }
        ball(s,.076,pearl); ball(e,.048,dark); ball(b,.055,dark);
        ball(k,.066,dark); ball(add(k,[sign*.054,0,0]),.027,orange); ball(a,.046,dark);
        const heel=add(a,[0,-.034,-.034]), front=add(to,[0,.04,-.025]);
        shell(heel,front,.046,.04,dark); shell(a,add(front,[0,.023,-.012]),.055,.042,orange);
      }
      parts.sort((a,b)=>b[0]-a[0]).forEach(part=>part[1]());
    }
    setCamera(90, 8, 4.2);
    return { getPose, setCamera, renderAt };
  }

  // =========================================================================
  // ARM B R2 — Exact verified pose; ZERO-ALLOCATION scalar raycast loop (P1-7!)
  // =========================================================================
  function createArmB(canvas, K = 1) {
    const ctx = canvas.getContext('2d');
    const {sin,cos,PI,sqrt,floor} = Math;
    const add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]);
    const mul=(a,k)=>a.map(x=>x*k), dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
    const unit=a=>mul(a,1/sqrt(dot(a,a)));
    const cross=([a,b,c],[x,y,z])=>[b*z-c*y,c*x-a*z,a*y-b*x];
    const X=[1,0,0], Y=[0,1,0], Z=[0,0,1];
    function smooth(x){ x=Math.max(0,Math.min(1,x)); return x*x*x*(10+x*(-15+6*x)); }
    function getPose(t) {
      const w=PI*(t-.03), speed=.72;
      const pelvis=[-.054*sin(w),1.013-.087*cos(w)**4,speed*t];
      const chest=add(pelvis,[0,.455,.032]);
      const p={pelvis,chest,head:add(chest,[0,.258,.022])};
      for(const s of [-1,1]){
        const side=s<0?'l':'r', phase=t-(s>0?1:0);
        const cycle=floor(phase/2), u=phase-2*cycle;
        const strike=.19*(1-smooth(u/.15)), push=.39*smooth((u-.82)/.28);
        const pitch=strike-push+.58*smooth((u-1.22)/.56);
        const lift=.112*smooth((u-1.1)/.32)*smooth((2-u)/.26);
        const step=smooth((u-1.19)/.81);
        const plant=speed*(2*cycle+(s>0?1:0)+.53+2*step);
        const pivot=.185-.237*smooth((u-1.22)/.56);
        const anchor=u<.5 ? -.052 : pivot;
        const ankle=[s*.092,.014+lift+.066*cos(pitch)-anchor*sin(pitch),
                     plant+anchor*(1-cos(pitch))-.066*sin(pitch)];
        const toe=add(ankle,[0,.185*sin(pitch)-.066*cos(pitch),.185*cos(pitch)+.066*sin(pitch)]);
        const yaw=-.18*s*cos(w);
        const hip=add(pelvis,[s*.105*cos(yaw),0,.105*sin(yaw)]);
        const chord=sub(ankle,hip);
        const pole=unit(sub(Z,mul(chord,chord[2]/dot(chord,chord))));
        const knee=add(mul(add(hip,ankle),.5),mul(pole,sqrt(.47**2-dot(chord,chord)/4)));
        const swing=s*cos(w-.12);
        const shoulder=add(chest,[s*.212*cos(.14*swing),0,.212*sin(.14*swing)]);
        function armLink(start,len,angle){
          return add(start,mul([s*.07,-cos(angle)*sqrt(1-.07**2),sin(angle)*sqrt(1-.07**2)],len));
        }
        const elbow=armLink(shoulder,.309,.42*swing-.14);
        const hand=armLink(elbow,.301,.49*swing+.23);
        for(const [name,v] of Object.entries({Hip:hip,Knee:knee,Ankle:ankle,Toe:toe,Shoulder:shoulder,Elbow:elbow,Hand:hand}))
          p[side+name]=v;
      }
      return p;
    }
    const W=640*K, H=400*K, CX=W/2, CY=H/2, F=746*K, depth=new Float32Array(W*H);
    const layer=Object.assign(document.createElement('canvas'),{width:W,height:H}).getContext('2d');
    const frame=layer.createImageData(W,H), words=new Uint32Array(frame.data.buffer);
    let az=90*PI/180, el=8*PI/180, distance=4.2, eye, right, up, view;
    function project(p){ const v=sub(p,eye), d=dot(v,view); return [CX+F*dot(v,right)/d, CY-F*dot(v,up)/d, d]; }
    function floorGrid(p){
      ctx.fillStyle='#152331'; ctx.fillRect(0,0,W,H);
      function line(a,b,strong){
        let A=project(a), B=project(b);
        if(A[2]<.1 && B[2]<.1)return;
        const cut=()=>project(add(a,mul(sub(b,a),(.1-A[2])/(B[2]-A[2]))));
        if(A[2]<.1)A=cut(); else if(B[2]<.1)B=cut();
        ctx.strokeStyle=strong?'#426075':'#2d4355'; ctx.lineWidth=(strong?1.1:.8)*K;
        ctx.beginPath(); ctx.moveTo(A[0],A[1]); ctx.lineTo(B[0],B[1]); ctx.stroke();
      }
      const z=floor(p.pelvis[2]);
      for(let i=-48;i<=48;i++){ line([i/4,0,z-12],[i/4,0,z+12],i%4===0); line([-12,0,z+i/4],[12,0,z+i/4],i%4===0); }
      const fade=ctx.createLinearGradient(0,0,0,H);
      fade.addColorStop(0,'#152331'); fade.addColorStop(.74,'#15233100');
      ctx.fillStyle=fade; ctx.fillRect(0,0,W,H);
      function shadow([x,,z],w,h,opacity){
        ctx.fillStyle='rgba(2,8,15,'+opacity+')';
        for(let j=1;j<=18;j++){
          ctx.beginPath();
          for(let k=0;k<40;k++){
            const a=k*PI/20, r=.25+j/21;
            const [u,v]=project([x+w*r*cos(a),0,z+h*r*sin(a)]);
            ctx.lineTo(u,v);
          }
          ctx.fill();
        }
      }
      shadow(p.pelvis,.37,.66,.045);
      for(const a of [p.lAnkle,p.rAnkle]) shadow(add(a,[0,0,.065]),.107+a[1]*.23,.22,.12*Math.exp(-13*(a[1]-.08)));
    }
    const ivory=[216,229,232], metal=[56,78,95], rubber=[23,34,48], orange=[255,106,32], cyan=[66,244,255];
    const light=unit([.5,1,.48]);
    const lx=light[0], ly=light[1], lz=light[2];

    // Zero-allocation scalar ellipsoid raytracer (exact pixel parity with demos/walkers/arm_b_r2.html, ~3-4x faster)
    function shell(c,r,color,axis=Y,hint=X){
      const [px,py,d]=project(c), R=Math.max(r[0],r[1],r[2]); if(d<=R)return;
      const bound=R*(F+Math.hypot(px-CX,py-CY))/(d-R)+2;
      const x0=Math.max(0,floor(px-bound)), x1=Math.min(W,Math.ceil(px+bound));
      const y0=Math.max(0,floor(py-bound)), y1=Math.min(H,Math.ceil(py+bound));
      const z=unit(cross(hint,axis)), xAx=cross(axis,z);
      const b00=xAx[0]/r[0], b01=xAx[1]/r[0], b02=xAx[2]/r[0];
      const b10=axis[0]/r[1], b11=axis[1]/r[1], b12=axis[2]/r[1];
      const b20=z[0]/r[2], b21=z[1]/r[2], b22=z[2]/r[2];

      const ex=eye[0]-c[0], ey=eye[1]-c[1], ez=eye[2]-c[2];
      const ox=b00*ex+b01*ey+b02*ez, oy=b10*ex+b11*ey+b12*ez, oz=b20*ex+b21*ey+b22*ez;
      const dx0=(b00*right[0]+b01*right[1]+b02*right[2])/F;
      const dx1=(b10*right[0]+b11*right[1]+b12*right[2])/F;
      const dx2=(b20*right[0]+b21*right[1]+b22*right[2])/F;
      const dy0=-(b00*up[0]+b01*up[1]+b02*up[2])/F;
      const dy1=-(b10*up[0]+b11*up[1]+b12*up[2])/F;
      const dy2=-(b20*up[0]+b21*up[1]+b22*up[2])/F;
      const sxScale=(x0+.5-CX)/F;
      const vx=view[0]+right[0]*sxScale, vy=view[1]+right[1]*sxScale, vz=view[2]+right[2]*sxScale;
      const st0=b00*vx+b01*vy+b02*vz, st1=b10*vx+b11*vy+b12*vz, st2=b20*vx+b21*vy+b22*vz;
      const C=ox*ox+oy*oy+oz*oz-1;

      const eLen=1/sqrt(ex*ex+ey*ey+ez*ez);
      let hx=lx+ex*eLen, hy=ly+ey*eLen, hz=lz+ez*eLen;
      const hInv=1/sqrt(hx*hx+hy*hy+hz*hz); hx*=hInv; hy*=hInv; hz*=hInv;
      const vw0=view[0], vw1=view[1], vw2=view[2];
      const isCyan=color===cyan, cr=color[0], cg=color[1], cb=color[2];
      const pixels=frame.data, span=rowSpan(ox,oy,oz,dx0,dx1,dx2,C);

      for(let y=y0; y<y1; y++){
        const fy=y+.5-CY;
        let r0=st0+dy0*fy, r1=st1+dy1*fy, r2=st2+dy2*fy;
        if(!span(r0,r1,r2)) continue;
        let idx=y*W+x0, x=x0;
        const from=x0+floor(span.lo)-1, to=Math.min(x1,x0+span.hi+2);
        for(; x<from; x++, idx++){ r0+=dx0; r1+=dx1; r2+=dx2; }
        for(; x<to; x++, idx++, r0+=dx0, r1+=dx1, r2+=dx2){
          const A=r0*r0+r1*r1+r2*r2, B=ox*r0+oy*r1+oz*r2, disc=B*B-A*C;
          if(disc<0) continue;
          const t=(-B-sqrt(disc))/A;
          if(t>=depth[idx]) continue;
          depth[idx]=t;
          const q0=ox+r0*t, q1=oy+r1*t, q2=oz+r2*t;
          let nx=b00*q0+b10*q1+b20*q2;
          let ny=b01*q0+b11*q1+b21*q2;
          let nz=b02*q0+b12*q1+b22*q2;
          const nInv=1/sqrt(nx*nx+ny*ny+nz*nz);
          nx*=nInv; ny*=nInv; nz*=nInv;
          const nl=nx*lx+ny*ly+nz*lz;
          const shade=isCyan ? 1 : (.43 + .55*(nl>0?nl:0) + .12*ny);
          const nh=nx*hx+ny*hy+nz*hz;
          const spec=nh>.5 ? 88*pow28(nh) : 0;
          const nv=Math.abs(nx*vw0+ny*vw1+nz*vw2);
          const e=1-nv, rim=e>0 ? 48*(e*e*e) : 0;
          const o=idx*4;
          pixels[o]  =cr*shade+spec+rim*.52;
          pixels[o+1]=cg*shade+spec+rim*.76;
          pixels[o+2]=cb*shade+spec+rim*1.00; pixels[o+3]=255;
        }
      }
    }
    function ball(c,r,col){ shell(c,[r,r,r],col); }
    function link(a,b,r,col,f=.5,length=.55){ const v=sub(b,a); shell(add(a,mul(v,f)),[r,length*sqrt(dot(v,v)),r],col,unit(v)); }
    function renderAt(t) {
      const p=getPose(t), {pelvis,chest,head}=p;
      view=[-sin(az)*cos(el),-sin(el),-cos(az)*cos(el)];
      right=[cos(az),0,-sin(az)]; up=cross(right,view);
      eye=sub([pelvis[0],.91,pelvis[2]],mul(view,distance));
      floorGrid(p);
      words.fill(0); depth.fill(Infinity);
      const across=unit(sub(p.rShoulder,p.lShoulder)), front=cross(across,Y);
      shell(pelvis,[.17,.109,.115],metal,Y,unit(sub(p.rHip,p.lHip)));
      link(pelvis,chest,.104,rubber);
      shell(add(pelvis,[0,.128,.009]),[.126,.066,.106],orange);
      shell(add(chest,[0,-.071,0]),[.19,.218,.127],ivory,Y,across);
      shell(add(chest,mul(front,.118)),[.069,.024,.013],rubber,Y,across);
      shell(add(chest,mul(front,.13)),[.043,.007,.005],cyan,Y,across);
      link(chest,head,.063,metal);
      shell(head,[.111,.139,.115],ivory);
      shell(add(head,[0,.004,.047]),[.108,.069,.083],rubber);
      shell(add(head,[0,.011,.121]),[.063,.009,.012],cyan);
      for(const s of [-1,1]){
        const j=name=>p[(s<0?'l':'r')+name];
        const [h,k,a,toe,b,e,m]=['Hip','Knee','Ankle','Toe','Shoulder','Elbow','Hand'].map(j);
        ball(add(head,[s*.105,0,0]),.026,orange);
        ball(h,.08,rubber); link(h,k,.061,metal); link(h,k,.09,ivory,.43,.46);
        ball(k,.073,rubber); ball(add(k,[s*.055,0,0]),.033,orange);
        link(k,a,.044,metal); link(k,a,.074,ivory,.43,.43);
        ball(a,.054,rubber);
        const ray=unit(sub(toe,a));
        const forward=unit(add(mul(ray,.185),mul(cross(ray,X),.066)));
        const normal=cross(forward,X);
        const shoe=(z,y)=>add(add(toe,mul(forward,z-.185)),mul(normal,y));
        for(const z of [-.052,.185]) shell(shoe(z,0),[.059,.014,.014],rubber,normal);
        shell(shoe(.0665,.006),[.074,.020,.132],rubber,normal);
        shell(shoe(.0665,.033),[.07,.041,.127],orange,normal);
        ball(b,.083,orange); link(b,e,.047,metal); link(b,e,.063,ivory,.47,.4);
        ball(e,.052,rubber); link(e,m,.04,metal); link(e,m,.058,ivory,.42,.41);
        shell(m,[.045,.074,.052],rubber,unit(sub(m,e)));
      }
      layer.putImageData(frame,0,0); ctx.drawImage(layer.canvas,0,0);
    }
    function setCamera(azimDeg, elevDeg, dist) { az=azimDeg*PI/180; el=elevDeg*PI/180; distance=dist; }
    return { getPose, setCamera, renderAt };
  }

  /**
   * Which pixels of a row can a ray hit an ellipsoid on? The hit test is a quadratic in the column, so its two roots
   * bound the run. Callers still test every pixel inside it, which keeps the picture identical to the standalone files.
   */
  function rowSpan(ox,oy,oz,ux,uy,uz,C){
    const od=ox*ux+oy*uy+oz*uz, a=od*od-C*(ux*ux+uy*uy+uz*uz);
    function span(x,y,z){
      const os=ox*x+oy*y+oz*z, b=os*od-C*(x*ux+y*uy+z*uz), c=os*os-C*(x*x+y*y+z*z), q=b*b-a*c;
      if(!(a<0)){ span.lo=-1e4; span.hi=1e4; return true; }
      if(q<-1e-9*b*b) return false;
      const root=Math.sqrt(q>0?q:0);
      span.lo=(-b+root)/a; span.hi=(-b-root)/a;
      return true;
    }
    return span;
  }

  /**
   * The lit grid floor for one camera and moment. Side-by-side arms look at the same floor, so it is kept until the view
   * moves, together with what shade() needs to lay each robot's own contact shadows on the pixels near its feet.
   */
  const makeFloorPlate = K => {
    const {max,min,abs,floor,sqrt} = Math, W=640*K, H=400*K, N=W*H, words=new Uint32Array(N), depth=new Float32Array(N), from=new Int16Array(H), to=new Int16Array(H);
    const [LIT,LINES,SOFT,PX,PZ]=Array.from({length:5},()=>new Float64Array(N)), UX=new Float64Array(W), UZ=new Float64Array(W); // light, grid, body shade, floor position
    // one 32-bit write per pixel. Light and grid never push a channel past 255, so nothing needs clamping
    const ink=(l,g)=>-16777216|(44.5+l+g)<<16|(31.5+.86*l+.9*g)<<8|(19.5+.62*l+.65*g), SKY=ink(0,0);
    let seen='';

    /** feet: per foot, five soft discs [x, z, sharpness, strength]. A foot whose discs all miss a pixel is skipped whole. */
    function shade(out,feet){
      const flat=Float64Array.from(feet.flat(2)), hull=feet.map(f=>[f[2][0],f[2][1],max(...f.map(s=>Math.hypot(s[0]-f[2][0],s[1]-f[2][1])+sqrt(7/s[2])))**2*1.0001]);
      const [[ax,az,ar],[bx,bz,br]]=hull, w=W, h=H;
      for(let j=0;j<h;j++) for(let k=j*w+from[j],end=j*w+to[j];k<end;k++){
        let l=LIT[k], g=LINES[k], dark=SOFT[k];
        if(dark>0){
          const x=PX[k], z=PZ[k];
          // discs 0–20 are the left foot, 20–40 the right; the run covers whichever feet reach this pixel
          const lo=(x-ax)**2+(z-az)**2<ar?0:20, hi=(x-bx)**2+(z-bz)**2<br?40:20;
          for(let n=lo;n<hi;n+=4){
            const q=((x-flat[n])**2+(z-flat[n+1])**2)*flat[n+2];
            if(q<7) dark+=flat[n+3]*Math.exp(-q);
          }
          const factor=Math.exp(-dark);
          l=(l+34)*factor-34; g*=factor;
        }
        out[k]=ink(l,g);
      }
    }

    return (eye,back,right,up,travelled,focal) => {
      const e0=eye[0], e2=eye[2], r0=right[0], r2=right[2], b0=back[0], b2=back[2], id=[...eye,...back,...right,travelled].join(), cols=W, rows=H, midX=W/2-.5, midY=H/2-.5;
      if(id!==seen) for(let i=0;i<cols;i++){ const u=(i-midX)/focal; UX[i]=u*r0; UZ[i]=u*r2; }
      if(id!==seen) for(let j=0;j<rows;j++){
        const v=(midY-j)/focal, d=-eye[1]/(v*up[1]-back[1]), w=d/focal, row=j*cols;
        from[j]=to[j]=0;
        if(!(d>0&&d<35)){ depth.fill(Infinity,row,row+cols); words.fill(SKY,row,row+cols); continue; }
        depth.fill(d,row,row+cols);
        const vx=v*up[0], vz=v*up[2], wide=w*(1+d*.48), fine=4*wide;
        for(let i=0;i<cols;i++){
          const x=e0+d*(UX[i]+vx-b0), z=e2+d*(UZ[i]+vz-b2), r=x*x+(z-travelled)**2;
          const fade=1/(1+.17*r), l=fade*47, x4=4*x, z4=4*z, ax=abs(x4-floor(x4+.5)), az=abs(z4-floor(z4+.5));
          // every metre line is also a quarter-metre line, so away from the thin lines there is nothing bold to look for
          let g=0;
          if(ax<fine||az<fine) g=fade*(22*(1-(ax<az?ax:az)/fine)+15*max(0,1-min(abs(x-floor(x+.5)),abs(z-floor(z+.5)))/wide));
          if(r<1.6){
            const k=row+i; if(!to[j]) from[j]=i; to[j]=i+1;
            LIT[k]=l; LINES[k]=g; SOFT[k]=.55*Math.exp(-5*r); PX[k]=x; PZ[k]=z;
          } else words[row+i]=ink(l,g);
        }
      }
      seen=id;
      return { words, depth, shade };
    };
  };
  const floorPlates = {}, floorPlateAt = K => floorPlates[K] ||= makeFloorPlate(K); // one per picture size

  // Whole powers by multiplication: Math.pow was the single largest cost of a frame. Below the callers' cut-offs the
  // highlight is under a thousandth of one colour step.
  const pow18 = x => { const a=x*x, b=a*a, c=b*b; return c*c*a; };
  const pow28 = x => { const a=x*x, b=a*a, c=b*b; return c*c*c*b; };

  /** The renderer arms C and D share: ray-cast floor, soft contact shadows and an ellipsoid body. */
  function createRaycaster(ctx, K = 1) {
    const {sin,cos,PI,sqrt,max,min,hypot} = Math;
    const add=(a,b)=>a.map((v,i)=>v+b[i]), mul=(a,s)=>a.map(v=>v*s),
          sub=(a,b)=>add(a,mul(b,-1)), unit=a=>mul(a,1/hypot(...a)),
          cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a],
          mix=(a,b,t)=>add(a,mul(sub(b,a),t));
    const W=640*K, SH=400*K, CX=W/2, CY=SH/2, HX=CX-.5, HY=CY-.5, floorPlate=floorPlateAt(K), depth=new Float32Array(W*SH), imgData=ctx.createImageData(W,SH), pixels=imgData.data;
    const words=new Uint32Array(pixels.buffer);
    const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
    let az=90*PI/180, el=8*PI/180, dist=4.2;
    function setCamera(azimDeg, elevDeg, distance){ az=azimDeg*PI/180; el=elevDeg*PI/180; dist=distance; }
    function draw(p, travelled) {
      const target=[0,.9,travelled],
            back=[sin(az)*cos(el),sin(el),cos(az)*cos(el)],
            right=[cos(az),0,-sin(az)], up=cross(back,right), eye=add(target,mul(back,dist));
      const focal=720*K, X=[1,0,0], Y=[0,1,0], Z=[0,0,1];
      const key=-.5*back[0]+.74*back[1]+.45*back[2];
      const feet=['l','r'].map(k=>{
        const heel=add(p[k+'Ankle'],[0,-.082,0]), toe=add(p[k+'Toe'],[0,-.016,0]);
        return [0,1,2,3,4].map(i=>{
          const [x,y,z]=mix(heel,toe,i/4), gap=max(0,y);
          return [x,z,1/(.0055+.075*gap),.78*Math.exp(-19*gap)];
        });
      });
      const floor=floorPlate(eye,back,right,up,travelled,focal);
      words.set(floor.words); depth.set(floor.depth); floor.shade(words,feet);
      function oval(c,a,b,h,color,frame=[X,Y,Z]){
        const delta=sub(c,eye), z=dot(delta,back)*-1, r=max(a,b,h);
        if(z+r<.01)return;
        const cx=CX+focal*dot(delta,right)/z, cy=CY-focal*dot(delta,up)/z,
              rad=Math.ceil((focal+max(Math.abs(cx-CX),Math.abs(cy-CY)))*r/max(.001,z-r));
        const axes=frame.map((v,i)=>mul(v,1/[a,b,h][i]));
        const local=v=>axes.map(ax=>dot(ax,v));
        const O=local(mul(delta,-1)), D=local(mul(back,-1)), U=local(mul(right,1/focal)), V=local(mul(up,1/focal));
        const C=dot(O,O)-1;
        const [O0,O1,O2]=O, [D0,D1,D2]=D, [U0,U1,U2]=U, [V0,V1,V2]=V, [[a0,a1,a2],[a3,a4,a5],[a6,a7,a8]]=axes,
              [red,green,blue]=color, k0=back[0], k1=back[1], k2=back[2];
        const w=W, hx=HX, hy=HY, x0=max(0,Math.floor(cx-rad)), x1=min(w,cx+rad);
        const span=rowSpan(O0,O1,O2,U0,U1,U2,C);
        for(let j=max(0,Math.floor(cy-rad));j<min(SH,cy+rad);j++){
          const v=hy-j;
          if(!span(D0+V0*v,D1+V1*v,D2+V2*v)) continue;
          const i1=min(x1,span.hi+hx+1);
          for(let i=max(x0,Math.floor(span.lo+hx-1));i<i1;i++){
            const u=i-hx, k=j*w+i;
            const x=D0+U0*u+V0*v, y=D1+U1*u+V1*v, zr=D2+U2*u+V2*v;
            const A=x*x+y*y+zr*zr, B=x*O0+y*O1+zr*O2, disc=B*B-A*C;
            if(disc<0)continue;
            const d=(-B-sqrt(disc))/A;
            if(d<=0||d>=depth[k])continue;
            depth[k]=d;
            const q=O0+d*x, s=O1+d*y, m=O2+d*zr;
            const nx=q*a0+s*a3+m*a6, ny=q*a1+s*a4+m*a7, nz=q*a2+s*a5+m*a8,
                  inv=1/sqrt(nx*nx+ny*ny+nz*nz), light=(-.5*nx+.74*ny+.45*nz)*inv,
                  facing=max(0,(nx*k0+ny*k1+nz*k2)*inv),
                  rim=1-facing, edge=rim*rim*rim, shine=2*light*facing-key, highlight=shine>.4?68*pow18(shine):0,
                  l=.40+.12*ny*inv+.62*max(0,light), o=k*4;
            pixels[o]=red*l+highlight+25*edge;
            pixels[o+1]=green*(l+.04)+highlight+47*edge;
            pixels[o+2]=blue*(l+.09)+highlight+65*edge;
          }
        }
      }
      const white=[231,231,222], dark=[29,39,49], steel=[61,77,88], orange=[255,92,19];
      function limb(a,b,r,color,length=.55,at=.5){
        const y=unit(sub(b,a)), z=unit(cross(X,y));
        oval(mix(a,b,at),r,hypot(...sub(b,a))*length,r*1.08,color,[cross(y,z),y,z]);
      }
      const {pelvis:P,chest:Q,head:H}=p;
      function frame(l,r){ const x=unit(sub(r,l)); return [x,Y,cross(x,Y)]; }
      const hips=frame(p.lHip,p.rHip), shoulders=frame(p.lShoulder,p.rShoulder);
      limb(P,Q,.107,dark);
      oval(P,.164,.115,.116,white,hips);
      oval(mix(P,Q,.21),.135,.04,.108,orange,hips);
      oval(mix(P,Q,.75),.174,.208,.119,white,shoulders);
      oval(Q,.205,.12,.13,white,shoulders);
      oval(add(Q,mul(shoulders[2],.129)),.044,.044,.01,dark,shoulders);
      oval(add(Q,mul(shoulders[2],.138)),.03,.03,.006,orange,shoulders);
      limb(Q,H,.065,dark);
      oval(H,.114,.14,.122,white);
      oval(add(H,[0,.003,.053]),.111,.081,.097,[8,18,26]);
      for(const s of [-1,1]){
        oval(add(H,[s*.043,.008,.14]),.012,.021,.008,[55,244,255]);
        oval(add(H,[s*.109,0,-.008]),.018,.05,.05,orange);
        const k=s<0?'l':'r', [h,b,a,f,u,e,m]=['Hip','Knee','Ankle','Toe','Shoulder','Elbow','Hand'].map(j=>p[k+j]);
        oval(h,.08,.081,.08,dark); limb(h,b,.073,steel); limb(h,b,.092,white,.46,.45);
        oval(b,.072,.073,.073,dark); oval(add(b,[s*.066,0,0]),.012,.038,.038,orange);
        limb(b,a,.05,steel); limb(b,a,.069,white,.45,.44); oval(a,.052,.052,.052,dark);
        const dir=unit(sub(f,a)), orth=cross(dir,X),
              forward=unit(add(mul(dir,.185),mul(orth,.066))), vertical=cross(forward,X),
              shoe=[X,vertical,forward];
        oval(mix(a,f,.46),.063,.043,.115,white,[X,orth,dir]);
        oval(add(a,mul(vertical,-.037)),.057,.045,.062,steel,shoe);
        oval(add(f,mul(forward,-.09)),.066,.016,.118,dark,shoe);
        oval(add(f,mul(forward,-.044)),.062,.016,.07,steel,shoe);
        oval(u,.079,.082,.081,orange); limb(u,e,.045,dark); limb(u,e,.06,white,.402,.54);
        oval(e,.052,.052,.052,dark); limb(e,m,.04,steel); limb(e,m,.055,white,.414,.45);
        limb(e,m,.046,dark,.255,1.07); oval(add(m,[-s*.033,0,.031]),.022,.038,.021,steel);
      }
      ctx.putImageData(imgData,0,0);
    }
    return { setCamera, draw };
  }

  // =========================================================================
  // ARM C R2 — Exact verified pose & scalar raycaster from arm_c_r2.html
  // =========================================================================
  function createArmC(canvas, K = 1) {
    const ctx = canvas.getContext('2d');
    const {sin,cos,PI,sqrt,max,min,hypot} = Math, speed = .71;
    const add=(a,b)=>a.map((v,i)=>v+b[i]), mul=(a,s)=>a.map(v=>v*s),
          sub=(a,b)=>add(a,mul(b,-1)), unit=a=>mul(a,1/hypot(...a)),
          cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a],
          mix=(a,b,t)=>add(a,mul(sub(b,a),t));
    function travel(u){
      if(u<=0)return 0; if(u>=1)return 1; if(u>.5)return 1-travel(1-u);
      const bounded=(16/3)*(u**3-2*max(0,u-.25)**3);
      return .32*bounded+.68*u**3*(10-15*u+6*u*u);
    }
    function lift(x,width){ return max(0,cos(PI*.5*min(1,Math.abs(x)/width)))**3; }
    function getPose(t) {
      const w=PI*t, bob=.025*cos(2*w+.675), z=speed*t-.15*sin(2*w+.675)/(2*PI),
            x=-.038*cos(w), pelvis=[x,1.013+bob,z],
            chest=[.72*x,pelvis[1]+.445,z+.04], head=[.42*x,chest[1]+.28,z+.063],
            p={pelvis,chest,head};
      for(const s of [-1,1]){
        const k=s<0?'l':'r', q=t-(s<0?1:0), d=q-2*Math.floor((q+1)/2),
              yaw=.10*sin(w), turn=-.135*sin(w-.12);
        const H=p[k+'Hip']=add(pelvis,[s*.103*cos(yaw),0,s*.103*sin(yaw)]);
        const ty=.016+.136*lift(d-.057,.725), ay=.082+.156*lift(d+.107,.753),
              tz=speed*(t-d-1+2*travel(.5+(d-.014)/1.02))+.150,
              T=p[k+'Toe']=[s*.084,ty,tz],
              A=p[k+'Ankle']=[T[0],ay,tz-sqrt(.185**2+.066**2-(ay-ty)**2)];
        const axis=sub(A,H), pole=unit(cross(axis,[1,0,0]));
        p[k+'Knee']=add(mix(H,A,.5),mul(pole,sqrt(max(0,.481**2-(hypot(...axis)/2)**2))));
        const S=p[k+'Shoulder']=add(chest,[s*.207*cos(turn),.026,s*.207*sin(turn)]);
        const angle=-.19-s*.31*sin(w-.16), fore=angle+.42-s*.18*sin(w-.25);
        const E=p[k+'Elbow']=add(S,[s*.03,-.30*cos(angle),.30*sin(angle)]);
        p[k+'Hand']=add(E,[-s*.014,-.297*cos(fore),.297*sin(fore)]);
      }
      return p;
    }
    const {setCamera, draw} = createRaycaster(ctx, K), renderAt = t => draw(getPose(t), speed*t);
    return { getPose, setCamera, renderAt };
  }

  // =========================================================================
  // ARM D — Exact verified 13-segment Newton-Euler ZMP ODE & raycaster from
  // demos/walkers/arm_d_newtonian.html (exact pixel parity!)
  // =========================================================================
  function createArmD(canvas, K = 1) {
    const ctx = canvas.getContext('2d');
    const {sin,cos,PI,sqrt,max,min,hypot} = Math, speed = .71;
    const add=(a,b)=>a.map((v,i)=>v+b[i]), mul=(a,s)=>a.map(v=>v*s),
          sub=(a,b)=>add(a,mul(b,-1)), unit=a=>mul(a,1/hypot(...a)),
          cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a],
          mix=(a,b,t)=>add(a,mul(sub(b,a),t));
    function travel(u){
      if(u<=0)return 0; if(u>=1)return 1; if(u>.5)return 1-travel(1-u);
      const bounded=(16/3)*(u**3-2*max(0,u-.25)**3);
      return .32*bounded+.68*u**3*(10-15*u+6*u*u);
    }
    function lift(x,width){ return max(0,cos(PI*.5*min(1,Math.abs(x)/width)))**3; }
    function articulate(t,x,z){
      const w=PI*t, bob=.032*cos(2*w+.30)-.0026*sin(4*w), pelvis=[x,.998+bob,z],
            chest=[.72*x,pelvis[1]+.445,z+.04], head=[.42*x,chest[1]+.28,z+.063],
            p={pelvis,chest,head};
      for(const s of [-1,1]){
        const k=s<0?'l':'r', q=t-(s<0?1:0), d=q-2*Math.floor((q+1)/2),
              yaw=.10*sin(w), turn=-.135*sin(w-.12);
        const H=p[k+'Hip']=add(pelvis,[s*.103*cos(yaw),0,s*.103*sin(yaw)]);
        const ty=.016+.136*lift(d-.057,.725), ay=.082+.156*lift(d+.107,.753),
              tz=speed*(t-d-1+2*travel(.5+d/.94))+.150,
              T=p[k+'Toe']=[s*.084,ty,tz],
              A=p[k+'Ankle']=[T[0],ay,tz-sqrt(.185**2+.066**2-(ay-ty)**2)];
        const axis=sub(A,H), pole=unit(cross(axis,[1,0,0]));
        p[k+'Knee']=add(mix(H,A,.5),mul(pole,sqrt(max(0,.481**2-(hypot(...axis)/2)**2))));
        const S=p[k+'Shoulder']=add(chest,[s*.207*cos(turn),.026,s*.207*sin(turn)]);
        const angle=-.19-s*.31*sin(w-.16), fore=angle+.42-s*.18*sin(w-.25);
        const E=p[k+'Elbow']=add(S,[s*.03,-.30*cos(angle),.30*sin(angle)]);
        p[k+'Hand']=add(E,[-s*.014,-.297*cos(fore),.297*sin(fore)]);
      }
      return p;
    }
    const segments=[['head','head',.5,.081],['pelvis','chest',.55,.355],['pelvis','pelvis',.5,.142]];
    for(const k of ['l','r']){
      segments.push([k+'Hip',k+'Knee',.433,.100],[k+'Knee',k+'Ankle',.433,.0465],
        [k+'Ankle',k+'Toe',.5,.0145],[k+'Shoulder',k+'Elbow',.436,.028],[k+'Elbow',k+'Hand',.682,.022]);
    }
    const mass=segments.reduce((m,s)=>m+s[3],0);
    function body(t,x,z){
      const pose=articulate(t,x,z);
      const points=segments.map(([a,b,u])=>mix(pose[a],pose[b],u));
      const com=points.reduce((c,r,j)=>add(c,mul(r,segments[j][3]/mass)),[0,0,0]);
      return {points,com};
    }
    function pressure(t){
      const step=Math.floor(t), phase=t-step, side=step%2?1:-1;
      const roll=u=>-.06+.22*travel(.5+u/.76);
      const load=travel((phase-.395)/.16);
      return [side*.058*(1-2*load),speed*step+(1-load)*roll(phase)+load*(speed+roll(phase-1))];
    }
    function periodicSolve(diag,rhs){
      const n=diag.length, upper=[], base=[], weight=[];
      upper[0]=base[0]=0; weight[0]=1;
      for(let i=1;i<n;i++){
        upper[i]=1/(diag[i]-upper[i-1]);
        base[i]=(rhs[i]+base[i-1])*upper[i];
        weight[i]=(weight[i-1]+(i===n-1?1:0))*upper[i];
      }
      for(let i=n-2;i>0;i--){
        base[i]+=upper[i]*base[i+1];
        weight[i]+=upper[i]*weight[i+1];
      }
      const first=(rhs[0]+base[1]+base[n-1])/(diag[0]-weight[1]-weight[n-1]);
      return base.map((b,i)=>b+weight[i]*first);
    }
    const period=2, count=400, dt=period/count;
    const accel=(a,b,d)=>mul(add(sub(a,b),sub(d,b)),1/(dt*dt));
    function solveGait(){
      const x=Array(count).fill(0), z=Array(count).fill(0);
      for(let pass=0;pass<4;pass++){
        const states=x.map((v,i)=>{
          const t=i*dt, state=body(t,v,speed*t+z[i]);
          for(const p of [...state.points,state.com])p[2]-=speed*t;
          return state;
        });
        const diag=[],rx=[],rz=[];
        states.forEach(({points,com:c},i)=>{
          const prev=states[(i+count-1)%count], next=states[(i+1)%count];
          const a=accel(prev.com,c,next.com);
          let torque=[0,0,0];
          points.forEach((p,j)=>{
            const aj=accel(prev.points[j],p,next.points[j]);
            torque=add(torque,mul(cross(sub(p,c),sub(aj,a)),segments[j][3]/mass));
          });
          const [px,pz]=pressure(i*dt), fy=9.81+a[1], scale=dt*dt/c[1];
          diag.push(2+scale*fy);
          rx.push(scale*(c[1]*a[0]-fy*(c[0]-px)+torque[2]));
          rz.push(scale*(c[1]*a[2]-fy*(c[2]+speed*i*dt-pz)-torque[0]));
        });
        const dx=periodicSolve(diag,rx), dz=periodicSolve(diag,rz);
        const comGain=.77;
        for(let i=0;i<count;i++){ x[i]+=dx[i]/comGain; z[i]+=dz[i]/comGain; }
      }
      return [x,z];
    }
    function spline(values){
      const at=i=>values[(i+count)%count];
      const rhs=values.map((v,i)=>2*v-at(i-1)-at(i+1));
      const m=periodicSolve(values.map(()=>-4),rhs);
      return t=>{
        const u=t/dt, k=Math.floor(u), i=(k%count+count)%count, j=(i+1)%count;
        const b=u-k, a=1-b;
        return a*values[i]+b*values[j]+(a*a*a-a)*m[i]+(b*b*b-b)*m[j];
      };
    }
    const [sway,advance]=solveGait().map(spline);
    const getPose=t=>articulate(t,sway(t),speed*t+advance(t));

    const {setCamera, draw} = createRaycaster(ctx, K), renderAt = t => draw(getPose(t), speed*t);
    return { getPose, setCamera, renderAt };
  }

  // =========================================================================
  // LIVE 13-SEGMENT MULTIBODY NEWTONIAN ZMP & SKY-HOOK AUDIT ENGINE (Matches verify/measure_walkers.py!)
  // =========================================================================
  const NEWTON_SEGS = [
    ['head','head',.500,.0810], ['pelvis','chest',.550,.3550], ['pelvis','pelvis',.500,.1420],
    ['lHip','lKnee',.433,.1000], ['rHip','rKnee',.433,.1000],
    ['lKnee','lAnkle',.433,.0465], ['rKnee','rAnkle',.433,.0465],
    ['lAnkle','lToe',.500,.0145], ['rAnkle','rToe',.500,.0145],
    ['lShoulder','lElbow',.436,.0280], ['rShoulder','rElbow',.436,.0280],
    ['lElbow','lHand',.682,.0220], ['rElbow','rHand',.682,.0220]
  ];
  const TOTAL_MASS = NEWTON_SEGS.reduce((s, r) => s + r[3], 0);
  const SEG_W = NEWTON_SEGS.map(r => r[3] / TOTAL_MASS);

  function footSupportBox(pose, side) {
    const a = pose[side + 'Ankle'], t = pose[side + 'Toe'];
    const heelG = a[1] <= 0.105, toeG = t[1] <= 0.030;
    const grounded = heelG || toeG;
    let zLo = Math.min(a[2] - 0.055, t[2] - 0.020);
    let zHi = Math.max(t[2] + 0.035, a[2] + 0.040);
    if (heelG && !toeG) zHi = a[2] + 0.060;
    else if (toeG && !heelG) zLo = t[2] - 0.070;
    const xc = 0.5 * (a[0] + t[0]);
    return { grounded, box: [xc - 0.066, xc + 0.066, zLo, zHi] };
  }

  function closestPointOnConvexBoxes(px, pz, boxes) {
    if (!boxes.length) return [1.0, px, pz];
    if (boxes.length === 1) {
      const [x0, x1, z0, z1] = boxes[0];
      const cx = Math.min(Math.max(px, x0), x1), cz = Math.min(Math.max(pz, z0), z1);
      return [Math.hypot(px - cx, pz - cz), cx, cz];
    }
    const pts = [];
    for (const [x0, x1, z0, z1] of boxes) pts.push([x0,z0],[x1,z0],[x1,z1],[x0,z1]);
    pts.sort((a, b) => a[0] !== b[0] ? a[0] - b[0] : a[1] - b[1]);
    const cross2 = (o, a, b) => (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0]);
    const lo = [], hi = [];
    for (const p of pts) { while (lo.length >= 2 && cross2(lo[lo.length-2], lo[lo.length-1], p) <= 0) lo.pop(); lo.push(p); }
    for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; while (hi.length >= 2 && cross2(hi[hi.length-2], hi[hi.length-1], p) <= 0) hi.pop(); hi.push(p); }
    const hull = lo.slice(0, -1).concat(hi.slice(0, -1));
    let inside = true, bestD = 1e9, bx = px, bz = pz;
    for (let i = 0; i < hull.length; i++) {
      const [ax, az] = hull[i], [cx, cz] = hull[(i + 1) % hull.length];
      if ((cx - ax)*(pz - az) - (cz - az)*(px - ax) < -1e-12) inside = false;
      const vx = cx - ax, vz = cz - az, l2 = vx*vx + vz*vz;
      const u = Math.max(0, Math.min(1, ((px - ax)*vx + (pz - az)*vz) / Math.max(1e-12, l2)));
      const qx = ax + u*vx, qz = az + u*vz, d = Math.hypot(px - qx, pz - qz);
      if (d < bestD) { bestD = d; bx = qx; bz = qz; }
    }
    return inside ? [0.0, px, pz] : [bestD, bx, bz];
  }

  function computeNewtonianCycle(eng, N = 48) {
    const dt = 2.0 / N;
    const poses = [];
    for (let i = 0; i <= N; i++) poses.push(eng.getPose((2.0 * i) / N));
    const segs = poses.map(p => NEWTON_SEGS.map(([a, b, f]) => [
      p[a][0] + (p[b][0] - p[a][0]) * f,
      p[a][1] + (p[b][1] - p[a][1]) * f,
      p[a][2] + (p[b][2] - p[a][2]) * f
    ]));
    const segDz = segs[N].map((s, j) => s[2] - segs[0][j][2]);
    const segAt = (idx, j) => {
      const w = Math.floor(idx / N), m = ((idx % N) + N) % N;
      const s = segs[m][j];
      return [s[0], s[1], s[2] + w * segDz[j]];
    };
    const zmpCm = [], skyArr = [], ys = [], vzs = [], ground = [];
    for (let i = 0; i < N; i++) {
      const c = [0, 0, 0], ac = [0, 0, 0], sa = [];
      for (let j = 0; j < NEWTON_SEGS.length; j++) {
        const sm = segAt(i - 1, j), s0 = segAt(i, j), sp = segAt(i + 1, j);
        const aj = [(sp[0]-2*s0[0]+sm[0])/(dt*dt), (sp[1]-2*s0[1]+sm[1])/(dt*dt), (sp[2]-2*s0[2]+sm[2])/(dt*dt)];
        sa.push([s0, aj]);
        const wt = SEG_W[j];
        c[0] += wt*s0[0]; c[1] += wt*s0[1]; c[2] += wt*s0[2];
        ac[0] += wt*aj[0]; ac[1] += wt*aj[1]; ac[2] += wt*aj[2];
      }
      const dL = [0, 0, 0];
      for (let j = 0; j < NEWTON_SEGS.length; j++) {
        const [s0, aj] = sa[j], wt = SEG_W[j];
        const rx = s0[0]-c[0], ry = s0[1]-c[1], rz = s0[2]-c[2];
        const ax = aj[0]-ac[0], ay = aj[1]-ac[1], az = aj[2]-ac[2];
        dL[0] += wt*(ry*az - rz*ay);
        dL[1] += wt*(rz*ax - rx*az);
        dL[2] += wt*(rx*ay - ry*ax);
      }
      const fy = 9.81 + ac[1];
      const xZmp = c[0] - (c[1]*ac[0] + dL[2]) / Math.max(1e-6, fy);
      const zZmp = c[2] - (c[1]*ac[2] - dL[0]) / Math.max(1e-6, fy);
      const lg = footSupportBox(poses[i], 'l'), rg = footSupportBox(poses[i], 'r');
      const boxes = [];
      if (lg.grounded) boxes.push(lg.box);
      if (rg.grounded) boxes.push(rg.box);
      const [distOut, xCop, zCop] = closestPointOnConvexBoxes(xZmp, zZmp, boxes);
      let axP = (fy*(c[0]-xCop) - dL[2]) / Math.max(1e-6, c[1]);
      let azP = (fy*(c[2]-zCop) + dL[0]) / Math.max(1e-6, c[1]);
      const hn = Math.hypot(axP, azP), mh = 0.60 * Math.max(0, fy);
      if (hn > mh && hn > 1e-9) { axP *= mh/hn; azP *= mh/hn; }
      zmpCm.push(distOut * 100.0);
      skyArr.push(Math.hypot(ac[0] - axP, ac[2] - azP));
      // World-space points behind the two scalars, so views can draw what the numbers measure.
      ground.push({ com: c, zmp: [xZmp, zZmp], cop: [xCop, zCop], push: [ac[0] - axP, ac[2] - azP], boxes });

      const t = (2.0 * i) / N;
      const pM = eng.getPose(t - 0.004), pP = eng.getPose(t + 0.004);
      ys.push(poses[i].pelvis[1]);
      vzs.push((pP.pelvis[2] - pM.pelvis[2]) / 0.008);
    }
    zmpCm.push(zmpCm[0]); skyArr.push(skyArr[0]); ys.push(ys[0]); vzs.push(vzs[0]);
    return {
      N, zmpCm, skyArr, ys, vzs, ground, strideZ: poses[N].pelvis[2] - poses[0].pelvis[2],
      maxZmpCm: Math.max(...zmpCm),
      maxSky: Math.max(...skyArr)
    };
  }

  function sampleCycle(arr, t) {
    const N = arr.length - 1;
    const u = ((((t % 2.0) + 2.0) % 2.0) / 2.0) * N;
    const i = Math.floor(u) % N, frac = u - Math.floor(u);
    return arr[i] + (arr[i + 1] - arr[i]) * frac;
  }

  return { createArmA, createArmB, createArmC, createArmD, computeNewtonianCycle, sampleCycle, NEWTON_SEGS, SEG_W };
})();
