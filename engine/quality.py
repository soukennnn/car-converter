from mathutils.kdtree import KDTree
from collections import defaultdict
from mathutils import Matrix
def cabin_weights(o):
 a=np.array([tuple(v.co+o.location) for v in o.data.vertices])
 y,z=a[:,1],a[:,2];h=z>np.quantile(z,.32)
 front=y>np.quantile(y,.55)
 return [(.66,np.where(h)[0].tolist()),(.28,np.where(h&front)[0].tolist())]
def seams(o,paint,n):
 if not paint or n<380:return []
 # Preserve perimeter curves and stationary joints on either side of a panel seam.
 bm=bmesh.new();bm.from_mesh(o.data)
 bins={}
 for edge in bm.edges:
  if len(edge.link_faces)==2 and edge.link_faces[0].material_index==edge.link_faces[1].material_index:continue
  for v in edge.verts:
   if v.index not in paint:continue
   pt=v.co+o.location
   key=tuple(round(x/max(.01,rad*.17)) for x in pt)
   if key not in bins or abs(pt.x)>bins[key][0]:bins[key]=(abs(pt.x),v.index)
 bm.free()
 if o.name.startswith('kapi_'):
  # Distribute support points across the door instead of leaving a single
  # triangle between the handle and the sill.
  surface={}
  for i in sorted(paint):
   pt=o.data.vertices[i].co+o.location
   key=round(pt.y/rad*2.7),round(pt.z/rad*3)
   if key not in surface or abs(pt.x)>surface[key][0]:surface[key]=abs(pt.x),i
  return [i for x,i in sorted(surface.values(),reverse=True)[:int(n*.06)]]+[v for x,v in sorted(bins.values(),reverse=True)[:int(n*.058)]]
 return [v for x,v in sorted(bins.values(),reverse=True)[:int(n*.107)]]
def spokes(me,group,target):
 vs=[v.co.copy() for v in me.vertices]
 tree=KDTree(len(vs))
 for i,v in enumerate(vs):tree.insert(v,i)
 tree.balance()
 outer=[i for i,v in enumerate(vs) if v.x>0 and .21*rad<math.hypot(v.y,v.z)<.73*rad]
 if len(outer)<30:return
 for n in [5,6,7,8,10,12,4,3]:
  rot=Matrix.Rotation(math.tau/n,3,'X')
  if sum(tree.find(rot@vs[i])[2]<rad*.003 for i in outer)<.78*len(outer):continue
  # Anchor matching points in each spoke at several radii.
  pins={}
  for i in outer:
   v=vs[i];a=math.atan2(v.z,v.y)%(math.tau/n)
   key=round(math.hypot(v.y,v.z)/rad*9),round(a*n*2)
   if key not in pins or pins[key].x<v.x:pins[key]=v
  ix=set()
  for v in sorted(pins.values(),key=lambda v:-v.x):
   matches=[tree.find(Matrix.Rotation(math.tau*j/n,3,'X')@v) for j in range(n)]
   if max(m[2] for m in matches)<rad*.003:ix.update(m[1] for m in matches)
   if len(ix)>target*.16:break
  if ix:group.add(list(ix),0.,'REPLACE')
  stats['jant_simetrisi']=n
  break

