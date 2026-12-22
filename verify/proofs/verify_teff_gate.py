import json
from pathlib import Path
import numpy as np
import sympy as sp

tol, checks, worst = 8e-13, 0, 0.
rng = np.random.default_rng(731)
norm = np.linalg.norm
eye = np.eye
dot = np.vdot

def check(ok):
    global checks
    if not ok:
        raise AssertionError(checks + 1)
    checks += 1

def eq(x, y=0.):
    global worst
    z = float(norm(np.asarray(x)-y)/max(1., norm(x), norm(y)))
    check(z < tol)
    worst = max(worst, z)

def le(x, y):
    check(x <= y + tol*max(1., abs(x), abs(y)))

def algebra():
    a,b,c,h,l,p,q,t,u,v,w,x,y,z = sp.symbols('a b c h l p q t u v w x y z')
    f = lambda t: (1-t)/(1+t)
    for e in [
        (x-y)**2-y*y-x*x+2*x*y,
        x*x-(x-b*y)**2-(2*b*x*y-b*b*y*y),
        1-(1-b)**2-b*(2-b),
        b/(2-b)*b*(2-b)-b*b,
        (1-c)**2-t*(1-c*c)-(1-c)*(1+t)*(f(t)-c),
        f(t)-(1-2*t/(1+t)), f(f(t))-t,
        (f(t)-f(u))*(1+t)*(1+u)-2*(u-t),
        (1-(1-b)**2)*b/(2-b)-b*b,
        l/(2-l)-l*l/(b*(2-b))-l*(b-l)*(2-b-l)/(b*(2-b)*(2-l)),
        (1-u/2)*(1+u)-1-u*(1-u)/2,
        (1+t)/2*(1+f(t))-1,
        2*w/(1+w)*(h*x+h*w*x)-2*h*w*x,
        sp.cos(a)-sp.cos(a+2*b)-2*sp.sin(a+b)*sp.sin(b),
        (1-p)*f(t)-p-sp.Rational(1,2)-(1-4*p-3*t)/(2*(1+t)),
        (1-p)*f((1-4*p)/3)-p-sp.Rational(1,2),
        (x-y-z)**2-(y+z)**2-(x*x-2*x*y-2*x*z),
        (x+u)*(y+v)-x*y-u*(y+v)-x*v,
        (b+u)*(v+y)*(x+z)-b*y*x-u*v*x-u*y*x-b*v*x-(b+u)*(v+y)*z,
        (x+u)*(y+v)-x*y-u*y-(x+u)*v,
        (x*y-z)**2-(x*y)**2+2*x*y*z-z*z,
        (1-x*x/2)**2+x*x*(1-x*x/4)-1,
        (1-b*x*x)**2+b*b*x*x*(1-x*x)-(1-b*(2-b)*x*x),
        p+(1-p)*b*(2-b)-1+(1-p)*(1-b)**2,
        (x+y)**2-x*x-y*y-2*x*y,
        (1-x*x)*(1-y*y)-(1-x*x-y*y+x*x*y*y),
        2*p*(p-q)-(p*p-q*q+(p-q)**2),
        1-b*x*x-b*y*y+b*b*z*v-(1-b*(x*x+y*y)+b*b*z*v),
        1-(1-l)*(1-b)-b-l*(1-b),
        (x-u)*(1-b)-(x*(1-b)-u*(1-b)),
        (1-p)*a+p-(a+p*(1-a))
    ]:
        check(sp.simplify(sp.expand_trig(e)) == 0)

def unit(K):
    return K/norm(K, axis=1)[:, None]

