"""V4.5. Geometry guards, editable sign faces and shared material pages."""
import collections,zlib
from pathlib import Path
def parts44(me):
 # Use a virtual position weld so UV splits do not break the component test.
 labels=[tuple(round(a,5) for a in v.co) for v in me.vertices]
 edges=defaultdict(list)
 for f in me.polygons:
  for i in f.vertices:edges[labels[i]].append(f.index)
 left=set(range(len(me.polygons)))
 while left:
  stack=[left.pop()];res=[]
  while stack:
   i=stack.pop();res.append(i)
   for j in me.polygons[i].vertices:
    for q in edges.pop(labels[j],[]):
     if q in left:left.remove(q);stack.append(q)
  yield res

def cluster44(ob,target,mode):
 k=ob.name.split('.')[0]
 if k not in ('bagaj','bagaj_yan','bagaj_sag','far','kapi_sol_on','kapi_sag_on') or target<650:return False
 me=ob.data;held=set();side=k.startswith('kapi')
 pts=np.array([v.co[:] for v in me.vertices]);axis=np.abs(pts[:,0]+ob.location.x)
 outer=np.median(axis)+.16*rad
 for fs in parts44(me):
  if len(fs)<24:continue
  ix=list({j for i in fs for j in me.polygons[i].vertices})
  a=pts[ix];w,d,h=np.ptp(a,0)
  mid=(a.min(0)+a.max(0))*.5
  if side:
   # The mirror support is a small separate island. Save it from collapsing into a spike.
   if axis[ix].mean()>outer and .18*rad<w<.85*rad and .13*rad<d<.8*rad and .2*rad<h<.62*rad and d<w*.85:
    held.update(fs)
  elif h>0 and .925<w/h<1.075:
   if k=='far' and .26*rad<w<.94*rad and len(fs)<=230 and d<.5*w:held.update(fs)
   if k.startswith('bagaj') and 1.2*rad<w<2.65*rad and d<.55*w and mid[1]<pts[:,1].min()+.58*rad:held.update(fs)
 if not held or len(held)>target*(.67 if not side else .4):return False
 def split(keep):
  bm=bmesh.new();bm.from_mesh(me)
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.index in held)!=keep],context='FACES')
  mesh=me.copy();bm.to_mesh(mesh);bm.free();mesh.update();return mesh
 saved=split(True);ob.data=split(False)
 protected43(ob,target-len(saved.polygons),mode)
 bm=bmesh.new();bm.from_mesh(ob.data);bm.from_mesh(saved);bm.to_mesh(ob.data);bm.free();ob.data.update()
 return True

def steering44(o):
 # Replace a raised central insignia and its ring by a blank circular insert.
 me=o.data;pts=np.array([v.co[:] for v in me.vertices]);span=np.ptp(pts,axis=0)
 size=max(span[0],span[2]);cx,_,cz=(pts.max(0)+pts.min(0))*.5
 groups=[]
 for fs in parts44(me):
  if len(fs)<4:continue
  ix=list({j for i in fs for j in me.polygons[i].vertices});a=pts[ix]
  w,d,h=np.ptp(a,0);mid=(a.max(0)+a.min(0))*.5
  if .048*size<w<.23*size and .045*size<h<.23*size and abs(mid[0]-cx)<size*.04 and abs(mid[2]-cz)<size*.065 and d<w*.8:
   groups.append((w,fs,a))
 if not groups:return
 groups.sort(key=lambda q:-q[0]);w,fs,a=groups[0]
 if not .8<w/max(np.ptp(a[:,2]),1e-7)<1.26:return
 c=(a.max(0)+a.min(0))*.5
 ids={i for _,q,b in groups if np.linalg.norm(b.mean(0)-c)<.52*w for i in q}
 if not 12<=len(ids)<=256:return
 _,_,basis=np.linalg.svd(a-c,full_matrices=False)
 n=Vector(basis[-1]);n.negate() if n.y>0 else None
 if abs(n.y)<.55:return
 right=Vector((1,0,0));up=n.cross(right).normalized();right=up.cross(n)
 center=Vector(c)+n*(.067*w)
 bm=bmesh.new();bm.from_mesh(me)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index in ids],context='FACES')
 mark=plain44('logo_direksiyon');idx=len(me.materials);me.materials.append(mark)
 num=len(ids);hub=bm.verts.new(center)
 rim=[bm.verts.new(center+float(.51*w)*(right*math.cos(i*math.tau/num)+up*math.sin(i*math.tau/num))) for i in range(num)]
 for i in range(num):bm.faces.new([hub,rim[i-1],rim[i]]).material_index=idx
 bm.to_mesh(me);bm.free();me.update()

