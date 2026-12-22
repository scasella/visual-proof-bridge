import numpy as np

if not __debug__:
    raise RuntimeError("Run without -O for assertion checks")
R = np.random.default_rng(451)
N, O, dot = np.linalg.norm, np.outer, np.vdot
tol = 1e-12
counts = np.zeros(3, int)

def eq(x, y):
    assert N(x-y) < tol, (x, y)

def le(x, y):
    assert x-y < tol, (x, y)

def upper(a, change):
    return a+change if a+change <= 1 else a-change

def local(S, g, a, b, k, v, A, B, K, V):
    H = np.eye(len(k))-b*O(k,k)
    P = O(K,K)-O(k,k)
    h, m, p = K-k, N(S), N(S@k)
    da, db, x = abs(A-a), abs(B-b), N(h)
    z = x*np.sqrt(max(0., 1-x*x/4))
    eq(N(P,2), z)
    eq(N(O(v,K)-O(v,k)), N(v)*x)
    j = np.sqrt(max(0., m*m-b*(2-b)*p*p))
    eq(j, N(S@H))
    def bound(u, q):
        return (da*(j+g) + db*(N(v)+u*(p+g))
                + q*(N(v)*x+u*(m+g)*z+N(V-v)))
    return H, P, bound(A,B), bound(upper(a,da),upper(b,db))

def gate(s, lo, hi, B):
    return 0 if s*(lo-.5)>B else 1 if s*(.5-hi)>B else 2

def trial(S, D, steps, rank):
    d, L = len(S), N(D)
    F = T = S+D
    Q = np.eye(d)
    g, C, W = 1., 0., 0.
    history = []
    old_weighted = 0.
    for a,b,k,v,A,B,K,V in steps:
        H,P,u,q = local(S,g*L,a,b,k,v,A,B,K,V)
        J = np.eye(d)-B*O(K,K)
        E = T-F
        M = ((A-a)*F@H + (B-b)*O(v-A*F@k,k)
             + B*(O(v,K-k)-A*F@P+O(V-v,K)))
        le(N(M),u)
        le(u,q)
        F = a*F@H+b*O(v,k)
        S = a*S@H+b*O(v,k)
        T = A*T@J+B*O(V,K)
        g, Q = g*a, Q@H
        cap = upper(a,abs(A-a))
        old_weighted = a*old_weighted + q + (cap-a)*W
        C, W = A*C+u, cap*W+q
        eq(old_weighted,W)
        eq(F-S,g*D@Q)
        eq(T-F,A*E@J+M)
        le(N(T-F),C)
        le(C,W)
        history.append((A,J,M,u))
    Z, weight, total = np.eye(d), 1., 0.
    terms, sizes = [], []
    for A,J,M,u in reversed(history):
        terms.append(weight*M@Z)
        sizes.append(weight*N(M))
        total += weight*u
        weight, Z = weight*A, J@Z
    E, s = T-F, g*L
    eq(sum(terms),E)
    eq(total,C)
    le(N(E),sum(sizes))
    le(sum(sizes),C)
    X = np.array(terms).reshape(len(steps),-1)
    r = np.array(sizes)
    den = O(r,r)
    np.fill_diagonal(den,0)
    kap = np.divide(X@X.T,den,out=np.zeros_like(den),where=den>0).max()
    le(kap,1)
    le(N(E)**2, (1-kap)*dot(r,r)+kap*sum(r)**2)
    U,l,Vh = np.linalg.svd(D,full_matrices=False)
    Y = (U[:,:rank]*l[:rank])@Vh[:rank]
    eq(Y.T@(D-Y),np.zeros_like(D))
    c, h = dot(D,D@Q)/L**2, dot(Y,Y@Q)/N(Y)**2
    f = min(1.,N(Y)**2/L**2)
    lo, hi = f*h-(1-f), f*h+(1-f)
    le(lo,c)
    le(c,hi)
    keep, apply = N(T-S), N(T-S-g*D)
    eq(keep**2-apply**2,s*s*(2*c-1)+2*g*dot(D,E))
    le(abs(keep-apply),s)
    if N(E)>2*s:
        le(keep*(N(E)-2*s),apply*(N(E)-s))
    if N(E)>s:
        le(apply*(N(E)-s),keep*N(E))
    action = gate(s,lo,hi,W)
    counts[action] += 1
    if action==0:
        assert c>.5 and keep>apply and s>2*W
    if action==1:
        assert c<.5 and keep<apply
    return E,C,W,c,keep,apply,action

e,f = np.eye(2)
D, Z, o = O(e,e), np.zeros((2,2)), np.zeros(2)
for i in range(4):
    k, K, a, b, v = e, e, .5, .5, -e
    A,B,V = a,b,v
    if i==0:
        A = .75
    if i==1:
        B = .75
    if i==2:
        K = f
    if i==3:
        V = f
    y = [f,e,(e+f)/np.sqrt(2),e][i]
    E,C,W,*_ = trial(2*O(e,y),O(e,y),[(a,b,k,v,A,B,K,V)],1)
    eq(N(E),C)
    eq(C,W)

for c in (.25,.75):
    k = np.sqrt(1-c)*e+np.sqrt(c)*f
    Y = D@(np.eye(2)-O(k,k))
    for sign in (-1,1):
        for B in (.125,.25,.5):
            E = sign*B*D
            eq(N(Y+E)**2-N(D-Y-E)**2,2*c-1+2*sign*B)
    assert gate(1,c,c,.25)==2
