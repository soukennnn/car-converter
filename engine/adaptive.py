"""Vehicle roles are inferred from frame ancestry, bounds and surface evidence."""
import hashlib
def simple43(n):return re.sub('[^a-z0-9]','',n.lower())
def infer43(chosen,names,world,gs,f,ren,piv):
 global roles43,layout43,adaptive43,links43
 roles43={};links43={};layout43={'parcalar':{},'kopyalar':[]}
 axle=abs(piv['rf'].y-piv['rb'].y);track=abs(piv['lf'].x-piv['rf'].x)
 if min(axle,track)<1e-5:raise ValueError('Teker konumları çakışıyor.')
 parent=lambda i:s.unpack_from('<i',f,4+i*56+48)[0]
 groups=defaultdict(list);seen=set();bodies=[];labels={}
 keys={'doorlf':'kapi_sol_on','doorfl':'kapi_sol_on','doorrf':'kapi_sag_on','doorfr':'kapi_sag_on','doorlr':'kapi_sol_arka','doorrl':'kapi_sol_arka','doorrr':'kapi_sag_arka','bonnet':'kaput','hood':'kaput','boot':'bagaj','trunk':'bagaj','steeringwheel':'direksiyon','wheeldrive':'direksiyon'}
 for i,j in list(chosen.items()):
  n=names[i];raw=one(gs[j],1);fl,t,nv,_=s.unpack_from('<4I',raw)
  if i==wheelFrame43:continue
  nu=((fl>>16)&255) or (2 if fl&128 else int(bool(fl&4)))
  off=16+(4*nv if fl&8 else 0)+8*nu*nv+8*t+24
  if nv<1 or off+12*nv>len(raw):continue
  a=np.frombuffer(raw,'<f4',3*nv,off).reshape(-1,3);mat=np.array(world[i])
  xyz=a@mat[:3,:3].T+mat[:3,3];size=np.ptp(xyz,axis=0);x,y,z=xyz.mean(0)
  # Identical draw calls only. Compare topology, UVs, vertex colours and materials.
  sig=(n,parent(i),mat.tobytes(),hashlib.sha256(raw+one(gs[j],8)).digest())
  if budget and sig in seen:
   layout43['kopyalar'].append([n,t]);del chosen[i];continue
  seen.add(sig)
  role=ren.get(n);key=simple43(n);anchor=None;p=parent(i)
  while p>=0:
   code=simple43(names[p]).removesuffix('dummy')
   if code in keys and 'dummy' in names[p]:
    anchor=p;break
   p=parent(p)
  if anchor is not None and not (role and names[parent(i)] in ren):
   role=keys[code]
   if role=='bagaj' and abs(world[anchor].translation.x)>track*.23:
    role='bagaj_yan' if world[anchor].translation.x<0 else 'bagaj_sag'
   groups[anchor].append((np.prod(size+.02)*t**.24,i,role))
  elif not role:
   if key in ('body','bodyshell','karoseri','bodywork','carbody','bodyshellok','chassisok','exterior'):role='govde'
   elif key in ('basechassis','underbody','underframe','floorpan'):role='sasi'
   elif re.search('dashboard|cockpit|instrument|speedometer|gauges',key):role='konsol'
   elif re.search('engine|motorblock',key):role='motor_bolmesi'
   elif re.search('headlight|headlamp|frontlight|headlite',key):role='far'
   elif re.search('taillight|rearlight|brakelight',key):role='stop'
   elif re.search('^steering$|steeringwheel|steerwheel',key) and 'glow' not in key:role='direksiyon'
   elif 'seat' in key:role='koltuk'
   elif 'glass' not in key and re.search('headliner|interior|cabin|salon',key):role='doseme'
   elif 'bumper' in key or 'bump' in key:role='tampon_on' if y>0 else 'tampon_arka'
   elif size[0]>track*.76 and size[1]>axle*1.12 and size[2]>track*.45:
    role='dis_panel'
   elif size[0]<track*.35 and size[2]>.38*track and size[1]>.2*axle and abs(x)>.38*track and re.search('door|porte|kapi|tuer',key):
    role='kapi_'+('sol' if x<0 else 'sag')+('_on' if y>(piv['rf'].y+piv['rb'].y)/2 else '_arka')
   elif size[2]<track*.12 and t>8000:role='ince_detay'
  if role in ('dis_panel','govde'):bodies.append((size[0]*size[1]*size[2]*math.log(t+1),i))
  labels[i]=role or n
 if not any(r=='govde' for r in labels.values()) and bodies:labels[max(bodies)[1]]='govde'
 for anchor,group in groups.items():
  _,root,role=max(group)
  for _,i,_ in group:
   if i!=root:labels[i]=role+'_ek';links43[i]=root
   elif names[i] in ren and role=='direksiyon':continue
   else:labels[i]=role
   roles43[i]=anchor
 adaptive43=any(r in ('konsol','far','dis_panel','bagaj_yan','bagaj_sag','ince_detay') for r in labels.values()) or any(r!=ren.get(names[i],names[i]) for i,r in labels.items())
 layout43['dagitim']='uyarlanır' if adaptive43 else 'standart'
 layout43['parcalar']={str(i):[names[i],r,names[roles43[i]] if i in roles43 else ''] for i,r in labels.items()}
 return labels