def plain44(tag):
 if tag in solids44:return solids44[tag]
 m=bpy.data.materials.new(tag);solids44[tag]=m
 m.use_nodes=True;m.diffuse_color=(1,1,1,1)
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(1,1,1,1);b.inputs['Roughness'].default_value=.45
 return m
def photo44(m):
 for n in m.node_tree.nodes:
  if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name!='Non-Color':return n.image
 return None
def signs44(o):
 me=o.data;groups=defaultdict(list);wheel=o.name.startswith('lastik_')
 if o.name=='direksiyon':steering44(o)
 names=[]
 for m in me.materials:
  im=photo44(m)
  names.append((m.name+' '+(Path(im.filepath).stem if im else '')).lower())
 for f in me.polygons:
  key=names[f.material_index];p=f.center if wheel else o.matrix_world@f.center
  x,y,z=p
  if re.search('mperf[o]?r?mance|plateholder|license_trim',key):tag='cerceve'
  elif 'logo_direksiyon' in key:tag='logo_direksiyon'
  elif re.search('license|licence|plaka|plate|nomer|numplate|matricula|kennzeichen|numbsign',key) and 'template' not in key:
   tag='cerceve' if re.search('frame|border|holder|ramka|cerceve|trim',key) else ('plaka_on' if y>0 else 'plaka_arka')
  elif (re.search('brabus|emblem|insignia|badge|logo|doortag|marque|wordmark|brandmark',key) and not re.search('int_badge|interior|instrument|gauge|dial|switch|buttons',key)) or ('details' in key and (wheel and radius42(p)<rad*.205 or not wheel and abs(x)<.26*rad and abs(y)>rad*4.7)):
   if wheel:tag='logo_jant'
   elif o.name=='direksiyon':tag='logo_direksiyon'
   elif o.name=='kaput':tag='logo_kaput'
   elif abs(x)<rad*.56 and y>3*rad and o.name!='motor_bolmesi':tag='logo_on'
   elif abs(x)<rad*.80 and y<-3*rad:tag='logo_arka'
   else:tag='logo_detay'
  else:continue
  groups[tag].append(f.index)
 # Backstop for unnamed but separately textured rectangular front/rear plate faces.
 bymat=defaultdict(list)
 for f in me.polygons:
  if not wheel and not re.search('plate|licen|plaka|nomer|badge|emblem|logo|lamp|light|display|glass|grill|brabus',names[f.material_index]):bymat[f.material_index].append(f)
 for ix,fs in bymat.items():
  if not 2<=len(fs)<=180 or not photo44(me.materials[ix]):continue
  for sign in (-1,1):
   subset=[f for f in fs if (o.matrix_world@f.center).y*sign>rad*3.3]
   if not subset:continue
   a=np.array([o.matrix_world@me.vertices[i].co for f in subset for i in f.vertices])
   w,d,h=np.ptp(a,0)
   if rad*.58<w<rad*1.9 and .13*rad<h<.7*rad and 1.65<w/h<6.6 and d<.48*h and abs(a.mean(0)[0])<rad and sum(f.area for f in subset)>.74*w*h:
    groups['plaka_on' if sign==1 else 'plaka_arka'].extend(f.index for f in subset)
 layered=set()
 # Some authors stack separate printed digits over a full, textured blank.
 # Expose only the full rectangle to Unity. Keep the old decal on the backing.
 for tag,sign in [('plaka_on',1),('plaka_arka',-1)]:
  if not groups.get(tag):continue
  chunks44=defaultdict(list)
  for i in groups[tag]:chunks44[me.polygons[i].material_index].append(i)
  if len(chunks44)<2:continue
  full=max(chunks44.values(),key=lambda fs:sum(me.polygons[i].area for i in fs))
  if len(full)!=2:continue
  a=np.array([o.matrix_world@me.vertices[j].co for i in full for j in me.polygons[i].vertices])
  lo,hi=a.min(0),a.max(0);margin=rad*.04
  for subset in chunks44.values():
   if subset==full:continue
   b=np.array([o.matrix_world@me.vertices[j].co for i in subset for j in me.polygons[i].vertices])
   if np.all(b>=lo-margin) and np.all(b<=hi+margin):
    for i in subset:groups[tag].remove(i)
    groups['cerceve'].extend(subset);layered.add(tag)
 # A textured frame can be a full transparent plane. Restore a physical rim
 # by placing the white plate slightly proud of the blank backing.
 if 'cerceve' in groups:
  for tag,direction in [('plaka_on',1),('plaka_arka',-1)]:
   if not groups.get(tag):continue
   ids={v for i in groups[tag] for v in me.polygons[i].vertices}
   a=np.array([o.matrix_world@me.vertices[j].co for j in sorted(ids)])
   c=(a.min(0)+a.max(0))*.5
   w,d,h=np.ptp(a,0)
   if w<=0 or h<=0:continue
   frame=[o.matrix_world@me.vertices[v].co for i in groups['cerceve'] for v in me.polygons[i].vertices]
   frame=[v for v in frame if abs(v.x-c[0])<w*.65 and abs(v.z-c[2])<h*.8 and abs(v.y-c[1])<h*.32]
   if not frame:continue
   slope=np.linalg.lstsq(np.column_stack((a[:,0]-c[0],a[:,2]-c[2],np.ones(len(a)))),a[:,1],rcond=None)[0]
   gap=max(direction*(v.y-np.dot(slope,[v.x-c[0],v.z-c[2],1])) for v in frame)+rad*.0025
   if tag not in layered:gap=max(direction*(v.y-c[1]) for v in frame)+rad*.0025
   if not 0<gap<h*.26:continue
   inv=o.matrix_world.inverted()
   for j,v in zip(sorted(ids),a):
    v[1]+=gap*direction;v[0]=c[0]+.98*(v[0]-c[0]);v[2]=c[2]+.94*(v[2]-c[2])
    me.vertices[j].co=inv@Vector(v)
 # Join stacked lettering quads into one continuous rear insert.
 if o.name.startswith('bagaj') and len(groups.get('logo_arka',[]))==4:
  ids=groups['logo_arka'];quads=[]
  for pair in (ids[:2],ids[2:]):
   vs={v for i in pair for v in me.polygons[i].vertices}
   if len(vs)!=4:break
   quads.append(vs)
  if len(quads)==2 and quads[0].isdisjoint(quads[1]):
   xyz=np.array([me.vertices[i].co for i in set.union(*quads)])
   w,d,h=np.ptp(xyz,0)
   if w>1.8*h and d<h*.15:
    lo=xyz.min(0);hi=xyz.max(0)
    quads.sort(key=lambda vs:sum(me.vertices[i].co.z for i in vs))
    for j,vs in enumerate(quads):
     mid=np.mean([me.vertices[i].co for i in vs],axis=0)
     for i in vs:
      v=me.vertices[i].co
      v.x=hi[0] if v.x>mid[0] else lo[0]
      v.z=lo[2]+h*(j+int(v.z>mid[2]))*.5
      v.y=lo[1]-.001*rad
 layer=me.uv_layers.active or me.uv_layers.new()
 for tag,faces in groups.items():
  if tag=='logo_on' and len(faces)>=32:
   # Raise thin edges of a round badge clear of its socket.
   vs={i for j in faces for i in me.polygons[j].vertices}
   a=np.array([me.vertices[i].co for i in vs]);w,d,h=np.ptp(a,0)
   if h>0 and .93<w/h<1.07 and d<h*.20 and not any(i in vs for f in me.polygons if f.index not in faces for i in f.vertices):
    c=(a.max(0)+a.min(0))*.5
    for i in vs:
     v=me.vertices[i].co
     q=math.hypot(v.x-c[0],v.z-c[2])/max(.00001,w*.5)
     v.y=float(a[:,1].max()+.004*h-.022*h*q*q)
  mat=plain44(tag)
  if tag=='cerceve':
   mat.diffuse_color=(.012,.012,.012,1);mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
  if mat.name not in me.materials:me.materials.append(mat)
  num=me.materials.find(mat.name)
  loops=[l for i in faces for l in me.polygons[i].loop_indices]
  a=np.array([me.vertices[me.loops[l].vertex_index].co if wheel else o.matrix_world@me.vertices[me.loops[l].vertex_index].co for l in loops])
  uv=a[:,[1,2]] if wheel else a[:,[0,1]] if tag=='logo_kaput' else a[:,[0,2]]
  if tag in ('plaka_on','logo_on'):uv[:,0]*=-1
  uv=(uv-uv.min(0))/np.maximum(1e-7,np.ptp(uv,0))
  for l,t in zip(loops,uv):layer.data[l].uv=t
  for i in faces:me.polygons[i].material_index=num
  slots44.append([o.name,tag,len(faces)])
 me.update()