assert gate(1,1,1,.5)==2
# Write gate changes but the write residual is zero
E,C,W,c,keep,apply,act = trial(D,O(e,f),[(1,.5,e,e,1,1,e,e)],1)
assert N(E)==apply==0 and c==keep==1 and W==1.5 and act==2

# A lag-zero edit writes D. Taps 1..3 replace the next keys and values.
for eps in (0.,.125,1e-6):
    taps = np.array([1.,eps,eps,eps])
    impulse = np.eye(6)[0]
    values = np.convolve(impulse,taps)[:6]
    shifts = np.convolve(impulse,[0,1,1,1])[:6]
    rows = [(1,1,f,o,1,1,f+t*(e-f),v*e)
            for t,v in zip(shifts[1:],values[1:])]
    E,C,W,c,keep,apply,_ = trial(Z,D,rows,1)
    eq(c,1.)
    eq(E,(eps-1)*D)
    eq(keep,eps)
    eq(apply,1-eps)
    if eps:
        E,C,*_ = trial(Z,eps*D,rows[3:],1)
        eq(N(E)+C,0.)
# Pure value spill, with attenuation after the boundary
rows = [(1,1,f,o,1,1,f,o)]*2+[(1,1,f,o,1,1,f,e),(.5,1,e,o,.5,1,e,o)]
E,C,_,c,keep,apply,_ = trial(Z,D,rows[:3],1)
eq(c,1.)
eq(apply,C)
eq(apply/keep,1/np.sqrt(2))
E,C,*_ = trial(Z,D,rows,1)
eq(N(E),.5)
eq(C,.5)

for n in (1,2,5,24,64):
    rows = []
    for t in range(n):
        a = 1-1/(2*n-t)
        rows.append((a,1,f,o,1,1,f,o))
    E,C,W,*_ = trial(Z,D,rows,1)
    eq(N(E),.5)
    eq(C,.5)
    eq(W,.5)
    eq(N(E)/N(np.full(n,.5/n)),np.sqrt(n))

for kap in (0.,.25,1.):
    n = 5
    basis = np.eye(n+1)
    x, z = basis[0], np.sqrt(kap)
    rows = [(1-z/(2*n-t*z),1,k,0*x,1,1,k,np.sqrt(1-kap)*x)
            for t,k in enumerate(basis[1:])]
    E,*_ = trial(0*O(x,x),2*n*O(x,x),rows,1)
    eq(E,sum(O(x,z*x+np.sqrt(1-kap)*k) for k in basis[1:]))
    eq(N(E)**2,(1-kap)*n+kap*n*n)
# Projection products approach a sign reversal
for n in (4,32,256):
    Q = np.eye(2)
    for t in range(1,n+1):
        x = np.pi*t/n
        y = np.array([np.cos(x),np.sin(x)])
        Q = Q@O(y,y)
    rho = np.cos(np.pi/n)**n
    eq(D@Q,-rho*D)
    eq(N(3*D+D@Q)/N(2*D+D@Q),(3-rho)/(2-rho))
    Y = np.diag([2.,1.,0.])
    H = np.eye(3)
    H[1:,1:] = Q
    eq(dot(Y,Y@H)/5,.8-.2*rho)
    eq(dot(Y,Y@np.diag([0.,1.,1.]))/5,.2)

# Both extremes of the decay-only decision
for scale in (.5,1.,3.):
    E,C,W,c,keep,apply,act = trial((2*scale-1)*D,D,[(1,1,f,o,.5,1,f,o)],1)
    eq(E,-scale*D)
    eq(W,scale)
    eq(keep,abs(1-scale))
    eq(apply,scale)
    assert act==2
# Identical magnitudes, different propagation
for a in (.25,.75):
    rows = [(1,1,e,o,1,1,e,e),(.5,1,f,o,a,1,f,o)]
    E,C,W,*_ = trial(-D,D,rows,1)
    eq(E,a*D)
    eq(W,1.)

# An actual nonzero drift at the robust decision boundary
for budget in (.25,.5,.75):
    E,C,W,c,keep,apply,act = trial(Z,D,[(1,1,f,o,1,1,f,budget*e)],1)
    eq(C,budget)
    assert act==(0 if budget<.5 else 2)

def unit(d):
    x = R.normal(size=d)
    return x/N(x)

witnesses = counts.copy()
for d in range(2,9):
    for n in (1,2,5,24,64):
        for mode in range(12):
            S = R.normal(size=(d,d))/d
            M = R.normal(size=(d,d))/d if mode%3 else O(unit(d),unit(d))
            rows = []
            for t in range(n):
                a,b = R.uniform(.97,1),R.random()
                k,v = unit(d),unit(d)/4
                if mode in (2,3,4):
                    k = np.eye(d)[t%d]
                    b = float(mode!=2)
                if mode==5 and t==0:
                    a = 1e-10
                A,B,K,V = a,b,k,v
                if mode==3:
                    K = -k
                elif mode==4:
                    B = 0.
                elif mode>=6:
                    h = 1e-5 if mode<9 else .2
                    A,B = a*(1-h),b*(1-h)
                    K = k+h*unit(d)
                    K = K/N(K)
                    V = v+h*unit(d)
                    if mode==11 and t==n-1:
                        A,B = 1e-14,1.
                rows.append((a,b,k,v,A,B,K,V))
            trial(S,M,rows,1 if mode%2 else d)
assert min(counts-witnesses)>0
print("PASS: 420 grid trials plus witnesses, tolerance",tol)
print("APPLY / KEEP / REPLAY on grid:",*(counts-witnesses))
print("Bound violations: 0, false positives: 0")
