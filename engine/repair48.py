"""Panel inspection in model units. Operate on copies, never edit source files."""
from mathutils.bvhtree import BVHTree
def points48(o):
 return np.array([tuple(v.co+o.location) for v in o.data.vertices])
def align48(items,piv):
 layout43['onarim']=[]
 hood=next((o for o,_,_ in items if o.name=='kaput'),None)
 hull=next((o for o,_,_ in items if o.name=='govde'),None)
 if not hood or not hull:return
 a=points48(hood);b=points48(hull)
 axle=abs(piv['rf'].y-piv['rb'].y)
 w,d,h=np.ptp(a,0)
 if not (.22*axle<d<.85*axle and w>axle*.35):return
 # A displaced hinge in some exports puts the leading edge beyond the entire nose.
 if a[:,1].max()-b[:,1].max()<.18*axle:return
 shoulder=b[(np.abs(b[:,0])>w*.45)&(np.abs(b[:,0])<w*.59)&(b[:,1]>piv['rf'].y-.2*axle)]
 if len(shoulder)<12:return
 front=shoulder[:,1].max()-.01*axle
 delta=Vector((-float((a[:,0].max()+a[:,0].min())/2),float(front-a[:,1].max()),0))
 samples=[]
 for t in np.linspace(.08,.94,16):
  y=front-t*d
  q=shoulder[np.abs(shoulder[:,1]-y)<.018*axle]
  p=a[(np.abs(a[:,1]+delta.y-y)<.03*axle)&(np.abs(a[:,0])>.42*w)]
  if len(q) and len(p):samples.append(q[:,2].max()-p[:,2].max())
 if len(samples)<4 or np.std(samples)>.05*axle:
  warnings.append('Kaput konumu belirsiz. Menteşeyi inceleyin.');return
 delta.z=float(np.median(samples))
 pivot=Vector((0,front-d,a[:,2].max()+delta.z))
 for v in hood.data.vertices:v.co+=hood.location+delta-pivot
 hood.location=pivot;hood.data.update()
 layout43['onarim'].append(dict(parca=hood.name,islem='Çamurluklara göre menteşe hizalandı',kayma=list(delta)))
def body48(o,target):
 # Give large continuous material surfaces priority over tiny high-density inserts.
 me=o.data;areas=defaultdict(float)
 for f in me.polygons:areas[f.material_index]+=f.area
 if len(areas)<2 or target<240:return False
 main=max(areas,key=areas.get)
 total=sum(areas.values())
 if total<=0 or areas[main]<total*.28:return False
 # Catch the enclosing painted sheet even if the underside is a larger material.
 spans=defaultdict(list)
 for p in me.polygons:spans[p.material_index].append(p.center[:])
 main=max(areas,key=lambda k:areas[k]*np.prod(np.ptp(spans[k],0)+rad*.1))
 if areas[main]<total*.17:return False
 used={k for k in areas if k!=main and (areas[k]>.005*total or len(spans[k])<60 or re.search('logo|plate|plaka|light|glass',me.materials[k].name.lower()))}
 if not used:return False
 out=bmesh.new()
 for keys,share in [({main},min(.82,max(.62,areas[main]/total+.19))),(used,None)]:
  m=section43(me,keys)
  bm=bmesh.new();bm.from_mesh(m);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=rad*.0025)
  bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
  bm.to_mesh(m);bm.free();m.update()
  if not m.polygons:continue
  tmp=obj('surface48',None,me=m)
  n=max(8,int(target*share) if share else target-len(out.faces)-2)
  if share and target<2200:n=target-4
  if not share and target<2200:
   bpy.data.objects.remove(tmp,do_unlink=True);continue
  collapse(tmp,n,'surface')
  if not share and len(tmp.data.polygons)>n:
   # A non-manifold underbody may not collapse. Rank separate islands by projected area.
   z=tmp.data
   ids=sorted(parts44(z),key=lambda g:sum(z.polygons[i].area for i in g),reverse=True)
   keep=set()
   for island in ids:
    if len(keep)+len(island)<=n:keep.update(island)
   bm=bmesh.new();bm.from_mesh(z)
   bmesh.ops.delete(bm,geom=[p for p in bm.faces if p.index not in keep],context='FACES')
   bm.to_mesh(z);bm.free();z.update()
  out.from_mesh(tmp.data);bpy.data.objects.remove(tmp,do_unlink=True)
 if not out.faces:out.free();return False
 m=me.copy();out.to_mesh(m);out.free();m.update()
 o.data=m;return True
def guard48(me,low):
 # Compare both directions. Reject spikes and score missing surface weighted by area.
 if not low.polygons:return 1.,0
 def tree(m):return BVHTree.FromPolygons([v.co for v in m.vertices],[p.vertices[:] for p in m.polygons],all_triangles=True)
 a=tree(me);fixed=0
 lo=np.array([v.co[:] for v in me.vertices])
 mn=lo.min(0)-rad*.015;mx=lo.max(0)+rad*.015
 for v in low.vertices:
  p,_,_,d=a.find_nearest(v.co)
  if d>rad*.20 or (d>rad*.015 and (np.any(v.co<mn) or np.any(v.co>mx))):
   v.co=p;fixed+=1
 low.update()
 b=tree(low)
 def loss(m,bvh):
  err=total=0.
  for p in m.polygons:
   if p.area<rad*rad*.00003:continue
   total+=p.area
   d=bvh.find_nearest(p.center)[3]
   err+=p.area*min(1,max(0,d/rad-.045)*5)
  return err/max(1e-9,total)
 return loss(me,b)+loss(low,a),fixed
def protect48(o,source,target):
 if not o.name.startswith(('govde','kaput','kapi_','bagaj','tampon','dis_panel')):return
 old=o.data
 err,count=guard48(source,old)
 method='Sınır kontrolü'
 if o.name=='govde' and (err>.008 or adaptive43):
  o.data=source.copy()
  if body48(o,target):
   score,n=guard48(source,o.data)
   print('PANEL48',o.name,target,len(o.data.polygons),err,score,flush=True)
   if (score<err or (len(old.polygons)>target*1.3 and score<err+.025)) and len(o.data.polygons)<=target+3:
    method='Panel malzemeleri ayrı azaltıldı';err=score;count=n
   else:o.data=old
  else:o.data=old
 if count or err>.008 or method!='Sınır kontrolü':
  layout43['onarim'].append(dict(parca=o.name,islem=method,sapma=round(err,5),duzeltilen=count))
 o.data['sapma48']=err
def limit48(o,n):
 # Disconnected fasteners can exceed the decimator's minimum. Drop only tiny islands.
 z=o.data
 if len(z.polygons)<=n:return
 ids=sorted(parts44(z),key=lambda g:sum(z.polygons[i].area for i in g))
 lost=set();area=sum(p.area for p in z.polygons);removed=0.
 for g in ids:
  a=sum(z.polygons[i].area for i in g)
  if a>area*.01 or removed+a>area*.09:break
  lost.update(g);removed+=a
  if len(z.polygons)-len(lost)<=n:break
 if not lost:return
 bm=bmesh.new();bm.from_mesh(z)
 bmesh.ops.delete(bm,geom=[p for p in bm.faces if p.index in lost],context='FACES')
 bm.to_mesh(z);bm.free();z.update()
 layout43['onarim'].append(dict(parca=o.name,islem='Küçük iç ayrıntılar sadeleştirildi',ucgen=len(lost)))