def allocation43(srcs,weights,cabin,wr,body):
 # Weights are relative; cap small meshes and redistribute unspent capacity.
 ratios={'sasi':460,'teker_kaynak':2640*wr,'konsol':2350*cabin,'govde':3470*body,'dis_panel':4550*body,'kapi_sol_on':1640,'kapi_sag_on':1640,'kapi_sol_arka':780,'kapi_sag_arka':780,'bagaj':1350,'bagaj_yan':2120,'bagaj_sag':2120,'kaput':2300,'direksiyon':1190*cabin,'far':2050,'stop':350,'motor_bolmesi':745,'doseme':850*cabin,'koltuk':910*cabin,'cam_on':565,'ince_detay':295,'ic':3300*cabin,'tampon_on':1990,'tampon_arka':1150}
 result={}
 for o,me in srcs.items():
  k=o.name.split('.')[0];n=len(me.polygons)
  raw=ratios.get(k,max(60,min(1000,weights[o]*2.7)))
  if k in ('govde','dis_panel','konsol','koltuk','far','ic'):raw*=min(1.45,max(.57,(n/10000)**.18))
  if k.endswith('_ek'):raw=max(30,min(n*.56,240))
  if re.search('blink|indicator|flash|turn',k):raw=160
  if red75:
   id=o.get("redID",5)
   quota={3:240,5:2180*wr,10:1360,11:340,12:110,13:540*cabin,14:280*cabin,15:980*cabin,16:430*cabin,17:22,18:920*cabin,19:105,20:185,22:1490,23:4960*body,24:3050,26:215,27:288,28:800,29:335,30:640,31:255,32:1300,33:702,34:146,35:120,36:605,62:1100,63:600,64:130,65:225,67:630,68:100,70:196,72:70,25:340}
   for start in (38,44,50,56):
    front=start<50
    for j,w in enumerate([745 if front else 590,255,755 if front else 480,247 if front else 122]):quota[start+j]=w
   quota.update({10:1630,11:420,22:1720,23:5320*body,24:4000,28:1970,29:480,30:840,31:320,32:1740,33:920,34:254,35:200,36:840,62:1450,63:830,67:780})
   raw=quota.get(id,raw)
  result[o]=raw if k=='kaput' else min(n,raw)
 return result

def flat43(m):
 if not m.name.startswith('boya'):return False
 nodes=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
 if not nodes:return True
 if len(nodes)!=1 or not nodes[0].image:return False
 im=nodes[0].image
 if len(im.pixels)>16777216:return False
 a=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(a)
 return bool(len(a) and np.ptp(a.reshape(-1,4),axis=0).max()<1e-5)

