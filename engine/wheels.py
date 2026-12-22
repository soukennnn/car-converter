from mathutils import Matrix
def radius42(v):return math.hypot(v.y,v.z)
def angle42(v):return math.atan2(v.z,v.y)
def spin42(x,r,a):return Vector((x,r*math.cos(a),r*math.sin(a)))
def tyre42(me,goal):
 global wheel_method
 if goal<400 or not me.uv_layers or len(me.polygons)<goal:return False
 vs=[v.co.copy() for v in me.vertices];fs=[tuple(f.vertices) for f in me.polygons]
 uv=[l.uv.copy() for l in me.uv_layers.active.data]
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=True)
 # Group coaxial rings using both radius and axle depth, excluding little trim pieces.
 groups=[]
 for v in vs:
  q=Vector((v.x,radius42(v)))
  group=next((g for g in groups if (q-g[0]).length<.002*rad),None)
  if group is None:groups.append([q])
  else:group.append(q)
  if len(groups)>110:return False
 rings=[sum(g,Vector((0,0)))/len(g) for g in groups if len(g)>=16]
 if len(rings)<7:return False
 top=max(r.y for r in rings)
 a=sorted((r for r in rings if r.x>0),key=lambda q:q.y)
 b=sorted((r for r in rings if r.x<0),key=lambda q:q.y)
 if len(a)<4 or len(b)<3 or min(a[-1].y,b[-1].y)<.99*top or abs(rad-top)>.01*rad:return False
 # Most segments are on the tread and the visible shoulder. Sparse loops at the back.
 profile=[a[0],max(a[1:-2],key=lambda r:r.x),min(a[2:-1],key=lambda r:abs(r.y/top-.932)),a[-1],b[-1],min(b[1:-1],key=lambda r:abs(r.y/top-.91)),b[0]]
 if adaptive43:
  a=[v for v in a if v.x>rad*.02];b=[v for v in b if v.x<-rad*.02]
  if len(a)<4 or len(b)<3:return False
  mid=max(a[:-1],key=lambda v:v.x)
  profile=[a[0],mid,min(a[1:-1],key=lambda v:abs(v.y/top-.977)),a[-1],b[-1],min(b[1:-1],key=lambda v:abs(v.y/top-.947)),b[0]]
  if profile[1].y>=profile[2].y:return False
 if any((a-b).length<rad*.003 for a,b in zip(profile,profile[1:])):return False
 counts=[max(20,round(goal*t/656/4)*4) for t in (60,48,48,80,80,28,28)]
 while counts[0]+counts[-1]+2*sum(counts[1:-1])>goal:counts[0]-=1
 if min(counts)<16:return False
 coords=[];faces=[];sample=[]
 for j,((x,r),count) in enumerate(zip(profile,counts)):
  start=len(coords)
  for i in range(count):
   angle=math.tau*i/count
   # Match the ideal radius at the mean of vertex and chord midpoint.
   rr=r*2/(1+math.cos(math.pi/count)) if j in (3,4) else r
   coords.append(spin42(x,rr,angle));sample.append(spin42(x,r,angle))
  if not j:continue
  m=counts[j-1];n=count;i=h=0
  while i<m or h<n:
   u=start-m+i%m;v=start+h%n
   if (i+1)*n<=(h+1)*m:
    faces.append((u,v,start-m+(i+1)%m));i+=1
   else:
    faces.append((u,v,start+(h+1)%n));h+=1
 mi=me.polygons[0].material_index;me.clear_geometry();me.from_pydata(coords,[],faces);me.update()
 layer=me.uv_layers.active or me.uv_layers.new()
 for f in me.polygons:
  f.material_index=mi
  for k in f.loop_indices:
   p=sample[me.loops[k].vertex_index]
   q,n,ix,d=tree.find_nearest(p.lerp(f.center,.045))
   i,j,h=fs[ix];a,b,c=vs[i],vs[j],vs[h]
   ab=b-a;ac=c-a;ap=p-a;t=ab.cross(ac);den=max(1e-22,t.length_squared)
   v=ap.cross(ac).dot(t)/den;w=ab.cross(ap).dot(t)/den
   layer.data[k].uv=uv[3*ix]*(1-v-w)+uv[3*ix+1]*v+uv[3*ix+2]*w
 me.update()
 wheel_method='V4.5 • Lastik halkaları '+ '/'.join(map(str,counts))
 return True

