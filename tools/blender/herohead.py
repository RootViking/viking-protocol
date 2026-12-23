import numpy as np,struct
f=open('../../assets/hero.bin','rb').read();o=0
B=np.frombuffer(f,'<f4',51,0).reshape(17,3);CJ=np.frombuffer(f,'<f4',96,204).reshape(8,4,3);o=204+384;print(B.round(3).tolist());L=[]
dt=np.dtype([('p','<i2',4),('n','i1',4),('c','u1',4),('i','u1',4),('w','u1',4)])
for l in range(2):
    nv,ni=struct.unpack_from('<II',f,o);o+=8;v=np.frombuffer(f,dt,nv,o);o+=nv*dt.itemsize;i=np.frombuffer(f,'<u4',ni,o).reshape(-1,3);o+=ni*4;L.append((v,i))
tail=f[o:];print('tail',len(tail))
if __name__=='__main__':
    v,i=L[0];P=v['p'][:,:3]*2.2/32767;m=v['c'][:,3];hw=((v['i']==3)*v['w'].astype(int)).sum(1)
    for k in np.unique(m):q=P[m==k];print('mat',k,len(q),q.min(0).round(2),q.max(0).round(2))
    s=(P[:,1]>1.40)&(abs(P[:,0])<.14)
    for k in np.unique(m[s]):
        q=P[s&(m==k)];print('neck mat',k,len(q),q.min(0).round(3),q.max(0).round(3))
    for y in np.arange(1.44,1.70,.02):
        k=(m==1)|(m==11);a=k&(abs(P[:,1]-y)<.01)&(abs(P[:,0])<.12)
        if a.any():print('skin y%.2f'%y,P[a].min(0).round(3)[[0,2]],P[a].max(0).round(3)[[0,2]])