def keep43(ob,target):
 # Avoid collapsing thin graphics into the surrounding metal.
 me=ob.data;cnt=collections.Counter(f.material_index for f in me.polygons)
 keep=set();limit=int(target*.29)
 for k,n in sorted(cnt.items(),key=lambda p:p[1]):
  if not me.materials:continue
  m=me.materials[k];name=m.name.lower()
  if n>limit:continue
  tex=any(t.type=='TEX_IMAGE' for t in m.node_tree.nodes)
  if not ((tex and n<=max(24,target*.043)) or re.search('emblem|logo|license|nomer|plate|badge|decal|plaka|sticker|display|speedo|grill|dial',name)):continue
  keep.add(k);limit-=n
 # Keep the mount and backing of a plate as well. A simplified surround can hide the label.
 if any(re.search('nomer|license|plaka|plate',me.materials[k].name) for k in keep):
  for k,n in cnt.items():
   if k in keep or n>limit:continue
   if all(abs(me.vertices[i].co.x+ob.location.x)<rad*.82 for f in me.polygons if f.material_index==k for i in f.vertices):
    keep.add(k);limit-=n
 return keep

def section43(me,ids):
 bm=bmesh.new();bm.from_mesh(me)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in ids],context='FACES')
 part=me.copy();bm.to_mesh(part);bm.free();part.update();return part

def protected43(ob,target,mode):
 me=ob.data;keep=keep43(ob,target) if target>=80 else set()
 if not keep:collapse(ob,target,mode);return
 saved=section43(me,keep);rest=section43(me,set(range(len(me.materials)))-keep)
 ob.data=rest;collapse(ob,target-len(saved.polygons),mode)
 bm=bmesh.new();bm.from_mesh(ob.data);bm.from_mesh(saved);bm.to_mesh(ob.data);bm.free();ob.data.update()

def pins43(ob,group,target):
 me=ob.data
 if target<180:return
 # Support convex outlines at equal viewing angles. Work in local coordinates.
 pts=np.array([v.co[:] for v in me.vertices])
 if not len(pts):return
 k=ob.name.split('.')[0];ids=set()
 def outline(mask,axes,count,bands=1):
  ind=np.where(mask)[0]
  if len(ind)<count:return
  cols=pts[ind][:,axes];depth=pts[ind,3-sum(axes)]
  ang=np.arange(count)*math.tau/count
  for chunk in np.array_split(np.argsort(depth),bands):
   if len(chunk):ids.update(ind[chunk[np.argmax(cols[chunk]@np.stack((np.cos(ang),np.sin(ang))),axis=0)]].tolist())
 x,y,z=pts.T
 if k in ('kapi_sol_on','kapi_sag_on'):mirror43(ob,group,target)
 if k=='far':
  for sign in (-1,1):outline(x*sign>0,[0,2],48,4)
 if k in ('bagaj','bagaj_yan','bagaj_sag'):
  outline(y<y.min()+rad*.42,[0,2],56,3)
 if k=='direksiyon':
  outline(np.ones(len(x),bool),[0,2],48,3)
  outline((x*x+z*z)<(.18*rad)**2,[0,2],20)
 if k in ('dis_panel','govde','tampon_on'):
  for center,rr in lamps44:
   xx=x+ob.location.x-center[0];zz=z+ob.location.z-center[2];yy=y+ob.location.y-center[1]
   near=np.where((np.abs(np.hypot(xx,zz)-rr)<rr*.19)&(np.abs(yy)<rr*.78))[0]
   if 10<len(near)<.15*target:group.add(near.tolist(),0.,'REPLACE')
  mask=(abs(x+ob.location.x)<rad*.32)&(y>y.max()-rad*.68)&(z+ob.location.z>rad*1.88)
  if mask.sum()<target*.16:ids.update(np.where(mask)[0].tolist())
 if ids and len(ids)<target*.43:group.add(sorted(ids),0.,'REPLACE')

def wheel43(me,kinds):
 radii=np.array([radius42(v.co)/rad for v in me.vertices])
 groups=defaultdict(set)
 for f in me.polygons:groups[f.material_index].update(f.vertices)
 for k,vs in groups.items():
  r=radii[list(vs)]
  if len(r)<20:continue
  if r.max()>.97 and r.min()>.46 and np.mean(r>.85)>.25:kinds[k]='tire'
  elif .54<r.max()<.945 and np.mean(r>.31)>.16 and len(r)>80:kinds[k]='rim'
 return kinds