def run(D,K,B):
    X = D/norm(D)
    Y = X.copy()
    Q = eye(K.shape[1])
    s = a = loss = 0.
    for k,b in zip(K,B):
        loss += (1-loss)*b*(2-b)
        v = Y@k
        s += b*(2-b)*dot(v,v)
        a += b*dot(X@k,v)
        Y -= b*np.outer(v,k)
        Q = Q@(eye(len(k))-b*np.outer(k,k))
    x = norm(X@K.T, axis=0)
    T,L,P = sum(B/(2-B)*x*x), sum(B*x), np.prod(abs(1-B))
    c = dot(X,Y)
    E = norm(X-Y)
    eq(Y,X@Q)
    eq(norm(K,axis=1),np.ones(len(B)))
    eq(x*x,np.sum((X@K.T)**2,axis=0))
    eq(s,1-dot(Y,Y))
    eq(a,1-c)
    eq(c,np.trace(X.T@X@Q))
    eq(E*E-dot(Y,Y),1-2*c)
    le(a*a,T*s)
    le(s,1-c*c)
    le((1-T)/(1+T),c)
    le(E,min(2,L))
    eq(loss,1-P*P)
    le(E*E,loss*T)
    le(abs(c),norm(Y))
    if L < .5 or T < 1/3 or loss*T < .25:
        le(.5,c)
    if max(B) <= 1:
        le(T,L/(2-L) if L < 1 else L)
        if P >= .5:
            le(P,c)
        if P > 0:
            h = max(B)
            le(a,min(L*L/h,(2-h)*T)+(1-h)/P-1)
        if len(B) == 2 and B[0] == B[1] < 1:
            b = B[0]
            u = T*(2-b)/b
            v = ((L/b)**2-u)/2
            eq(v,x[0]*x[1])
            z = abs(K[0]@K[1])
            g = dot(X@K[0],X@K[1])*(1 if K[0]@K[1]>=0 else -1)
            eq(c,1-b*u+b*b*z*g)
            le(u-1+z*z,2*z*g)
            le(v*(v-np.sqrt(max(0,1-u+v*v))),z*g)
    return T,L,P,c,Q

def plane(t,N):
    delta = np.pi/(2*N)
    mid = (2*np.arange(N)+1)*delta
    K = np.column_stack((np.sin(mid),-np.cos(mid)))
    w = t*np.sin(delta)/np.sin(mid)
    B = np.minimum(1.,2*w/(1+w))
    T,L,P,c,Q = run(eye(2)[:1],K,B)
    le(T,t)
    eq(sum(w*K[:,0]**2),t)
    le(abs(c-(1-t)/(1+t)),sum((w-1).clip(0)*K[:,0]))
    return K,B

def blocks(p,t,N):
    # One head direction and j equal tail singular values.
    j = int(p/(1-p))+1
    D = np.diag([np.sqrt(1-p)]+[np.sqrt(p/j)]*j)
    D = np.pad(D,((0,0),(0,j)))
    K = [eye(2*j+1)[0]] if t else []
    B = [2*t/(1+t)] if t else []
    for i in range(j):
        for theta in np.arange(1,N+1)*np.pi/N:
            k = np.zeros(2*j+1)
            k[i+1],k[i+j+1] = np.sin(theta),-np.cos(theta)
            K.append(k)
            B.append(1.)
    K,B = np.array(K),np.array(B)
    eq(run(D[:1],K,B)[0],t)
    c = run(D,K,B)[3]
    eq(c,(1-p)*(1-t)/(1+t)-p*np.cos(np.pi/N)**N)
    return c