def page44(a,path):
 def png(t,d):return s.pack('>I',len(d))+t+d+s.pack('>I',zlib.crc32(t+d))
 h,w=a.shape[:2]
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+png(b'IHDR',s.pack('>IIBBBBB',w,h,8,6,0,0,0))+png(b'IDAT',zlib.compress(b''.join(b'\0'+r.tobytes() for r in a),5))+png(b'IEND',b''))
def counts44(objects):
 slots=[{o.data.materials[f.material_index] for f in o.data.polygons} for o in objects if o.data.materials]
 return [len(set().union(*slots)),sum(map(len,slots))]
def compact44(objects):
 global solids44,slots44
 slots44=[];solids44={};before=counts44(objects)
 unique={o.data:o for o in objects}
 for o in unique.values():signs44(o)
 folder=dest/'Textures';folder.mkdir(exist_ok=True)
 # Each tile references its source rectangle plus a wrapped gutter. Repeating
 # UVs with large footprints stay on independent samplers, as do glass/paint.
 jobs=defaultdict(list);images={};padding=8;size=2048
 for me in unique:
  uv=me.uv_layers.active;indices=defaultdict(list)
  for f in me.polygons:indices[f.material_index].extend(f.loop_indices)
  for k,loops in indices.items():
   if not me.materials:continue
   mat=me.materials[k];key=mat.name.lower()
   if (mat in solids44.values() and mat.name!='cerceve') or re.search('^boya|^cam|glass|ste[kc]lo|flash|signal|lamp|light|stop|brake|reverse|turn_|shader_turn|decal|grid|seam|^rim|^jant',key):continue
   b=mat.node_tree.nodes.get('Principled BSDF')
   if b.inputs['Alpha'].is_linked or b.inputs['Alpha'].default_value<.999:continue
   im=photo44(mat)
   if im:
    name=im.filepath
    if name not in raster44:continue
    a=raster44[name]
    if re.search('michelin|pirelli|bridgestone|dunlop|goodyear|continental',key) and oWheel44(me,unique):
     # Retain tread. Replace the printed sidewall band of annular tyre maps
     # by a dark, unlettered rubber strip.
     h,w=a.shape[:2]
     if h==w and h<=2048:
      a=a.copy();y,x=np.ogrid[:h,:w];r=np.hypot(x-w*.5,y-h*.5)/w
      mask=(r>.38)&(r<.524);a[mask,:3]=np.median(a[mask,:3],axis=0).astype(np.uint8);raster44[name]=a
    h,w=a.shape[:2]
    if w>1024 or h>1024:continue
    q=np.array([uv.data[j].uv[:] for j in loops])
    if not np.isfinite(q).all():continue
    # Shift each triangle as a whole, never wrap separate corners.
    z=q.reshape(-1,3,2)
    for axis in range(2):
     if np.ptp(q[:,axis])>1.12:
      z[:,:,axis]-=np.floor(z[:,:,axis].mean(1)+1e-5)[:,None]
     else:q[:,axis]-=math.floor(float(q[:,axis].mean()))

    lo=np.floor(q.min(0)*[w,h]).astype(int);hi=np.ceil(q.max(0)*[w,h]).astype(int)
    if np.all(lo>=-.07*np.array([w,h])) and np.all(hi<=1.07*np.array([w,h])):
     lo=np.array([-int(w*.075)-1,-int(h*.075)-1]);hi=np.array([w,h])-lo
    W,H=map(int,np.maximum(1,hi-lo))
    if W>1120 or H>1120 or W*H>680000:continue
    token=(name,*lo,*hi)
    if token not in images:
     xx=(np.arange(W+padding*2)+lo[0]-padding)%w;yy=(np.arange(H+padding*2)+lo[1]-padding)%h
     images[token]=a[::-1][np.ix_(yy,xx)]
    coords=q*[w,h]-lo+padding
   else:
    rgb=np.clip(np.array(mat.diffuse_color[:3]),0,1)
    c=np.rint(255*np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)).astype(np.uint8)
    token=('solid',*c)
    images[token]=np.full((24,24,4),[*c,255],np.uint8)
    coords=np.full((len(loops),2),12.)
   jobs[token].append((me,k,loops,coords))
 # Skyline packing. Prefer common small tiles and solid swatches.
 placed={};page=np.zeros((size,size,4),np.uint8)
 skyline=np.zeros(size,dtype=np.int32)
 def priority(tok):
  h,w=images[tok].shape[:2]
  return (int(tok[0]!='solid'),w*h/len(jobs[tok]),-h)
 for tok in sorted(images,key=priority):
  a=images[tok];h,w=a.shape[:2]
  heights=np.lib.stride_tricks.sliding_window_view(skyline,w).max(1)
  x=int(heights.argmin());y=int(heights[x])
  if y+h>size:continue
  page[y:y+h,x:x+w]=a;placed[tok]=(x,y);skyline[x:x+w]=y+h
 if placed:
  path=folder/'V44_Ortak.png';page44(page[::-1],path)
  shared=plain44('ortak_atlas');tree=shared.node_tree
  node=tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(path))
  tree.links.new(node.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
  for token,xy in placed.items():
   for me,k,loops,coords in jobs[token]:
    me.materials[k]=shared;layer=me.uv_layers.active
    for j,t in zip(loops,(coords+xy)/size):layer.data[j].uv=t
 # Remove unused slots and collapse aliases on each mesh, preserving hinges.
 for me in unique:
  ma=list(me.materials)
  if not ma:continue
  destm=list(dict.fromkeys(ma[f.material_index] for f in me.polygons))
  lookup={m:i for i,m in enumerate(destm)}
  ids=np.array([lookup[ma[f.material_index]] for f in me.polygons],np.int32)
  me.materials.clear()
  for m in destm:me.materials.append(m)
  me.polygons.foreach_set('material_index',ids);me.update()
 for me in unique:
  for m in me.materials:
   im=photo44(m)
   if im and im.filepath in raster44:
    path=folder/Path(im.filepath).name;page44(raster44[im.filepath],path);im.filepath=str(path)
 after=counts44(objects)
 if not any(tag.startswith('plaka_') for _,tag,_ in slots44):warnings.append('Ayrı plaka yüzeyi algılanamadı. Gövde dokusuna gömülü yazıları kontrol edin.')
 if not any(tag.startswith('logo_') for _,tag,_ in slots44):warnings.append('Ayrı logo algılanamadı. Ortak dokuları ve kabartmaları kontrol edin.')
 return dict(once=before,sonra=after,atlas_parcasi=len(placed),alanlar=slots44)
def oWheel44(me,unique):return unique[me].name.startswith('lastik_')