def spokes43(me,group,target):
 # Adaptively sample material outlines instead of guessing a universal spoke count.
 bm=bmesh.new();bm.from_mesh(me)
 outer=max(v.co.x for v in bm.verts)
 edges=[e for e in bm.edges if len({f.material_index for f in e.link_faces})>1 and all(v.co.x>outer*.42 for v in e.verts)]
 if len(edges)<65:bm.free();return False
 graph=defaultdict(set)
 for e in edges:
  a,b=e.verts;graph[a].add(b);graph[b].add(a)
 ranks=[]
 def cost(v):
  if len(graph[v])!=2:return rad*100
  a,b=graph[v];x=a.co-v.co;y=b.co-v.co
  return x.cross(y).length/max(1e-8,(x-y).length)
 import heapq
 def add(v):heapq.heappush(ranks,(cost(v),v.index,v))
 for v in graph:add(v)
 while len(graph)>target*.206 and ranks:
  c,_,v=heapq.heappop(ranks)
  if v not in graph or c!=cost(v) or len(graph[v])!=2:continue
  a,b=graph[v]
  if b in graph[a]:continue
  graph.pop(v);graph[a].remove(v);graph[b].remove(v);graph[a].add(b);graph[b].add(a)
  add(a);add(b)
 group.add([v.index for v in graph],0.,'REPLACE')
 bm.free()
 return True

def machined43(tmp,target):
 # Split-finish rims with an untextured machined face: retain the source
 # outline and recess sidewalls, instead of welding neighbouring finishes.
 global wheel_method
 if target<920:return False
 me=tmp.data;groups=defaultdict(list)
 for f in me.polygons:groups[f.material_index].append(f)
 if len(groups)!=2:return False
 def facing(k):
  fs=groups[k];return sum(f.area*max(0,f.normal.x) for f in fs)/max(1e-10,sum(f.area for f in fs))
 face,wall=sorted(groups,key=facing,reverse=True)
 if facing(face)<.81 or facing(wall)>.57:return False
 if any(n.type=='TEX_IMAGE' for k in groups for n in me.materials[k].node_tree.nodes):return False
 front=section43(me,{face})
 verts=[v.co for v in front.vertices];rmax=max(map(radius42,verts));xmax=max(v.x for v in verts)
 if min(v.x for v in verts)<.35*xmax or rmax<.57*rad or min(map(radius42,verts))>.25*rad:return False
 back=min(v.co.x for v in me.vertices)
 if back>=0:return False
 steps=min(60,max(36,round(target/25)))
 # Paired circular hoops form the inner barrel and lip.
 free=target-steps*5
 obj2=obj('Yuz',None,me=front)
 try:
  size=int(free*.374)
  for _ in range(4):
   obj2.data=front.copy();collapse(obj2,size,'front')
   bm=bmesh.new();bm.from_mesh(obj2.data);bm.normal_update()
   edges=[e for e in bm.edges if e.is_boundary]
   need=len(bm.faces)+2*len(edges)
   if need<=free:break
   bm.free();size=int(size*free/need*.985)
  else:return False
  if need<free*.62 or len(edges)<48 or sum(f.calc_area() for f in bm.faces if f.normal.x>.5)<.8*sum(f.area for f in groups[face] if f.normal.x>.5):
   bm.free();return False
  for f in bm.faces:f.material_index=face
  copies={}
  for e in edges:
   l=e.link_loops[0];a,b=l.vert,l.link_loop_next.vert
   for v in [a,b]:
    if v not in copies:
     p=v.co.copy();p.x-=min(rad*.082,(p.x-back)*.35)
     copies[v]=bm.verts.new(p)
   for vs in [(b,a,copies[a]),(b,copies[a],copies[b])]:bm.faces.new(vs).material_index=wall
  rings=[]
  for x,r in [(xmax*.94,rmax*1.012),(xmax*.94,rmax*.918),(back,rmax*.918)]:
   rings.append([bm.verts.new(spin42(x,r,math.tau*i/steps)) for i in range(steps)])
  for row in (0,1):
   for i in range(steps):
    a,b=rings[row][i-1],rings[row][i];c,d=rings[row+1][i-1],rings[row+1][i]
    for vs in [(a,b,c),(c,b,d)]:bm.faces.new(vs).material_index=wall
  # Inboard face of the recessed barrel.
  hub=bm.verts.new(Vector((back,0,0)))
  for i in range(steps):bm.faces.new((hub,rings[-1][i-1],rings[-1][i])).material_index=wall
  bm.normal_update();bm.to_mesh(me);bm.free();me.update()
  wheel_method+=' • Çift yüzeyli jant, özgün kol konturu ve '+str(steps)+' dilimli iç çember'
  return True
 finally:bpy.data.objects.remove(obj2,do_unlink=True)