def drift(X,K,B,Q):
    n,d = K.shape
    m = len(X)
    G = rng.normal
    J = unit(K+.03*G(size=K.shape))
    C = np.clip(B+.04*G(size=n),.001,1.)
    V = G(size=(n,m))
    W = V+.05*G(size=V.shape)
    A = rng.uniform(.92,1,n)
    g = np.prod(A)
    S = G(size=X.shape)
    U = S.copy()
    F = S+X
    R = eye(d)
    H = S+X
    ek,eb,ev = [max(norm(J-K,axis=1)),max(abs(C-B)),max(norm(W-V,axis=1))]
    q = min(np.sqrt(2.),ek)
    h = q*np.sqrt(1-q*q/4)
    total = bound = 0.
    for k,b,j,e,v,w,a in zip(K,B,J,C,V,W,A):
        M,N = eye(d)-b*np.outer(k,k),eye(d)-e*np.outer(j,j)
        R = R@N
        delta = min(1.,eb+b*h)
        le(norm(M-N,2),delta)
        total += delta
        bound = a*(bound+norm(F)*delta)+eb*norm(v)+b*ek*norm(v)+min(1,b+eb)*ev
        U = a*U@M+b*np.outer(v,k)
        F = a*F@M+b*np.outer(v,k)
        H = a*H@N+e*np.outer(w,j)
    le(norm(Q-R,2),min(2,total))
    eq(F-U,g*X@Q)
    Z = H-F
    le(norm(Z),bound)
    le(norm(U+g*X-H),g*norm(X-X@Q)+bound)
    gap = norm(U+g*X-H)**2-norm(U-H)**2
    c = dot(X,X@Q)
    eq(gap,g*g*(1-2*c)-2*g*dot(X,Z))
    if abs(c-.5)*g > bound:
        le(gap*(c-.5),0.)

def examples():
    for r in (1,2,3):
        for t in (.01,1/3,1.,2.,9.):
            b = 2*t/(1+t)
            T,L,P,c,_ = run(eye(r),eye(r),np.full(r,b))
            eq(T,t)
            eq(c,(1-t)/(1+t))
            eq(L,b*np.sqrt(r))
            if r == 1:
                eq(T*(1-P*P),b*b)
        for n in (3,10,50):
            D = eye(r+1)[:r]
            K = eye(r+1)[list(range(r))+[r]*(n-r)]
            eq(run(D,K,np.full(n,.5))[3],.5)
    for n in (1,2,3,10,50):
        for d in range(1,5):
            for b in (1e-8,.5,1-1e-8,1.,2-1e-8):
                K = np.tile(eye(d)[0],(n,1))
                eq(run(eye(d)[:1],K,np.full(n,b))[3],(1-b)**n)
        for t in (.3,1.,2.,5.):
            plane(t,n)
    X = eye(2)[:1]
    K = np.array([[.4,np.sqrt(.84)],[.4,-np.sqrt(.84)]])
    T,L,P,c,_ = run(X,K,np.ones(2))
    check(T < 1/3 and L > .5 and T > .25 and P == 0)
    T,L,P,c,_ = run(np.ones((1,1)),np.ones((10,1)),np.full(10,.066))
    check(T > 1/3 and P > .5 and T*(1-P*P) > .25 and L > .5)
    T,L,P,c,_ = run(X,np.array([[.7,np.sqrt(.51)],[0,1]]),np.array([.9,.01]))
    check(T > 1/3 and L > .5 and P < .5 and T*(1-P*P) > .25 and L*L/.9+.01 < .5)
    x,y,b = .65,.1,.9
    K = np.array([[x,np.sqrt(1-x*x)],[y,-np.sqrt(1-y*y)]])
    T,L,P,c,_ = run(X,K,np.full(2,b))
    eq(c,1-b*(x*x+y*y)+b*b*x*y*(K[0]@K[1]))
    check(c > .5 and T > 1/3 and L > .5 and (1-P*P)*T > .25)
    check(min(L*L/b,(2-b)*T)+(1-b)/P-1 > .5)
    for j in (2,3,5):
        n = j**4
        K = np.tile([1/j,np.sqrt(1-1/j**2)],(n,1))
        u = run(X,K,np.ones(n))
        K[1::2,1] *= -1
        v = run(X,K,np.ones(n))
        eq(u[:3],v[:3])
        eq(u[3],1-1/j**2)
        eq(v[3],u[3]*(1-2/j**2)**(n-1))
        check(v[3] < .5 < u[3])
    for p in (.01,.16,.25,.36,.75):
        t = max(0,(1-4*p)/3)
        c = blocks(p,t,50)
        check((c > .5) == (p <= .25))
        if p <= .25:
            check(blocks(p,t+.05,100) < .5)
    D = np.diag(np.sqrt([.8,.2]))
    for b in (.625,.75):
        c = run(D,eye(2)[:1],np.array([b]))[3]
        eq(c,.8*(1-b)+.2)
    for scale in (1.,1000.):
        eq((.25+.01)*scale-.25*scale,.01*scale)
        eq((1-.25-.01)*scale-(1-.25)*scale,-.01*scale)
        eq(.75-.01*scale-.5,.25-.01*scale)
    for z in (-.25,0.,.25):
        eq((1-.75-z)**2-(.75+z)**2,-.5-2*z)