def restore(source,destmesh):
 # Sample the unmodified split normals, never a welded/smoothed intermediate.
 src=source;dst=destmesh
 if not src.has_custom_normals or not dst.polygons or not src.materials:return
 verts=[v.co.copy() for v in src.vertices];faces=[tuple(f.vertices) for f in src.polygons]
 ns=[c.vector.copy() for c in src.corner_normals]
 bymat=defaultdict(list)
 for f in src.polygons:bymat[f.material_index].append(f.index)
 trees={k:BVHTree.FromPolygons(verts,[faces[i] for i in ix],all_triangles=True) for k,ix in bymat.items()}
 out=[c.vector.copy() for c in dst.corner_normals]
 for f in dst.polygons:
  k=f.material_index
  if k not in trees:continue
  for l in f.loop_indices:
   v=dst.vertices[dst.loops[l].vertex_index].co
   offset=.015
   broad=dst.materials[k].name.startswith('boya') and abs(f.normal.x)>.76 and f.area>rad**2*.004
   if broad:offset=min(.18,rad*.024/max((v-f.center).length,1e-7))
   p,n,j,d=trees[k].find_nearest(v.lerp(f.center,offset))
   if j is None or d>rad*.062:continue
   if f.normal.dot(n)<.87 and dst.materials[k].name.startswith(('boya','jant') if red75 else 'boya'):
    # Avoid picking the edge return or underside of adjacent folds.
    hits=trees[k].find_nearest_range(v,max(.002,rad*.018))
    if hits:p,n,j,d=min(hits,key=lambda h:h[3]+rad*.04*(1-h[1].dot(f.normal)))
   j=bymat[k][j];a,b,c=(verts[i] for i in faces[j])
   ax=b-a;ay=c-a;r=p-a;cross=ax.cross(ay);den=cross.length_squared
   if den<1e-18:continue
   u=r.cross(ay).dot(cross)/den;w=ax.cross(r).dot(cross)/den
   norm=(ns[3*j]*(1-u-w)+ns[3*j+1]*u+ns[3*j+2]*w).normalized()
   if broad and norm.dot(f.normal)<.97:
    # A long triangle should not inherit a steep normal from the seam lip.
    norm=norm.lerp(f.normal,.85).normalized()
   if f.normal.dot(norm)>.53:out[l]=norm
 # Share consistent normals within a smooth fan. Preserve true creases.
 fans=defaultdict(list)
 for f in dst.polygons:
  if not dst.materials[f.material_index].name.startswith('boya'):continue
  for l in f.loop_indices:fans[dst.loops[l].vertex_index].append(l)
 for ids in fans.values():
  if len(ids)<2:continue
  basis=[out[i] for i in ids]
  for l in ids:
   close=[v for v in basis if v.dot(out[l])>.955]
   if close:out[l]=sum(close,Vector()).normalized()
 dst.normals_split_custom_set(out)
def motor(o,target):
 # Separate the near-hood trim so decimation cannot bridge it to the engine block.
 me=o.data
 counts=defaultdict(int)
 for f in me.polygons:counts[f.material_index]+=1
 fixed={k for k,v in counts.items() if v<target*.31}
 if not fixed or sum(counts[k] for k in fixed)>target*.45:return collapse(o,target,'inside')
 combined=bmesh.new()
 for keep in (True,False):
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.material_index in fixed)!=keep],context='FACES')
  m=me.copy();bm.to_mesh(m);bm.free();m.update()
  temp=obj('motor_detail',None,me=m)
  if not keep:collapse(temp,max(30,target-len(combined.faces)),'inside')
  combined.from_mesh(temp.data);bpy.data.objects.remove(temp,do_unlink=True)
 combined.to_mesh(me);combined.free();me.update();illumination(me)
def clearance(items):
 hood=next((o for o,m,w in items if o.name=='kaput'),None)
 motor=next((o for o,m,w in items if o.name=='motor_bolmesi'),None)
 if not hood or not motor:return 0
 h=hood.data;me=motor.data
 vs=[v.co+hood.location for v in h.vertices]
 cover=BVHTree.FromPolygons(vs,[tuple(f.vertices) for f in h.polygons if f.normal.z>.25],all_triangles=True)
 if not cover:return 0
 top=max(v.z for v in vs)+rad;minz=min(v.z for v in vs)-rad*.02
 fixes=set()
 for attempt in range(3):
  moves={}
  for f in me.polygons:
   coords=[me.vertices[i].co+motor.location for i in f.vertices]
   if max(v.z for v in coords)<minz:continue
   for pt in coords+[sum(coords,Vector())/3]+[(a+b)*.5 for a,b in zip(coords,coords[1:]+coords[:1])]:
    hit=cover.ray_cast((pt.x,pt.y,top),(0,0,-1))[0]
    if hit and 0<pt.z-hit.z+rad*.009<rad*.35:
     for i in f.vertices:moves[i]=max(moves.get(i,0),pt.z-hit.z+rad*.009)
  if not moves:break
  for i,d in moves.items():me.vertices[i].co.z-=d
  fixes.update(moves);me.update()
 return len(fixes)
