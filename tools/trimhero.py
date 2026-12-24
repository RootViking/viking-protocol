# Keeps only the head of hero.bin (hair, lenses, face and what sits above the collar). The body comes from herobody.bin
import numpy as np,sys
b=open(sys.argv[1],'rb').read();o=147*4;D=np.dtype([('p','<i2',4),('n','i1',4),('c','u1',4),('i','u1',4),('w','u1',4)]);out=[b[:o]]
for l in range(2):
    nv,ni=np.frombuffer(b,'<u4',2,o);o+=8;v=np.frombuffer(b,D,nv,o);o+=nv*D.itemsize;i=np.frombuffer(b,'<u4',ni,o).reshape(-1,3);o+=ni*4
    t=v['c'][:,3];y=v['p'][:,1]*2.2/32767;k=(t==7)|(t==8)|(t==11)|((t==2)&(y>1.62));i=i[k[i].all(1)];u=np.unique(i);m=np.zeros(nv,'<u4');m[u]=np.arange(len(u));out+=[np.array([len(u),i.size],'<u4').tobytes(),v[u].tobytes(),m[i].astype('<u4').tobytes()];print(nv,'->',len(u),'vertices',ni//3,'->',len(i),'triangles')
out.append(b[o:]);open(sys.argv[2],'wb').write(b''.join(out));print(len(b),'->',sum(map(len,out)))