def stress():
    for i in range(320):
        d = 3+i%5
        r = 2+i%(d-1)
        n = (2,3,10,50)[i%4]
        U = np.linalg.qr(rng.normal(size=(d,r)))[0].T
        X = U*np.geomspace(1.,10.**(-(i%3)),r)[:,None]
        X /= norm(X)
        K = rng.normal(size=(n,d))
        if i%3 == 0:
            K = U[-1]+.025*K
        if i%3 == 1:
            K += 1.5*U[0]
        K = unit(K)
        B = rng.uniform(.001,1.,n)
        if i%4 == 0:
            B[0] = 1.
        if i%7 == 0:
            B *= .4/n
        T,L,P,c,Q = run(X,K,B)
        run(X,K,rng.uniform(.001,1.999,n))
        run(X,K[:2],np.full(2,rng.uniform(.05,.99)))
        h = 1+i%(r-1)
        p = norm(X[h:])**2
        t,l,_,a,_ = run(X[:h],K,B)
        eq(c,(1-p)*a+dot(X[h:],X[h:]@Q))
        le((1-p)*(1-t)/(1+t)-p,c)
        le(c,(1-p)*a+p)
        if 3*t <= 1-4*p:
            le(.5,c)
        drift(X,K,B,Q)

algebra()
examples()
stress()
pins = [
    ('tie','extremal','Aligned half step',1/3,0,.5),
    ('small','operating_point','Aligned tenth step',1/19,0,.9),
    ('zero','singularity','Unit projection',1,0,0.),
    ('tail','counterexample','Missed tail with 50 projections',0,.6,blocks(.36,0,50))
]
bundle = dict(
    schema_version='witness_bundle/v1',
    theorem=dict(id='teff',title='Energy-weighted excision',topology='scalar_manifold_2d',
                 slice_disclosure='Contractive gates, arbitrary horizon. Lower envelope, finite pins report actual c.'),
    integrity_seal=dict(verified=True,verifier_cmd='python3 verify_teff_gate.py',
                        tolerance=tol,max_identity_residual=worst,checks_passed=checks,bound_violations=0),
    axes=[dict(name='Sketch energy',symbol='t',domain=[0,2]),
          dict(name='Tail ratio',symbol='eta',domain=[0,1])],
    pinned_witnesses=[dict(id=i,kind=k,label=s,coords=dict(t=t,eta=e),
                           metrics=dict(c=float(c),lower=(1-e*e)*(1-t)/(1+t)-e*e))
                      for i,k,s,t,e,c in pins],
    phase_boundaries=[dict(id=i,label=l,formula=f) for i,l,f in [
        ('energy','Full energy','T = 1/3'),('linear','Linear','L = 1/2'),
        ('rho','Scaled energy','(1-rho^2)*T = 1/4'),
        ('tail','Sketch','3*t + 4*eta^2 = 1')]],
    cegar_off_slice=dict(hidden_axes=['rank','keys','gates','horizon','tail orientation'],
                         summary='Seed 731, 320 structured and random trials per part plus boundary probes. Tail rotation can flip a head-only verdict.'),
    thin_air_gap='Actual layer drift needs state and value scales. Floating point tests do not certify deployment rounding.')
Path('teff_gate_witness_bundle.json').write_text(json.dumps(bundle,indent=2,allow_nan=False)+'\n')
print(bundle['integrity_seal'])