# Twelve equal-camera technical renders: silhouettes, material edges, shading,
# wheel profiles, cabin and hood. BVH cast avoids a dependency on a GPU.
def shot(items,wheel,label):
 vs=[];fs=[];colors=[];groups=[];ns=[]
 def add(o,mat):
  me=o.data;start=len(vs);rot=mat.to_3x3()
  vs.extend(mat@v.co for v in me.vertices)
  fs.extend(tuple(start+j for j in f.vertices) for f in me.polygons)
  ns.extend(rot@c.vector for c in me.corner_normals)
  pallet=[]
  for m in me.materials:
   name=m.name.lower()
   pallet.append((.74 if name.startswith('boya') else .45 if 'rim' in name else .17 if 'tyre' in name else .38 if 'glass' in name else .28 if 'metal' in name else .22))
  colors.extend(pallet[f.material_index] if pallet else .5 for f in me.polygons)
  groups.extend([1 if o.name=='motor_bolmesi' else 2 if o.name=='kaput' else 0]*len(me.polygons))
 bpy.context.view_layer.update()
 for o,m,w in items:
  if o!=wheel:add(o,o.matrix_world)
 for pos in centers:add(wheel,Matrix.Translation(pos)@Matrix.Rotation(math.pi if pos.x<0 else 0,4,'Z'))
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=True)
 a=max(centers,key=lambda p:p.y-p.x*.1);z=Vector((0,0,1));mid=sum(centers,Vector())*.25+z*rad
 front=max(p.y for p in centers);left=min(centers,key=lambda v:v.x-.14*v.y)
 right=max(centers,key=lambda v:v.x+.14*v.y)
 diag=Vector((0,1,0));width=max(v.y for v in vs)-min(v.y for v in vs)
 cams=[(mid,(x,y,.38),width*1.08) for x,y in [(-1,1),(1,-1),(-1,0),(1,0)]]
 cams+=[(pos+z*rad*.32,(sign,.24,.11),rad*2.94) for pos,sign in [(left,-1),(right,1)]]
 cams+=[(Vector((pos.x*.71,front+rad*1.42,pos.z+rad)),(sign*.25,1,1.25),rad*2.5) for pos,sign in [(left,-1),(right,1)]]
 cams+=[(mid+z*rad,(0,1,.45),width*.58),(mid+z*rad,(0,-1,.35),width*.58)]
 cams+=[(mid+z*.98*rad+Vector((sign*rad,0,0)),(0,-1,.16),rad*2.55) for sign in (-1,1)]
 N=80;result=np.zeros((12,N,N,5),np.float32)
 for k,(origin,direction,size) in enumerate(cams):
  d=Vector(direction).normalized();x=z.cross(d).normalized()*size/N;y=d.cross(x)
  root=origin+d*(width if k<10 else .88*rad)-.5*(N-1)*(x+y)
  for j in range(N):
   row=root+y*j
   for i in range(N):
    p,n,q,depth=tree.ray_cast(row+x*i,-d)
    if q is None:continue
    aa,b,c=(vs[ii] for ii in fs[q]);ax=b-aa;ay=c-aa;r=p-aa;cros=ax.cross(ay);den=max(1e-18,cros.length_squared)
    u=r.cross(ay).dot(cros)/den;v=ax.cross(r).dot(cros)/den
    norm=(ns[q*3]*(1-u-v)+ns[q*3+1]*u+ns[q*3+2]*v).normalized()
    result[k,j,i]=(1,depth/size,colors[q],(.5+.5*math.sin(10*norm.z+3*norm.x+norm.y)),groups[q])
 img=bpy.data.images.new('Kontrol',N*4,N*3)
 pixels=np.ones((N*3,N*4,4),dtype=np.float32)
 for k,arr in enumerate(result):
  rgb=arr[:,:,2,None]*(.42+.72*arr[:,:,3,None])*np.array([.72,.87,1])
  pixels[(2-k//4)*N:(3-k//4)*N,(k%4)*N:(k%4+1)*N,:3]=rgb
 img.pixels.foreach_set(pixels.ravel());img.filepath_raw=str(dest/(label+'.png'));img.file_format='PNG';img.save();bpy.data.images.remove(img)
 return result
def diff(a,b):
 delta=np.abs(a-b);mask=(a[:,:,:,0]*b[:,:,:,0])
 pixel=delta[:,:,:,0]+mask*(np.minimum(.55,delta[:,:,:,1]*5)+delta[:,:,:,2]+delta[:,:,:,3]*.32)
 leak=int(np.sum((a[6:8,:,:,4]==2)&(b[6:8,:,:,4]==1)))
 scores=[float(pixel[:4].mean()),float((delta[:4,:,:,3]*mask[:4]).mean()),float(pixel[4:6].mean()),float(pixel[4:6,48:].mean()),float(pixel[6:10].mean()),float(pixel[10:].mean())]
 return round(sum(x*w for x,w in zip(scores,[25,15,17,10,13,20]))+.6*leak,5),leak,[round(x,5) for x in scores]
def optimize(items,wheel,total):
 global stats,wheel_method,lamps44
 stats={};lamps44=[]
 for obj44,_,_ in items:
  if obj44.name.split('.')[0]!='far':continue
  a=np.array([v.co+obj44.location for v in obj44.data.vertices])
  for sign in (-1,1):
   c=a[a[:,0]*sign>0]
   if len(c)<32:continue
   w,d,h=np.ptp(c,0)
   if h and .85<w/h<1.14:lamps44.append(((c.min(0)+c.max(0))*.5,(w+h)/4))
 srcs={o:o.data for o,_,_ in items}
 if not budget or budget>=total:
  return [dict(parca=o.name,adet=m,girdi=len(o.data.polygons),cikti=len(o.data.polygons)) for o,m,w in items],{}
 # Per-vehicle complexity: area, curvature and hard boundaries change allocation.
 weights={}
 for o,m,w in items:
  me=o.data
  area=sum(f.area for f in me.polygons)
  weights[o]=max(.1,area/rad**2)**.24*len(me.polygons)**.54
 profiles=[(1,1,1),(1.18,1.02,1.01),(.94,1.08,1.05),(1.22,1.0,1.07),(1.15,1.09,1.09),(1.09,1.06,1.11),(1,1,1.13),(1.18,1.08,1.08),(1.05,1,1.14),(1.12,1.02,1.03)]
 history=Path.home()/'Library'/'Application Support'/'HirtConverter4'/'profiles.json'
 try:hist={} if 'nohistory' in options else json.loads(history.read_text())
 except:hist={}
 key=('44-'+str(len(items))+'-')+str(round(budget/5000))+'-'+str(sum(o.name.startswith('kapi') for o in srcs))
 prev=hist.get(key,[])
 order=sorted(range(len(profiles)),key=lambda i:-(prev.count(i)))
 n=int(options[options.index('tries')+1]) if 'tries' in options else 10
 n=max(1,min(n,10));history_on='nohistory' not in options
 if not history_on:order=list(range(10))
 if 'profile' in options:
  chosen=int(options[options.index('profile')+1])
  if not 1<=chosen<=10:raise ValueError('Profil 1–10 arası olmalı')
  order=[chosen-1];n=1
 status('V5.0 • Kaynak için 12 teknik görüntü hesaplanıyor')
 ref=shot(items,wheel,'Kaynak')
 methods={};cache={};results=[];best=None
 for attempt,pid in enumerate(order[:n]):
  cabin,wr,body=profiles[pid]
  status(f'V5.0 • Aday {attempt+1}/{n} • Gövde, jant ve kabin')
  fixed={'ic':.109*cabin,'direksiyon':.018*cabin,'teker_kaynak':.052*wr,'motor_bolmesi':.023,'kaput':.05,'cam_on':.024,'alpha':.013,'salonglass':.001}
  factors={'govde':10.7*body,'kapi_sol_on':2.48,'kapi_sag_on':2.48,'kapi_sol_arka':2.26,'kapi_sag_arka':2.26,'bagaj':1.14,'bagaj.001':.24,'tampon_on':2.72,'tampon_arka':1.47}
  dynamic={o:((factors[o.name]**.75)*(weights[o]/9)**.25 if o.name in factors else weights[o]/72) for o in srcs if o.name not in fixed}
  if adaptive43:
   fixed={};dynamic=allocation43(srcs,weights,cabin,wr,body)
   for oo,m,_ in items:
    if oo.name=='dis_panel' and re.search('^motor$|^engine$',layout43['parcalar'].get(next((k for k,x in layout43['parcalar'].items() if x[1]==oo.name),''),[''])[0]):dynamic[oo]*=.28
    if red75:
     if oo.name=='govde':dynamic[oo]*=1.08
    else:
     if oo.name=='govde':dynamic[oo]*=1.28
    dynamic[oo]*=m
  if red75:
   if adaptive43:
    fixed={"teker_kaynak":.067};dynamic.pop(wheel,None)
  denom=sum(dynamic.values());remaining=budget;records=[]
  for o,m,w in sorted(items,key=lambda row:(row[0].name not in fixed,row[0].name=='govde',len(srcs[row[0]].polygons))):
   name=o.name;count=len(srcs[o].polygons)
   if name in fixed:target=round(budget*fixed[name])
   else:
    target=round(remaining*dynamic[o]/max(.00001,denom)/m);denom-=dynamic[o]
   if red75:
    if name=='govde' and adaptive43:target=max(target,int(.105*budget))
   else:
    if name=='govde' and adaptive43:target=max(target,int(.135*budget))
   target=min(count,max(16,target))
   if (o,target) not in cache:
    if o==wheel:wheel_method='Kaynak teker veya tek parça azaltma'
    o.data=srcs[o].copy()
    if count>target:
     if o==wheel and budget<=13500 and adaptive43:collapse(o,target,'tire')
     elif name=='motor_bolmesi':motor(o,target)
     else:reduce_mesh(o,target)
     if name in ('dis_panel','motor_bolmesi','ic','konsol'):limit48(o,target)
     if name=='dis_panel' and len(o.data.polygons)>target*2 and any(x[0] in ('motor','engine') and x[1]==name for x in layout43['parcalar'].values()):
      bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=rad*.025);bm.to_mesh(o.data);bm.free();o.data.update()
      collapse(o,target,'surface')
     if o!=wheel:protect48(o,srcs[o],target)
     if red75:
      if name not in ('motor_bolmesi','teker_kaynak'):restore(srcs[o],o.data)
     else:
      if name!='motor_bolmesi':restore(srcs[o],o.data)
    cache[o,target]=o.data
    if o==wheel:methods[target]=(wheel_method,stats.pop("jant_simetrisi",None))
   o.data=cache[o,target]
   if o==wheel:wheel_method,symmetry=methods[target]
   real=len(o.data.polygons)
   remaining-=real*m
   records.append(dict(parca=name,adet=m,girdi=count,cikti=real))
  if remaining>0 and remaining<150:
   # Spend any remaining budget on bounded improvements, never subdivide for count.
   for oo in [v for v in srcs if v.name in ('direksiyon','alpha','tampon_arka')]:
    if remaining<=1:break
    old=oo.data;oldn=len(old.polygons);oo.data=srcs[oo].copy()
    reduce_mesh(oo,min(len(srcs[oo].polygons),oldn+remaining))
    extra=len(oo.data.polygons)-oldn
    if extra>remaining or extra<=0:oo.data=old;continue
    restore(srcs[oo],oo.data);remaining-=extra
    next(x for x in records if x['parca']==oo.name)['cikti']=len(oo.data.polygons)
  if remaining<0:
   print('BUDGET48',remaining,[(q['parca'],q['cikti']) for q in records],flush=True)
   for ob,mm,_ in items:
    if remaining>=0:break
    if not any(x[1]==ob.name and x[0] in ('motor','engine','enginebay') for x in layout43['parcalar'].values()):continue
    old=len(ob.data.polygons)
    if old<100:continue
    ob.data=ob.data.copy()
    limit48(ob,max(40,old+remaining-2))
    remaining+=old-len(ob.data.polygons)
    next(x for x in records if x['parca']==ob.name)['cikti']=len(ob.data.polygons)
  if remaining<0:
   for o,m,w in sorted(items,key=lambda row:len(row[0].data.polygons),reverse=True):
    if m!=1 or o.name in ('kaput','govde'):continue
    old=len(o.data.polygons)
    if old<=32:continue
    o.data=o.data.copy();collapse(o,max(20,old+remaining-2),'panel')
    protect48(o,srcs[o],max(20,old+remaining-2));restore(srcs[o],o.data);remaining+=old-len(o.data.polygons)
    next(x for x in records if x['parca']==o.name)['cikti']=len(o.data.polygons)
    if remaining>=0:break
  for o in srcs:
   if o.name=='motor_bolmesi':o.data=o.data.copy()
  fix=clearance(items)
  # A long edge collapse can send a vertex below the lowest original engine point.
  for ob,src in srcs.items():
   if ob.name=='motor_bolmesi' and adaptive43:
    bottom=min(v.co.z for v in src.vertices)
    for v in ob.data.vertices:
     if v.co.z<bottom:v.co.z=bottom
    ob.data.update()
  label='Aday-%02d'%(pid+1)
  score,leak,detail=diff(ref,shot(items,wheel,label))
  score+=sum(float(o.data.get("sapma48",0)) for o in srcs)*2
  loss=graphic_loss43(srcs)
  if adaptive43:score=round(score+loss*1.8,5)
  record=dict(grafik_alan_farki=loss,profil=pid+1,hata=score,kaput_tasma=leak,ucgen=budget-remaining,olcum=detail,duzeltme=fix)
  print(record,flush=True);results.append(record)
  if remaining>=0 and (best is None or score<best[0]):best=(score,pid,records,{o:o.data for o in srcs},wheel_method,symmetry)
 if best is None:raise ValueError('Bu bütçe için daha yüksek bir hedef gerekli.')
 for o in srcs:o.data=best[3][o]
 wheel_method=best[4]
 if best[5]:stats["jant_simetrisi"]=best[5]
 if "eş açılı" in wheel_method:finish42(wheel.data)
 stats.update(adaylar=results,secilen=best[1]+1,olcumler=['siluet ve derinlik','yansıma','jant','çamurluk','dış detay','kabin'],gecmis=prev)
 status("V5.0 • Boyalı panellerin yüzey normalleri eşleştiriliyor…")
 for o,source in srcs.items():
  if o.name!="motor_bolmesi":fit_clearcoat(source,o.data)
 if 'bake' in options:bake(srcs,wheel)
 if history_on:
  try:
   hist[key]=(prev+[best[1]])[-20:];history.parent.mkdir(exist_ok=True,parents=True);temp=history.with_suffix('.'+str(os.getpid())+'.tmp');temp.write_text(json.dumps(hist));temp.replace(history)
  except Exception:warnings.append('Profil geçmişi yazılamadı.')
 return best[2],stats
def bake(srcs,wheel):
 # Keep the original diffuse UVs intact. Untextured paint gets a unique
 # UV atlas. The high-poly shells are separated to prevent neighbour bleed.
 status('V5.0 • Orijinal boyalı panellerden teğet uzayında normal haritası')
 lowV=[];lowF=[];lowN=[];highV=[];highF=[];highN=[];index=[];paints=set()
 for i,(o,source) in enumerate(srcs.items()):
  if o==wheel:continue
  for me,vs,fs,ns in [(o.data,lowV,lowF,lowN),(source,highV,highF,highN)]:
   mapping={}
   valid={j for j,m in enumerate(me.materials) if flat43(m)}
   if not valid:continue
   shift=Vector((i*25*rad,0,0))
   for f in me.polygons:
    if f.material_index not in valid:continue
    tri=[]
    for k in f.loop_indices:
     v=me.loops[k].vertex_index
     if v not in mapping:mapping[v]=len(vs);vs.append(me.vertices[v].co+shift)
     tri.append(mapping[v]);ns.append(tuple(me.corner_normals[k].vector))
     if me==o.data:index.append((me,k))
    fs.append(tri)
    if me==o.data:paints.add(me.materials[f.material_index])
 if not lowF or not highF:
  warnings.append('Düz boyalı yüzey bulunmadı. Doku UV’leri korundu.');return
 def shell(v,f,n):
  m=bpy.data.meshes.new('Yuzey');m.from_pydata(v,[],f);m.update()
  m.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool));m.normals_split_custom_set(n)
  return obj('Atlas',None,me=m)
 high=shell(highV,highF,highN);low=shell(lowV,lowF,lowN)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1
 bpy.ops.object.select_all(action='DESELECT');low.select_set(True);bpy.context.view_layer.objects.active=low
 low.data.uv_layers.new()
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.uv.smart_project(angle_limit=1.06,island_margin=.002,scale_to_bounds=True)
 bpy.ops.object.mode_set(mode='OBJECT')
 mat=bpy.data.materials.new('Bake');mat.use_nodes=True;low.data.materials.append(mat)
 if red75:
  img=bpy.data.images.new('Gövde normal',width=2048,height=2048,alpha=False,float_buffer=True)
 else:
  img=bpy.data.images.new('Gövde normal',width=1024,height=1024,alpha=False,float_buffer=True)
 img.colorspace_settings.name='Non-Color'
 tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img;mat.node_tree.nodes.active=tex
 high.select_set(True)
 bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT',margin=4,margin_type='EXTEND',use_selected_to_active=True,cage_extrusion=.018*rad,max_ray_distance=.05*rad,use_clear=True)
 if red75:
  data=np.empty(2048*2048*4,np.float32);img.pixels.foreach_get(data);data=data.reshape(-1,4)
 else:
  data=np.empty(1024*1024*4,np.float32);img.pixels.foreach_get(data);data=data.reshape(-1,4)
 # Reject backface hits, soften steep outliers instead of baking new dark seams.
 xy=data[:,:2]-.5
 xy[data[:,2]<.88]=0
 xy*=np.minimum(1,.095/np.maximum(1e-6,np.linalg.norm(xy,axis=1)))[:,None]
 data[:,:2]=xy+.5;data[:,2]=.5+np.sqrt(.25-np.sum(xy*xy,axis=1));data[:,3]=1
 stats['normal_texels']=int((np.linalg.norm(xy,axis=1)>.005).sum())
 img.pixels.foreach_set(data.ravel());img.update()
 (dest/'Textures').mkdir(exist_ok=True)
 path=str(dest/'Textures'/'V4_Panel_Normal.png')
 img.filepath_raw=path;img.file_format='PNG';img.save()
 normal=bpy.data.images.load(path);normal.colorspace_settings.name='Non-Color'
 uvs=low.data.uv_layers.active.data
 for j,(me,k) in enumerate(index):
  layer=me.uv_layers.active or me.uv_layers.new()
  layer.data[k].uv=uvs[j].uv
 for m in paints:
  m.name='boya_atlas'
  tree=m.node_tree;bs=tree.nodes.get('Principled BSDF')
  tex=tree.nodes.new('ShaderNodeTexImage');tex.image=normal;tex.location=(-660,-240)
  node=tree.nodes.new('ShaderNodeNormalMap');node.inputs['Strength'].default_value=.48;node.location=(-290,-230)
  tree.links.new(tex.outputs['Color'],node.inputs['Color']);tree.links.new(node.outputs['Normal'],bs.inputs['Normal'])
 for o in (low,high):bpy.data.objects.remove(o,do_unlink=True)
 stats['normal_map']='Textures/V4_Panel_Normal.png'
