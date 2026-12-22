"""PC RSC5 vehicle fragments, indexed triangle mesh, zlib pages."""
def read5(model,texture):
 import zlib,collections
 def resource(buf):
  if buf[:4]!=b'RSC\x05':raise ValueError("RSC5 başlığı eksik")
  flags=u(buf,8);offset=(flags&2047)*(256<<((flags>>11)&15))
  z=zlib.decompressobj()
  buf=z.decompress(buf[12:],192*1024*1024)
  if not z.eof or not 0<offset<len(buf):raise ValueError("Eksik veya büyük RSC5")
  return buf,offset
 b,base=resource(model)
 if not texture:
  tag=model.find(b'RSC\x05\x08\0\0\0',12)
  if tag<0:raise ValueError("GTA IV • WTD dokusu gerekli")
  texture=model[tag:]
 t,tbase=resource(texture)
 def U(p):return s.unpack_from('<I',b,p)[0]
 def h(p):return s.unpack_from('<H',b,p)[0]
 def ptr(p):return U(p)&0xfffffff
 def name(p):return string(b[p:p+100]) if p else ''
 draw=ptr(0xb4);sk=ptr(draw+12);bones=ptr(sk);parents=ptr(sk+4);nb=h(sk+20)
 if not 4<=nb<=512:raise ValueError('WFT iskeleti okunamadı')
 labels=[name(ptr(bones+224*i)) for i in range(nb)]
 def pos(i):
  q=np.zeros(3)
  for _ in range(nb):
   if i<=0:break
   q+=s.unpack_from('<3f',b,bones+224*i+32)
   i=U(parents+4*i)
  return q
 shaders=ptr(ptr(draw+8)+8)
 main=ptr(ptr(ptr(draw+64)))
 def shader(m,i):
  a=ptr(shaders+4*h(ptr(m+16)+2*i))
  r=ptr(ptr(a+20))
  return name(ptr(a+72)),name(ptr(r+20)) if r and U(r+20)>>28==5 else ''
 def wheelmodel():
  for m in range(0,base-32,16):
   if m==main or U(m)!=U(main) or not 0<h(m+8)<128 or U(m+20)>>24==0:continue
   try:
    if any(re.search('wheel|tyre|tire|rim',shader(m,i)[1]) for i in range(h(m+8))):return m
   except s.error:continue
  raise ValueError('WFT • ayrı teker ağı bulunamadı')
 wheelmesh=wheelmodel()
 roles={'door_pside_f':'door_rf_ok','door_dside_f':'door_lf_ok','door_pside_r':'door_rr_ok','door_dside_r':'door_lr_ok','bumper_f':'bump_front_ok','bumper_r':'bump_rear_ok','boot':'boot_ok','bonnet':'bonnet_ok'}
 def owner(i):
  for _ in range(nb):
   if not 0<i<nb:return 0
   if labels[i] in roles:return i
   i=U(parents+4*i)
  return 0
 P=s.pack
 def C(k,x):return P('<III',k,len(x),0x1803ffff)+x
 groups=collections.defaultdict(list)
 total=0
 for m in (main,wheelmesh):
  if h(m+8)>1024:raise ValueError('WFT ağ sayısı')
  for i in range(h(m+8)):
   g=ptr(ptr(m+4)+4*i);vb=ptr(g+12);ib=ptr(g+28)
   stride=h(vb+12);n=U(vb+4);c=U(ib+4);count=h(g+62)
   total+=n
   if total>1500000 or c>3000000 or stride%4 or stride<(44 if count else 36):raise ValueError('WFT • desteklenmeyen verteks düzeni')
   raw=np.frombuffer(b,'u1',n*stride,base+ptr(vb+8)).reshape(n,stride)
   fl=raw.view('<f4');p=fl[:,:3]
   f=np.frombuffer(b,'<u2',c,base+ptr(ib+8)).reshape(-1,3)
   if not c:continue
   if f.max()>=n:raise ValueError('WFT yüz dizini')
   ids=np.frombuffer(b,'<u2',count,ptr(g+56))[raw[:,18]] if count else np.zeros(n,int)
   no=fl[:,5:8] if count else fl[:,3:6]
   uv=fl[:,9:11] if count else fl[:,7:9]
   sh,tex=shader(m,i)
   if tex=='shadowmap':continue
   if m==wheelmesh:p=p*[-1,-1,1];no=no*[-1,-1,1]
   col=(255,255,255,255)
   if 'vehicle_paint' in sh:tex='';col=(60,255,0,255)
   elif 'vehicle_window' in sh:tex='';col=(55,77,94,97)
   elif 'hdlightglass' in tex:tex='';col=(175,190,210,50)
   elif tex=='blank' or tex.startswith('nodamage'):tex='';col=(33,37,41,255)
   elif 'plate' in tex:tex='plate';col=(246,246,246,255)
   for bone in np.unique(ids):
    faces=f[ids[f[:,0]]==bone]
    if not len(faces):continue
    v,ix=np.unique(faces.flatten(),return_inverse=True)
    group=-1 if m==wheelmesh else owner(int(bone))
    if group==0 and re.search('interior|engine|carpet|leather|seatbelt|cloth',sh+' '+tex):group=-2
    groups[group].append((p[v],no[v],uv[v],ix.reshape(-1,3),tex,col))
 frames=[];ext=[];ats=[];gs=[]
 def frame(n,loc,parent=-1):
  frames.append(P('<12fiI',1,0,0,0,1,0,0,0,1,*loc,parent,0))
  ext.append(C(3,C(0x253f2fe,n.encode())))
  return len(frames)-1
 root=frame('chassis_dummy',[0]*3)
 for side in ('lf','rf','lr','rr'):
  q=pos(labels.index('wheel_'+side))
  a=frame('wheel_'+side[0]+('b' if side[1]=='r' else 'f')+'_dummy',q,root)
  if side=='rf':wheel=a
 for ref,n in [('seat_pside_f','ped_frontseat'),('exhaust','exhaust')]:
  if ref in labels:frame(n,pos(labels.index(ref)),root)
 for g in sorted(groups,reverse=True):
  n={0:'chassis',-1:'wheel',-2:'saloon'}[g] if g<=0 else roles[labels[g]]
  p0=pos(g) if n.startswith(('door','boot','bonnet')) else np.zeros(3)
  fid=frame(n,p0,root if g!=-1 else wheel)
  ps=[];ns=[];us=[];fs=[];mats=[];keys=[];count=0
  for p,no,uv,f,tex,col in groups[g]:
   if (tex,col) not in keys:
    keys.append((tex,col));mats.append(C(7,C(1,bytes(4)+bytes(col))+(C(6,C(2,tex.encode())) if tex else b'')))
   m=keys.index((tex,col))
   if count+len(p)>65000:
    raise ValueError("WFT • tek parçada 65 bin verteks sınırı aşıldı: "+n)
   ps.append(p-p0);ns.append(no);us.append(uv)
   fs.append(np.column_stack((f[:,1]+count,f[:,0]+count,np.full(len(f),m),f[:,2]+count)))
   count+=len(p)
  print(n,count,flush=True)
  floats=lambda a:np.concatenate(a).astype('<f4').tobytes()
  part=P('<4I',4,sum(map(len,fs)),count,1)+floats(us)+np.concatenate(fs).astype('<u2').tobytes()+P('<6I',0,0,0,0,1,1)+floats(ps)+floats(ns)
  ats.append(C(20,C(1,P('<II',fid,len(gs)))))
  gs.append(C(15,C(1,part)+C(8,C(1,P('<I',len(mats))+b'\xff'*4*len(mats))+b''.join(mats))))
 d=C(14,C(1,P('<I',len(frames))+b''.join(frames))+b''.join(ext))+C(26,b''.join(gs))+b''.join(ats)
 tx=[]
 def tp(i):return u(t,i)&0xffffff
 table=tp(24)
 if u(t,28)&65535>1024:raise ValueError("WTD boyut sınırı")
 for i in range(table,table+4*(u(t,28)&65535),4):
  a=tp(i);k=tp(a+20);key=string(t[k:k+128]).split('/')[-1].split('.')[0].encode()
  if key not in [part[4].encode() for l in groups.values() for part in l]:continue
  w,y=s.unpack_from('<HH',t,a+28);j=tbase+tp(a+72);fmt=t[a+32:a+36]
  if fmt not in (b'DXT5',b'DXT3',b'DXT1') or max(w,y)>4096:continue
  size=((w+3)//4)*((y+3)//4)*(8 if fmt==b'DXT1' else 16)
  tx.append(C(21,C(1,P('<8x32s36x4sHH4xI',key,fmt,w,y,size)+t[j:j+size])))
 if not tx:raise ValueError('WTD • eşleşen doku yok')
 return d,C(22,b''.join(tx))
