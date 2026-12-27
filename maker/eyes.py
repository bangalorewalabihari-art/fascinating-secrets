import cv2,numpy as np
def eyes(o,s):
    """boxes of the two eyes: white of the eye that turns into skin when the lids close"""
    k=768/o.shape[1];a=cv2.resize(o,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);b=cv2.resize(s,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);d=cv2.absdiff(a,b).sum(2).astype(np.float32);d=cv2.GaussianBlur(d,(0,0),3);h=cv2.cvtColor(a,cv2.COLOR_BGR2HSV)
    g=cv2.cvtColor(b,cv2.COLOR_BGR2HSV);m=((d>85)&(h[...,1]<125)&(h[...,2]>105)&((g[...,0]<20)|(g[...,0]>172))&(g[...,1]>75)).astype(np.uint8);m[int(.6*m.shape[0]):]=0;m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3)));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((11,17)))
    n,_,st,c=cv2.connectedComponentsWithStats(m);B=[(st[i],c[i]) for i in range(1,n) if st[i][4]>60 and st[i][2]<150];best=None
    for i in range(len(B)):
        for j in range(len(B)):
            (p,cp),(q,cq)=B[i],B[j]
            if cq[0]<=cp[0]:continue
            dx=cq[0]-cp[0]
            if dx<225 and max(p[2],q[2])<1.8*min(p[2],q[2]) and max(p[4],q[4])<3*min(p[4],q[4]) and abs(cp[1]-cq[1])<.22*dx and 1.2*max(p[2],q[2])<dx<4.5*max(p[2],q[2]):
                sc=min(p[4],q[4])
                if best is None or sc>best[0]:best=(sc,p,q,dx,cp,cq)
    if not best:return []
    _,p,q,dx,cp,cq=best;w=.40*dx;hh=.36*dx
    return [((c[0]-w)/k,(c[0]+w)/k,(c[1]-hh*.95)/k,(c[1]+hh*.75)/k) for c in(cp,cq)]