def fit_clearcoat(src,dst):
 # Fit a continuous normal field to the ORIGINAL panel interiors. Sample away
 # from rolled edges, where the nearest source triangle can be the return lip.
 mats={j for j,m in enumerate(dst.materials) if m and m.name.startswith("boya")}
 if not mats or src==dst or len(src.polygons)==len(dst.polygons):return
 ident=[f.index for f in src.polygons if f.material_index in mats]
 if not ident:return
 sv=[v.co.copy() for v in src.vertices]
 faces=[tuple(src.polygons[i].vertices) for i in ident]
 tree=BVHTree.FromPolygons(sv,faces,all_triangles=True)
 sn=[n.vector.copy() for n in src.corner_normals]
 normals=[n.vector.copy() for n in dst.corner_normals]
 groups=defaultdict(list);units=[];members=[];ids=[];weights=[];refs=[];areas=[]
 def project(v,normal):
  p,n,q,d=tree.find_nearest(v)
  if q==None or d>rad*.05:return None
  if n.dot(normal)<.89:
   choices=tree.find_nearest_range(v,d+rad*.012)
   if choices:p,n,q,d=min(choices,key=lambda h:h[3]+rad*.065*(1-h[1].dot(normal)))
  if n.dot(normal)<.75:return None
  a,b,c=[sv[j] for j in faces[q]]
  x=b-a;y=c-a;r=p-a;z=x.cross(y);den=z.length_squared
  if den<1e-18:return None
  u=r.cross(y).dot(z)/den;w=x.cross(r).dot(z)/den
  j=ident[q]*3
  val=(sn[j]*(1-u-w)+sn[j+1]*u+sn[j+2]*w).normalized()
  return val if val.dot(normal)>.87 else n
 samples=[(.333333,.333333,.333334),(.74,.13,.13),(.13,.74,.13),(.13,.13,.74),(.45,.45,.1),(.1,.45,.45),(.45,.1,.45)]
 for f in dst.polygons:
  if f.material_index not in mats or f.area<1.e-10:continue
  vs=[dst.vertices[i].co for i in f.vertices];n=f.normal.copy();ix=[]
  for j,l in zip(f.vertices,f.loop_indices):
   k=next((i for i in groups[j] if units[i].dot(n)>.948),None)
   if k==None:
    k=len(units);units.append(n);members.append([]);groups[j].append(k)
   members[k].append(l);ix.append(k)
  for bary in samples:
   val=project(vs[0]*bary[0]+vs[1]*bary[1]+vs[2]*bary[2],n)
   if val==None:continue
   ids.append(ix);weights.append(bary);refs.append(val[:]);areas.append(f.area**.78)
 if not ids:return
 # Robust weighted least squares in three channels. Endpoints shared by
 # adjoining triangles are solved together. Keep sharp crease fans separate.
 ids=np.asarray(ids);w=np.array(weights);target=np.array(refs);area=np.array(areas)
 size=len(units);out=np.array([v[:] for v in units])
 def accum(x):
  return np.column_stack([np.bincount(ids.ravel(),(w*x[:,j,None]).ravel(),minlength=size) for j in range(3)])
 for t in range(13):
  residual=target-np.einsum('ij,ijk->ik',w,out[ids])
  trust=area*np.minimum(1,.054/np.maximum(1e-8,np.linalg.norm(residual,axis=1)))
  mass=np.bincount(ids.ravel(),(w*trust[:,None]).ravel(),minlength=size)
  out+=accum(residual*trust[:,None])/np.maximum(mass[:,None],1e-15)
  out/=np.maximum(np.linalg.norm(out,axis=1)[:,None],1e-9)
 for k,ls in enumerate(members):
  if mass[k]>1e-9:
   v=Vector(out[k])
   for l in ls:normals[l]=v
 dst.normals_split_custom_set(normals)