def radial42(tmp,target):
 global wheel_method
 if target<740:return False
 me=tmp.data;vs=[v.co.copy() for v in me.vertices]
 tree=KDTree(len(vs))
 for i,v in enumerate(vs):tree.insert(v,i)
 tree.balance()
 pts=[v for v in vs if v.x>0 and .24*rad<radius42(v)<.60*rad]
 if len(pts)<60:return False
 n=0
 for repeat in [5,6,7,8,10,12,4]:
  rot=Matrix.Rotation(math.tau/repeat,3,'X')
  if sum(tree.find(rot@v)[2]<rad*.0018 for v in pts)>.96*len(pts):n=repeat;break
 if n==0:return False
 step=math.tau/n
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=rad*.0003)
 # Pick two radial seams on a real line of vertices, away from the spokes.
 angles=[angle42(v.co)%math.tau for v in bm.verts if v.co.x>0]
 score=collections.Counter(round(a*180/math.pi,0) for a in angles)
 choices=[]
 for deg,num in score.most_common(50):
  a=math.radians(deg);dist=lambda v:abs((angle42(v)-a+math.pi)%math.tau-math.pi)
  if any(dist(v)<step*.118 for v in pts if radius42(v)>.34*rad):continue
  other=score[round((deg+360/n)%360)]
  if min(num,other)>10:choices.append((min(num,other),-abs(a+step*.5-math.pi*.5),a))
 if not choices:bm.free();return False
 start=max(choices)[2]
 rel=lambda p:(angle42(p)-start+step*.5)%math.tau-step*.5
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if not 0<=rel(f.calc_center_median())<step],context='FACES')
 if not bm.faces:bm.free();return False
 # Register the two radial cut edges by axial position and radius.
 ends=[[],[]]
 for v in bm.verts:
  if not v.is_boundary:continue
  a=rel(v.co);side=int(a>step*.5)
  if abs(a-step*side)<step*(.04 if v.co.x<0 else .006):ends[side].append(v)
 if len(ends[0])!=len(ends[1]) or len(ends[0])<5:bm.free();return False
 pairs=[]
 for u in ends[0]:
  v=min(ends[1],key=lambda v:abs(v.co.x-u.co.x)+abs(radius42(v.co)-radius42(u.co)))
  ends[1].remove(v)
  if abs(v.co.x-u.co.x)+abs(radius42(v.co)-radius42(u.co))>rad*.004:bm.free();return False
  x=(v.co.x+u.co.x)*.5;r=(radius42(v.co)+radius42(u.co))*.5
  u.co=spin42(x,r,start);v.co=spin42(x,r,start+step);pairs.append((u,v))
 # Find the inner edge of the machined rim face by its UV split.
 uv=bm.loops.layers.uv.active
 peak=max(v.co.x for v in bm.verts)
 outer=max(radius42(v.co) for v in bm.verts if v.co.x>0)
 seam=[]
 if uv:
  for v in bm.verts:
   if v.co.x<peak*.95 or not .9*outer<radius42(v.co)<outer*.983:continue
   tex=[l[uv].uv for l in v.link_loops]
   if tex and max((t-tex[0]).length for t in tex)>.08:seam.append(v)
 # Give the inner lip regular angular support.
 # Coaxial rings behind the front flange. Make the inside barrel circular too.
 shoulder=[v for v in bm.verts if peak*.55<v.co.x<peak*.86 and .72*outer<radius42(v.co)<.89*outer]
 if shoulder:
  throat=min(radius42(v.co) for v in shoulder)
  row=[v for v in shoulder if radius42(v.co)<throat+.002*rad]
  if len(row)>=7:
   xref=max(v.co.x for v in row);row=[v for v in row if v.co.x>xref-.002*rad];seam.extend(row)
 # Hold the inner edge of the spun barrel where light falls off.
 if len(seam)>8:
  shoulder=[v for v in bm.verts if peak*.85<v.co.x<peak*.986 and .846*outer<radius42(v.co)<.912*outer]
  if shoulder:
   level=collections.Counter(round(radius42(v.co)/outer*400) for v in shoulder).most_common(1)[0][0]
   if len(shoulder)>6:seam.extend(v for v in shoulder if abs(radius42(v.co)/outer*400-level)<.56)
 # Pare redundant seam vertices in matched pairs.
 for u,v in list(pairs):
  def chord(e):
   q=[l.other_vert(e).co for l in e.link_edges if l.is_boundary]
   if len(q)!=2:return 9
   return (q[0]-e.co).cross(q[1]-e.co).length/max(.000001,(q[1]-q[0]).length)/rad
  if u not in seam and v not in seam and max(chord(u),chord(v))<.014 and len(pairs)>9:
   pairs.remove((u,v));bmesh.ops.dissolve_verts(bm,verts=[u,v],use_face_split=False)
 bmesh.ops.triangulate(bm,faces=list(bm.faces))
 bm.verts.index_update()
 pins=[v.index for pair in pairs for v in pair]
 outer=max(radius42(v.co) for v in bm.verts if v.co.x>0)
 lip=[v for v in bm.verts if v.co.x>0 and radius42(v.co)>outer-rad*.0015]
 if len(lip)<7:bm.free();return False
 for v in lip:v.co=spin42(max(v.co.x,peak*.996),outer,angle42(v.co))
 pins+=[v.index for v in lip]+[v.index for v in seam if v.is_valid]

 sector=me.copy();bm.to_mesh(sector);bm.free();sector.update()
 tmp.data=sector
 group=tmp.vertex_groups.new(name='Sector')
 group.add(list(range(len(sector.vertices))),1.,'REPLACE')
 group.add(pins,0.,'REPLACE')
 mod=tmp.modifiers.new('Radial','DECIMATE');mod.vertex_group=group.name;mod.vertex_group_factor=.25;mod.use_collapse_triangulate=True
 mod.ratio=(target//n)/len(sector.polygons)
 dg=bpy.context.evaluated_depsgraph_get();dg.update()
 part=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 tmp.modifiers.clear();tmp.vertex_groups.remove(group);tmp.data=me
 if len(part.polygons)*n>target+1 or len(part.polygons)*n<.92*target:return False
 out=bmesh.new()
 for i in range(n):
  out.verts.index_update();size=len(out.verts);out.from_mesh(part);out.verts.index_update()
  bmesh.ops.transform(out,verts=[v for v in out.verts if v.index>=size],matrix=Matrix.Rotation(step*i,4,'X'))
 before=len(out.verts)
 bmesh.ops.remove_doubles(out,verts=list(out.verts),dist=rad*.0001)
 if before-len(out.verts)<len(pairs)*n:out.free();return False
 print('RIM',start,n,len(pins),len(part.polygons),len(out.faces),len([e for e in out.edges if e.is_boundary]),flush=True)
 # Set the circular outer lip slightly proud of the tyre bead.
 for v in out.verts:
  if radius42(v.co)>outer*.985 and v.co.x>peak*.8:v.co=spin42(peak*.996,outer,angle42(v.co))
 # Pad the centre badge against buried return edges.
 # Prevent interpolating across unrelated islands on decimated metal surfaces.
 if me.uv_layers and seam:
  srcvs=[v.co.copy() for v in me.vertices];srcfs=[tuple(f.vertices) for f in me.polygons]
  srcuv=[l.uv.copy() for l in me.uv_layers.active.data]
  hit=BVHTree.FromPolygons(srcvs,srcfs,all_triangles=True)
  out.normal_update();uv=out.loops.layers.uv.active
  bright=[]
  for f in out.faces:
   mid=f.calc_center_median()
   use=mid.x>peak*.92 and radius42(mid)>outer*.93
   if not use and max((l[uv].uv-f.loops[0][uv].uv).length for l in f.loops)<.21:continue
   q,hitNormal,j,d=hit.find_nearest(mid)
   if j==None:continue
   a,b,c=[srcvs[k] for k in srcfs[j]]
   ax=b-a;ay=c-a;cr=ax.cross(ay);den=max(cr.length_squared,1e-20);ap=q-a
   r=ap.cross(ay).dot(cr)/den;t=ax.cross(ap).dot(cr)/den
   tex=srcuv[3*j]*(1-r-t)+srcuv[3*j+1]*r+srcuv[3*j+2]*t
   if use and f.normal.x>.89 and min(radius42(v.co) for v in f.verts)>.93*outer:bright.append((f,tex))
   for l in f.loops:l[uv].uv=tex
  if bright:
   # A single swatch from the lip avoids cross-island streaks.
   f0,albedo=min(bright,key=lambda p:abs(radius42(p[0].calc_center_median())/outer-.966))
   for f,_ in bright:
    for l in f.loops:l[uv].uv=albedo
 out.to_mesh(me);out.free();me.update()
 stats['jant_simetrisi']=n
 wheel_method+=f' • {n} eş açılı jant sektörü'
 return True
import collections

def finish42(me):
 ns=[n.vector.copy() for n in me.corner_normals]
 mats=[m.name.lower() for m in me.materials]
 rim={i for i,m in enumerate(mats) if 'rim' in m or 'jant' in m}
 tyre={i for i,m in enumerate(mats) if 'tyre' in m or 'lastik' in m or 'tire' in m}
 if not rim or not tyre:return
 rimverts={me.vertices[j] for f in me.polygons if f.material_index in rim for j in f.vertices}
 if not rimverts:return
 peak=max(v.co.x for v in rimverts)
 r=max(radius42(v.co) for v in rimverts if v.co.x>0)
 rings=defaultdict(list)
 for f in me.polygons:
  if f.material_index not in rim|tyre:continue
  for j in f.loop_indices:
   p=me.vertices[me.loops[j].vertex_index].co
   radial=Vector((0,p.y,p.z)).normalized()
   if f.material_index in tyre:
    key=round(p.x/rad*1000),round(radius42(p)/rad*1000)
    rings[key].append((j,radial,ns[j].x,ns[j].dot(radial)))
   elif f.normal.x>.82 and p.x>peak*.92 and radius42(p)>r*.895 and f.center.x>.92*peak:
    ns[j]=(Vector((1,0,0))+.028*radial).normalized()
   elif radius42(p)>.73*r and radial.dot(f.normal)<-.7 and radius42(f.center)>r*.74:
    ns[j]=(-radial+Vector((.12,0,0))).normalized()
   elif f.normal.x>.86 and .38*r<radius42(f.center)<.87*r and p.x>peak*.66:
    ns[j]=(Vector((1,0,0))-radial*max(0,min(.63,(.74-radius42(p)/r)*1.7))).normalized()
 for row in rings.values():
  if len(row)<20:continue
  x=sum(i[2] for i in row)/len(row);y=sum(i[3] for i in row)/len(row)
  for j,vec,_,_ in row:ns[j]=(Vector((x,0,0))+y*vec).normalized()
 me.normals_split_custom_set(ns)