def axles43(names,world,chosen,gs,f):
 global wheelFrame43
 piv={};choices=[]
 codes={'rf':('rf','fr','frontright','rightfront'),'lf':('lf','fl','frontleft','leftfront'),'rb':('rb','br','rr','rearright','rightrear'),'lb':('lb','bl','lr','rl','rearleft','leftrear')}
 for i,n in enumerate(names):
  key=simple43(n)
  for side,aliases in codes.items():
   if any(key in (base+a+'dummy','dummy'+base+a,a+base+'dummy',base+a) for base in ('wheel','tyre','tire','rad','roue','teker') for a in aliases):
    if side not in piv or 'dummy' in key:piv[side]=world[i].translation
  if i in chosen and re.match(r'^(wheel|tyre|tire|teker|roue)(?:$|_|[0-9])',n) and not re.search('spare|cover|steer|arch|dummy',n):
   choices.append((n=='wheel',u(one(gs[chosen[i]],1),4),i))
 if not choices:
  for i,j in chosen.items():
   par=s.unpack_from('<i',f,4+i*56+48)[0]
   if par>=0 and re.fullmatch(r'wheel_(rf|lf|rb|lb)_dummy',names[par]) and (world[i].translation-world[par].translation).length<.005:
    choices.append((False,u(one(gs[j],1),4),i))
 if not choices:raise ValueError('Tek parça teker ağı tanınamadı. Dört pivot ve birleşik teker modeli gerekli.')
 wheelFrame43=max(choices)[2]
 return piv

def mirror43(ob,group,target):
 # Projecting features on a side panel. Keep the indicator border and protect the outer casing.
 x=np.array([abs(v.co.x+ob.location.x) for v in ob.data.vertices])
 if len(x)<100 or target<380:return
 end=np.quantile(x,.99);base=np.median(x)
 if end-base<rad*.23:return
 outside=np.where(x>base+.36*(end-base))[0]
 if len(outside)>.38*len(x):return
 group.add(outside.tolist(),.11,'REPLACE')
 bm=bmesh.new();bm.from_mesh(ob.data);bm.normal_update()
 bright={i for i,mat in enumerate(ob.data.materials) if re.search('turn|flash|indicator|blink|signal',mat.name.lower())}
 ids=set()
 for e in bm.edges:
  if min(x[v.index] for v in e.verts)<base+.25*(end-base):continue
  kinds={f.material_index for f in e.link_faces}
  if kinds&bright and (len(kinds)>1 or e.is_boundary):ids.update(v.index for v in e.verts)
 if ids and len(ids)<target*.18:group.add(sorted(ids),0.,'REPLACE')
 bm.free()

def graphic_loss43(srcs):
 # A silhouette comparison does not see missing decals. Compare retained
 # textured area in model space as well, without rewarding inflated decals.
 def areas(me):
  ids={i for i,m in enumerate(me.materials) if re.search('logo|emblem|license|plate|nomer|plaka|badge|decal|dial|display|flash|signal|sticker|speedo',m.name.lower())}
  a=defaultdict(float)
  if ids:
   for f in me.polygons:
    if f.material_index in ids:a[f.material_index]+=f.area
  return a
 losses=[]
 for o,source in srcs.items():
  before=areas(source)
  if not before:continue
  after=areas(o.data)
  for k,a in before.items():
   if a>rad**2*1e-6:losses.append(min(1.,abs(1-after[k]/a)))
 return round(sum(losses)/max(1,len(losses)),5)
