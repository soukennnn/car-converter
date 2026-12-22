"""Standalone static vehicle import for Blender 5. No archive members executed."""
import sys,os,re,struct as s,zipfile,json,traceback,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
src,dest,budget,length,*options=sys.argv[sys.argv.index('--')+1:]
src=Path(src); dest=Path(dest); budget=int(budget);length=float(length)
base=dest
red75='red75' in options
warnings=[]
def status(x):
 print(x,flush=True)
 (base/'durum.txt').write_text(x)
def u(b,p=0):return s.unpack_from('<I',b,p)[0]
def string(b):return bytes(b).split(b'\0')[0].decode('latin1').strip().lower()
def chunks(b):
 p=0
 while p+12<=len(b):
  t,l,v=s.unpack_from('<III',b,p)
  if p+12+l>len(b):raise ValueError('Kesik veya standart dışı RenderWare bloğu')
  yield t,b[p+12:p+12+l];p+=12+l
def one(b,t):
 for k,v in chunks(b):
  if k==t:return v
 raise ValueError('Beklenen RenderWare bloğu eksik: '+str(t))
def source():
 if src.stat().st_size>400_000_000:raise ValueError('Kaynak 400 MB sınırını geçiyor.')
 tx=None
 if src.suffix.lower()=='.zip':
  with zipfile.ZipFile(src) as z:
   entries=[m for m in z.infolist() if not m.filename.startswith('__MACOSX') and m.filename.lower().endswith(('.dff','.mmrc','.txd','.wft','.wtd'))]
   if sum(m.file_size for m in entries)>450_000_000:raise ValueError('Paket çok büyük.')
   cars=[m for m in entries if not m.filename.lower().endswith(('.txd','.wtd'))]
   if not cars:raise ValueError('ZIP içinde DFF veya MMRC bulunamadı.')
   car=max(cars,key=lambda m:m.file_size);d=z.read(car)
   if len(cars)>1:warnings.append('Birden fazla adaydan en büyük dosya seçildi: '+car.filename)
   txs=[m for m in entries if m.filename.lower().endswith(('.txd','.wtd'))]
   if txs:tx=z.read(max(txs,key=lambda m:(Path(m.filename).stem.lower()==Path(car.filename).stem.lower(),m.file_size)))
 else:
  d=src.read_bytes()
  for ext in (('.wtd','.WTD') if src.suffix.lower()=='.wft' else ('.txd','.TXD')):
   x=src.with_suffix(ext)
   if x.is_file() and x.stat().st_size<300_000_000:tx=x.read_bytes();break
 if d.removeprefix(b'INS_BASE').startswith(b'RSC\x05'):
  status("GTA IV • PC RSC5 araç ve dokular okunuyor")
  import runpy
  return runpy.run_path(str(Path(__file__).with_name('rage5.py')),init_globals=dict(u=u,s=s,np=np,string=string,re=re))['read5'](d.removeprefix(b'INS_BASE'),tx)
 if d.startswith(b'INS_BASE'):
  d=d[8:];end=12+u(d,4)
  # MMRC may store the texture dictionary before or after the clump.
  kind=u(d)
  if end>len(d) or kind not in (16,22):raise ValueError('MMRC ilk blok okunamadı.')
  first=d[:end];second=None
  other=16 if kind==22 else 22
  for m in re.finditer(re.escape(s.pack('<I',other))+rb'........\x01\0\0\0',d[end:],re.S):
   p=end+m.start();stop=p+12+u(d,p+4)
   if stop<=len(d) and u(d,p+4)>=16 and d[p+8:p+12]==d[p+20:p+24]:
    second=d[p:stop];break
  if kind==22:
   if not second:raise ValueError('MMRC içinde araç modeli bulunamadı.')
   tx,d=first,second
  else:d,tx=first,second or tx
 if u(d)!=16:raise ValueError('PC RenderWare araç DFF biçimi bekleniyor.')
 return one(d,16),tx
def decode(v):
 w,h=s.unpack_from('<HH',v,80);fmt=v[76:80];raw=v[92:92+u(v,88)]
 if not (0<w<=4096 and 0<h<=4096):raise ValueError('Doku boyutu')
 if u(v,76) in (21,22) or (v[84]==32 and len(raw)==w*h*4):
  im=np.frombuffer(raw,'u1').reshape(h,w,4)[:,:,[2,1,0,3]].copy()
  if u(v,76)==22:im[:,:,3]=255
  return im
 if fmt not in (b'DXT1',b'DXT3',b'DXT5'):
  fmt={1:b'DXT1',3:b'DXT3',5:b'DXT5'}[v[87]]
 blocks=np.frombuffer(raw,'u1').reshape(-1,8 if fmt==b'DXT1' else 16)
 c=blocks[:,-8:].copy().view('<u2')[:,:2].astype(int)
 a=np.stack([(c>>11)*255//31,((c>>5)&63)*255//63,(c&31)*255//31],axis=2)
 x,y=a[:,0],a[:,1];half=(c[:,0]<=c[:,1])&(fmt==b'DXT1')
 pal=np.stack([x,y,(2*x+y)//3,(x+2*y)//3],axis=1)
 pal[half,2]=(x[half]+y[half])//2;pal[half,3]=0
 idx=((blocks[:,-4:,None]>>np.arange(0,8,2))&3).reshape(-1,16)
 ix=np.arange(len(c))[:,None];rgba=np.empty((*idx.shape,4),'u1');rgba[:,:,:3]=pal[ix,idx]
 if fmt==b'DXT3':alpha=((blocks[:,:8,None]>>np.arange(0,8,4))&15).reshape(-1,16)*17
 elif fmt==b'DXT5':
  x,y=blocks[:,0].astype(int),blocks[:,1].astype(int)
  ap=np.stack([x,y]+[((7-i)*x+i*y)//7 for i in range(1,7)],axis=1)
  m=x<=y
  for i in range(1,5):ap[m,i+1]=((5-i)*x[m]+i*y[m])//5
  ap[m,6:]=[0,255]
  code=blocks[:,:8].copy().view('<u8')
  alpha=ap[ix,((code>>np.arange(16,64,3,dtype='uint64'))&7)]
 else:alpha=255*((idx!=3)|~half[:,None])
 rgba[:,:,3]=alpha
 return rgba.reshape((h+3)//4,(w+3)//4,4,4,4).transpose(0,2,1,3,4).reshape((h+3)//4*4,(w+3)//4*4,4)[:h,:w]
def textures(tx):
 import zlib
 images={}
 if not tx:warnings.append('TXD yok. Temel malzeme renkleri kullanıldı.');return images
 folder=Path(rawdir44.name) if clean44 else dest/'Textures';folder.mkdir(exist_ok=True)
 def png(t,d):return s.pack('>I',len(d))+t+d+s.pack('>I',zlib.crc32(t+d))
 for k,v in chunks(one(tx,22)):
  if k!=21:continue
  v=one(v,1);name=string(v[8:40])
  try:
   im=decode(v);h,w,_=im.shape
   file=folder/('%03d_'%len(images)+re.sub('[^a-z0-9_-]','_',name)+'.png')
   file.write_bytes(b'\x89PNG\r\n\x1a\n'+png(b'IHDR',s.pack('>IIBBBBB',w,h,8,6,0,0,0))+png(b'IDAT',zlib.compress(b''.join(b'\0'+r.tobytes() for r in im),3))+png(b'IEND',b''))
   images[name]=bpy.data.images.load(str(file))
   if clean44:raster44[str(file)]=im
  except Exception as ex:warnings.append('Doku okunamadı: '+name+' '+str(ex))
 return images
materials={}
def material(a):
 color=tuple(one(a,1)[4:8]);tex=next((string(one(y,2)) for x,y in chunks(a) if x==6),'')
 key=(color,tex)
 if key in materials:return materials[key]
 paint=color[:3] in [(60,255,0),(255,0,175),(0,255,255),(255,0,255)]
 if red75:
  if paint:color=(184,15,26,255);tex=''
  name=tex
  if tex in ('zad_steklo','lob_steklo','pered_steklo'):
   name='cam';color=(48,62,73,85 if tex=='zad_steklo' else 59);tex=''
  if tex in ('fara_pered','fara_zad','opt_trans'):
   name='cam_lens';color=(44,55,63,65) if tex!='fara_zad' else (158,7,9,136);tex=''
  if tex=='vehiclelights128':
   name='park_light' if color[1]==60 else 'headlight_led'
   color=(183,9,9,255) if name=='park_light' else (213,226,241,255);tex=''
  if tex in ('leftflash','rightflash') and color[3]<255:name='cam_sinyal';tex='';color=(60,64,69,45)
  if tex=='shader_rear_0':name='reverse_light'
  if tex=='rp_wheel1' and color[0]==90:
   name='jant_grafit';color=(117,124,131,255);tex=''
  if tex=='rp_wheel2':name='tire'
  if tex=='logo':name='sade_metal';color=(39,46,51,255);tex=''
  if tex=='motor_bmw':name='motor_kaplama';color=(48,48,49,255);tex=''
  if tex=='mirror':name='ayna';color=(133,144,157,255);tex=''
  if tex=='colorspec':name='antrasit';color=(34,35,37,255);tex=''
  if tex=='carbon':name='carbon';color=(46,47,49,255)
  if tex=='cvet' and color[-1]<255:name='cam_kucuk';color=(55,56,59,67);tex=''
  if tex=='stich':name='iplik';color=(156,30,26,255);tex=''
  mat=bpy.data.materials.new('boya' if paint else name or ('cam' if color[3]<255 else 'kaplama'))
 else:
  if paint:color=(41,98,164,255)
  mat=bpy.data.materials.new('boya' if paint else tex or ('cam' if color[3]<255 else 'kaplama'))
 materials[key]=mat;mat.use_nodes=True;tree=mat.node_tree
 shader=tree.nodes.get('Principled BSDF');inp=shader.inputs
 rgb=[(x/255)**2.2 for x in color[:3]]+[1.]
 inp['Base Color'].default_value=rgb;inp['Roughness'].default_value=.23 if paint else .5
 inp['Metallic'].default_value=.42 if paint else .03
 if red75:
  if name.startswith('cam'):inp['Roughness'].default_value=.13
  if name in ('jant_grafit','ayna'):
   inp['Metallic'].default_value=.7;inp['Roughness'].default_value=.265
 mat.diffuse_color=rgb;inp['Alpha'].default_value=color[3]/255
 if tex in imgs:
  node=tree.nodes.new('ShaderNodeTexImage');node.image=imgs[tex];node.location=(-430,270)
  tree.links.new(node.outputs['Color'],inp['Base Color'])
  if 'decal' in tex or 'grid' in tex or 'seam' in tex:tree.links.new(node.outputs['Alpha'],inp['Alpha'])
 elif tex:warnings.append('Eksik doku: '+tex)
 return mat
def mesh(g,name):
 v=one(g,1);fl,t,n,m=s.unpack_from('<4I',v)
 if fl&0x1000000 or t>1500000 or n>1500000 or not t:raise ValueError('Standart PC üçgen geometrisi gerekli: '+name)
 nu=((fl>>16)&255) or (2 if fl&128 else int(bool(fl&4)))
 p=16+(4*n if fl&8 else 0)
 if nu:
  uv=np.frombuffer(v,'<f4',n*2,p).reshape(n,2).copy();uv[:,1]=1-uv[:,1]
 p+=nu*8*n;idx=np.frombuffer(v,'<u2',4*t,p).reshape(t,4)
 faces=idx[:,[1,0,3]].astype(np.int32);p+=t*8+24
 xyz=np.frombuffer(v,'<f4',3*n,p).reshape(n,3)
 if not np.isfinite(xyz).all() or np.abs(xyz).max()>5000 or faces.max()>=n:raise ValueError('Bozuk geometri')
 me=bpy.data.meshes.new(name);me.from_pydata(xyz.tolist(),[],faces.tolist())
 if nu:me.uv_layers.new().data.foreach_set('uv',uv[faces].ravel())
 ml=one(g,8);it=iter([material(y) for x,y in chunks(ml) if x==7]);mats=[]
 refs=one(ml,1)
 for ref in s.unpack_from('<%di'%u(refs),refs,4):
  ma=next(it) if ref<0 or ref>=len(mats) else mats[ref];mats.append(ma);me.materials.append(ma)
 me.polygons.foreach_set('material_index',idx[:,2].astype(np.int32))
 if me.validate():warnings.append(name+' • geçersiz geometri temizlendi')
 me.update()
 if u(v,p-4) and p+24*n<=len(v):
  nn=np.frombuffer(v,'<f4',n*3,p+n*12).reshape(n,3)
  if np.isfinite(nn).all():
   me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
   me.normals_split_custom_set_from_vertices(nn.tolist())
 return me
def obj(n,par,loc=(0,0,0),me=None):
 ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob);ob.parent=par;ob.location=loc
 return ob
def tire_surface(me,goal):
 global wheel_method
 # Revolve a compact profile round the original axle. Recover the original UVs
 # from nearby triangles, choosing the seam side by the triangle centroid.
 vs=[v.co.copy() for v in me.vertices]; fs=[tuple(f.vertices) for f in me.polygons]
 if not fs or not me.uv_layers or goal<186 or len(fs)<goal:return False
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=True)
 radii=[math.hypot(v.y,v.z) for v in vs];lo=min(radii);hi=max(radii)
 side=max(v.x for v in vs);back=min(v.x for v in vs)
 if not .48<lo/hi<.93 or not back<0<side or abs(hi/rad-1)>.035:return False
 uv=[l.uv.copy() for l in me.uv_layers.active.data]
 def tex(x,c):
  p,_,j,_=tree.find_nearest(x.lerp(c,.009))
  a,b,d=(vs[i] for i in fs[j]);ab=b-a;ad=d-a;ap=p-a;normal=ab.cross(ad)
  den=max(1e-24,normal.length_squared)
  v=ap.cross(ad).dot(normal)/den;w=ab.cross(ap).dot(normal)/den
  return uv[3*j]*(1-v-w)+uv[3*j+1]*v+uv[3*j+2]*w
 profile=[(side*.89,lo*.994),(side,lo+.55*(hi-lo)),(side*.76,hi),(back*.76,hi),(back*.96,lo)]
 if goal>=360:profile=[(side*.89,lo*.994),(side,lo+.33*(hi-lo)),(side*.97,lo+.72*(hi-lo)),(side*.76,hi),(back*.76,hi),(back*.97,lo+.65*(hi-lo)),(back*.91,lo)]
 count=min(72,max(24,round(goal/(2*(len(profile)-1)))))
 co=[Vector((x,r*math.cos(a*math.tau/count),r*math.sin(a*math.tau/count))) for x,r in profile for a in range(count)]
 faces=[]
 for row in range(len(profile)-1):
  for a in range(count):
   i=row*count+a;j=row*count+(a+1)%count
   faces.extend([(i,i+count,j),(j,i+count,j+count)])
 mi=me.polygons[0].material_index
 me.clear_geometry();me.from_pydata([tuple(v) for v in co],[],faces)
 layer=me.uv_layers.active or me.uv_layers.new()
 for f in me.polygons:
  f.material_index=mi
  for k in f.loop_indices:layer.data[k].uv=tex(co[me.loops[k].vertex_index],f.center)
 me.update()
 wheel_method=f"Lastik • {count} çevre dilimi, {len(profile)} profil halkası. Ayrı jant ve göbek bütçesi."
 return True
from mathutils.bvhtree import BVHTree
from mathutils.geometry import closest_point_on_tri
def illumination(me):
 # Project smooth split normals back onto reduced painted surfaces.
 bm=bmesh.new();bm.from_mesh(me)
 for e in bm.edges:
  if e.is_manifold and e.calc_face_angle()>.7:e.smooth=False
 for face in bm.faces:face.smooth=True
 bm.to_mesh(me);bm.free();me.update()
def collapse(ob,target,mode):
 orig=ob.data
 if len(orig.polygons)<=target:return

 bm=bmesh.new();bm.from_mesh(orig)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
 bm.to_mesh(orig);bm.free();orig.update()
 if len(orig.polygons)<=target:
  illumination(orig);return
 group=None
 if mode in ('tire','rim','panel','inside'):
  group=ob.vertex_groups.new(name='Koruma')
  group.add(list(range(len(orig.vertices))),1.0,'REPLACE')
  if mode=='inside':
   if ob.name=='ic':
    # Prioritize upper cabin, dashboard and front seats over floor and rear bulkhead.
    for weight,indices in cabin_weights(ob):
     if indices:group.add(indices,weight,'REPLACE')
  elif mode=='panel':
   # Keep painted silhouette and outer arch vertices, without locking the whole mesh.
   paint=set()
   for f in orig.polygons:
    if orig.materials and orig.materials[f.material_index].name.startswith('boya'):paint.update(f.vertices)
   if paint:group.add(list(paint),.54,'REPLACE')
   lamps={i for f in orig.polygons if orig.materials and any(k in orig.materials[f.material_index].name.lower() for k in ('light','headl','glass_d','lamp','mirror')) for i in f.vertices}
   if lamps:group.add(list(lamps),.47,'REPLACE')
   localpins=seams(ob,paint,target)
   if localpins:group.add(localpins,0.,'REPLACE')
   arch=[];pins={}
   for v in orig.vertices:
    x,y,z=v.co+ob.location
    for center in centers:
     if abs(x-center.x)>rad*.54 or z<center.z-rad*.8:continue
     r=math.hypot(y-center.y,z-center.z)/rad
     if .91<r<1.23:
      arch.append(v.index)
      if v.index in paint or not paint:
       key=(tuple(center),round(math.atan2(z-center.z,y-center.y)*16))
       score=abs(r-1.035)-.65*abs(x)/rad
       if key not in pins or pins[key][0]>score:pins[key]=(score,v.index)
   if ob.name in ('govde','tampon_on','kaput','tampon_arka'):
    sign=-1 if ob.name=='tampon_arka' else 1
    front=max(sign*v.co.y for v in orig.vertices)
    tips=[v.index for v in orig.vertices if abs(v.co.x+ob.location.x)<.2*rad and front-v.co.y*sign<.27*rad]
    if tips and len(tips)<.17*target:group.add(tips,0.0,'REPLACE')
   if ob.name=='kaput' and target>200:
    # Keep the leading edge of the bonnet flush with the grille.
    rim={}
    for v in orig.vertices:
     if paint and v.index not in paint:continue
     binid=round(v.co.x/rad*7)
     if binid not in rim or v.co.y>rim[binid][0]:rim[binid]=(v.co.y,v.index)
    if rim:group.add([i for y,i in rim.values()],0.,'REPLACE')
   if arch:group.add(arch,.33,'REPLACE')
   if pins and target>450:group.add([ix for _,ix in pins.values()],0.0,'REPLACE')
  else:
   rings={}
   for v in orig.vertices:
    x,y,z=v.co;rr=math.hypot(y,z)/rad
    if mode=='tire':
     band=(0 if x>0 else 1) if rr>.985 else (2 if rr<.805 and x>0 else -1)
     if band<0:continue
     score=abs(rr-(1 if band!=2 else .77))-.14*abs(x)/rad
    else:
     if x<0 or not .67<rr<.85:continue
     band=int(rr<.723);score=-rr-x/rad
    steps=24 if target<650 else 36
    key=(band,round(math.atan2(y,z)*steps/(2*math.pi))%steps)
    if key not in rings or score<rings[key][0]:rings[key]=(score,v.index)
   if mode=='rim' and target>=300 and not (adaptive43 and spokes43(orig,group,target)):spokes(orig,group,target)
   if rings and target>=180:group.add([v for _,v in rings.values()],0.0,'REPLACE')
 if adaptive43 and group and mode in ('panel','inside'):pins43(ob,group,target)
 mod=ob.modifiers.new('Hedef','DECIMATE');mod.use_collapse_triangulate=True
 if group:mod.vertex_group=group.name;mod.vertex_group_factor=.32 if mode=='panel' else (1.0 if adaptive43 and mode=='rim' else .18)
 mod.ratio=min(1,target/max(1,len(orig.polygons)))
 dg=bpy.context.evaluated_depsgraph_get()
 for tries in range(3):
  dg.update();ev=ob.evaluated_get(dg);count=len(ev.data.polygons)
  if abs(count-target)<max(3,target*.003) or mod.ratio>=1 or tries==2:break
  mod.ratio=min(1,mod.ratio*target/max(count,1))
 result=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
 ob.modifiers.clear()
 if group:ob.vertex_groups.remove(group)
 result.validate();result.update()
 if len(result.polygons)>0:ob.data=result
 else:warnings.append('Azaltma atlandı: '+ob.name)
 illumination(ob.data)

def reduce_mesh(ob,target):
 if red75:
  if ob.name=='teker_kaynak':return redwheel(ob)
 orig=ob.data
 if len(orig.polygons)<=target:
  if not orig.has_custom_normals:illumination(orig)
  return
 if ob.name!='teker_kaynak':
  mode='panel' if ob.name.startswith(('govde','kapi','bagaj','kaput','tampon','cam_on','dis_panel','far')) else 'inside'
  if not cluster44(ob,target,mode):(protected43 if adaptive43 else collapse)(ob,target,mode)
  return
 kinds={}
 for ix,mat in enumerate(orig.materials):
  kinds[ix]='tire' if re.search('tyre|tire|lastik',mat.name) else 'rim' if re.search('rim|jant',mat.name) else 'hub'
 if not {'rim','tire'}<=set(kinds.values()):wheel43(orig,kinds)
 if not {'rim','tire'}<=set(kinds.values()) or list(kinds.values()).count('tire')!=1:
  collapse(ob,target,'tire');return
 global wheel_method
 wheel_method='Lastik, jant ve göbek ayrı azaltıldı.'
 combined=bmesh.new();remaining=target
 for part,rate in [('hub',.112),('tire',.29),('rim',.599)]:
  bm=bmesh.new();bm.from_mesh(orig)
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if kinds[f.material_index]!=part],context='FACES')
  if len(bm.faces)==0:bm.free();continue
  m=orig.copy();bm.to_mesh(m);bm.free();m.update()
  tmp=obj('ara',None,me=m)
  if part=='hub':
   # Preserve the face of the centre emblem, including its UVs.
   emblem={j for j,mx in enumerate(m.materials) if any(tag in mx.name.lower() for tag in ('details','logo','badge'))}
   if emblem:
    protected=[f for f in m.polygons if f.material_index in emblem]
    if len(protected)<target*rate*.5:
     special=bmesh.new();special.from_mesh(m)
     bmesh.ops.delete(special,geom=[f for f in special.faces if f.material_index not in emblem],context='FACES')
     keep=m.copy();special.to_mesh(keep);special.free();combined.from_mesh(keep);remaining-=len(protected)
     rate-=len(protected)/target
     other=bmesh.new();other.from_mesh(m);bmesh.ops.delete(other,geom=[f for f in other.faces if f.material_index in emblem],context='FACES')
     other.to_mesh(m);other.free();m.update()
  if part=='tire' and (tyre42(m,round(target*(.276 if adaptive43 else .361))) or tire_surface(m,round(target*(.265 if adaptive43 else rate)))):pass
  elif part=='rim' and (machined43(tmp,remaining) or (not adaptive43 and radial42(tmp,remaining))):pass
  else:collapse(tmp,max(20,round(target*rate) if part!='rim' else remaining),part)
  remaining-=len(tmp.data.polygons)
  combined.from_mesh(tmp.data)
  bpy.data.objects.remove(tmp,do_unlink=True)
 combined.to_mesh(orig);combined.free();orig.validate();orig.update();illumination(orig)

engine=Path(__file__).resolve().parent/'quality.py'
exec(compile(engine.read_text(),str(engine),'exec'))
exec(compile(engine.with_name('wheels.py').read_text(),'wheels.py','exec'))
exec(compile(engine.with_name('adaptive.py').read_text(),'adaptive.py','exec'))
exec(compile(engine.with_name('finish44.py').read_text(),'finish44.py','exec'))
import tempfile
exec(compile(engine.with_name('repair48.py').read_text(),'repair48.py','exec'))
exec(compile(engine.with_name('lod49.py').read_text(),'lod49.py','exec'))
exec(compile(engine.with_name('detail50.py').read_text(),'detail50.py','exec'))
exec(engine.with_name('redwheel.py').read_text())
def main():
 global rawdir44,raster44,clean44
 clean44=bool(budget) or dest==primary
 rawdir44=tempfile.TemporaryDirectory(prefix='Hirt44-');raster44={}
 global imgs,centers,rad
 bpy.ops.wm.read_factory_settings(use_empty=True)
 status('Paket okunuyor…');root,tx=source();status('Dokular PNG biçimine çevriliyor…');imgs=textures(tx)
 frames=one(root,14);f=one(frames,1)
 names=[next((string(v) for a,v in chunks(e) if a==0x253f2fe),'frame') for t,e in chunks(frames) if t==3]
 world=[]
 for i in range(len(names)):
  vals=s.unpack_from('<12fi',f,4+i*56);par=vals[-1]
  mat=Matrix([vals[j:j+3] for j in (0,3,6)]).transposed().to_4x4();mat.translation=vals[9:12]
  world.append(world[par]@mat if par>=0 else mat)
 gs=[v for t,v in chunks(one(root,26)) if t==15]
 ats=[s.unpack_from('<II',one(v,1)) for t,v in chunks(root) if t==20]
 wheels={'rf':'sag_on','lf':'sol_on','rb':'sag_arka','lb':'sol_arka'}
 ren={'chassis':'govde','saloon':'ic','wheeldrive':'direksiyon','bump_front_ok':'tampon_on','bump_rear_ok':'tampon_arka','boot_ok':'bagaj','bonnet_ok':'kaput','windscreen_ok':'cam_on','enginebay':'motor_bolmesi','door_lf_ok':'kapi_sol_on','door_rf_ok':'kapi_sag_on','door_lr_ok':'kapi_sol_arka','door_rr_ok':'kapi_sag_arka'}
 key=lambda i:names[i]
 chosen={}
 for i,j in ats:
  name=key(i)
  if '_dam' in name or 'vlo' in name or name.startswith('extra'):continue
  if red75:
   if i in {76,71,73,74,75,77,21,42,48,54,60,69}:continue
  if i not in chosen or u(one(gs[j],1),4)>u(one(gs[chosen[i]],1),4):chosen[i]=j
 for i in chosen:
  if re.search(r'\bwheel\b',names[i]) and not re.search('steer|spare|dummy',names[i]) and 'wheel_' in names[s.unpack_from('<i',f,4+i*56+48)[0]]:names[i]='wheel'
 piv=axles43(names,world,chosen,gs,f)
 if len(piv)!=4:raise ValueError("Dört teker konumu tanınamadı. Bulunanlar • "+", ".join(piv))
 labels=infer43(chosen,names,world,gs,f,ren,piv)
 if red75:
  if len(names)<=67 or names[23]!='kuzov' or names[67]!='rpb_sw':raise ValueError('Red75 requires the 235987 frame layout')
  labels.update({23:"govde",24:"dis_panel",22:"dis_panel_arki",33:"far_led",67:"direksiyon",3:"cam_on",28:"motor_bolmesi",15:"konsol",70:"bagaj_spoiler"})
  for top,children,role in [(10,[11],"kaput"),(62,[63,64,65,70],"bagaj"),(38,[39,40,41],"kapi_sol_on"),(44,[45,46,47],"kapi_sag_on"),(50,[51,52,53],"kapi_sol_arka"),(56,[57,58,59],"kapi_sag_arka")]:
   labels[top]=role;links43.pop(top,None)
   for j in children:
    labels[j]=role+"_ek";links43[j]=top
  for i in labels:layout43['parcalar'][str(i)][1]=labels[i]
 bodies=[i for i in chosen if labels.get(i)=='govde']
 if len(bodies)>1:
  biggest=max(bodies,key=lambda i:u(one(gs[chosen[i]],1),4))
  for i in bodies:
   if i!=biggest:labels[i]='govde_ek'
 status('Gövde ve menteşeler hazırlanıyor…')
 car=obj('arac',None);body=obj('kasa',car)
 items=[];wheel=None;parents={};mapping={}
 for i,j in chosen.items():
  name=key(i);me=mesh(gs[j],name)
  if red75:
   if i in (23,62):
    for a,m in enumerate(me.materials):
     if m.name=='headlight_led':me.materials[a]=bpy.data.materials.get('plastik')
   if i==25:
    m=me.materials[0].copy();m.name='roof_metal';b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=.235;b.inputs['Metallic'].default_value=.45;me.materials[0]=m
  if i==wheelFrame43:
   if wheel is None:wheel=obj('teker_kaynak',None,me=me)
   continue
  pivot=world[roles43.get(i,i)].translation
  if name=='wheeldrive' or labels.get(i)=='direksiyon':
   a=np.array([v.co[:] for v in me.vertices]);pivot=world[i]@Vector((a.min(0)+a.max(0))/2)
  tr=Matrix.Translation(-pivot)@world[i];me.transform(tr)
  if tr.to_3x3().determinant()<0:me.flip_normals();me.update()
  ob=obj(labels.get(i,name),body,pivot,me);mapping[i]=ob
  if red75:
   ob['redID']=i
  parents[i]=s.unpack_from('<i',f,4+i*56+48)[0]
  weight={'chassis':1.75,'saloon':.16,'enginebay':.105,'wheeldrive':.15,'bonnet_ok':6.2,'windscreen_ok':1.6}.get(name,1.1)
  items.append((ob,1,weight))
 if not any(ob.name=='govde' for ob,_,_ in items):warnings.append('Gövde güvenle tanınamadı. İçe aktarmadan önce parça raporunu kontrol et.')
 if not any(ob.name=='kapi_sol_on' for ob,_,_ in items):warnings.append('Ayrı sol ön kapı bulunamadı. Otomatik kapı hareketi kullanılamaz.')
 if not wheel or not items:raise ValueError('Teker mesh veya gövde bulunamadı.')
 if budget:align48(items,piv)
 bounds=[(o.location.y+v.co.y) for o,_,_ in items for v in o.data.vertices]
 raw=max(bounds)-min(bounds);scale=length/raw if length>0 else 1
 radius=(max(v.co.z for v in wheel.data.vertices)-min(v.co.z for v in wheel.data.vertices))/2
 if not .01<radius<4:raise ValueError('Teker yarıçapı geçersiz')
 floor=min(v.z for v in piv.values())-radius
 def pos(v):return (v-Vector((0,0,floor)))*scale
 for o,_,_ in items:o.location=pos(o.location);o.data.transform(Matrix.Scale(scale,4))
 for i,p in parents.items():
  if i in links43:
   parent=mapping[links43[i]];mapping[i].parent=parent;mapping[i].location-=parent.location;continue
  if p in mapping and names[p] in ('boot_ok','door_rf_ok','door_lf_ok','bonnet_ok','door_lr_ok','door_rr_ok'):
   mapping[i].parent=mapping[p];mapping[i].location-=pos(world[p].translation)
 wheel.data.transform(Matrix.Scale(scale,4));items.append((wheel,4,10))
 centers=[pos(v) for v in piv.values()];rad=radius*scale
 detail50(items,wheel,rad)
 total=sum(len(o.data.polygons)*m for o,m,w in items)
 records,quality=optimize(items,wheel,total)
 if red75:
  tread75(wheel.data);tail75(mapping[24])
 for k,label in wheels.items():
  t=obj('teker_'+label,car,pos(piv[k]));rot=obj(t.name+'_don',t)
  if k.startswith('l'):rot.rotation_euler.z=math.pi
  obj('lastik_'+label,rot,me=wheel.data)
 bpy.data.objects.remove(wheel,do_unlink=True)
 for i,name in enumerate(names):
  if name.startswith('ug_') or name in ('ped_frontseat','exhaust','headlights','taillights','petrolcap'):
   obj('mod_'+name[3:] if name.startswith('ug_') else name,body,pos(world[i].translation))
 actual=sum(r['cikti']*r['adet'] for r in records)
 if budget and abs(actual-budget)>budget*.03:warnings.append('Hedef yaklaşık. Kaynak yoğunluğu ve parça alt sınırları sonucu etkiler.')
 status('FBX ve rapor yazılıyor…')
 bpy.context.view_layer.update()
 result44={}
 if clean44:
  status('V5.0 • Plaka, logo ve ortak malzemeler')
  paint49([o for o in bpy.context.scene.objects if o.type=="MESH"])
  result44=compact44([o for o in bpy.context.scene.objects if o.type=='MESH'])
  print(result44,flush=True)
  if red75:
   # Single draw group per material and rigid pivot.
   def join_group(root,children):
    ob=bpy.data.objects[root]
    bpy.ops.object.select_all(action="DESELECT")
    for ch in children:
     if ch!=ob:ch.select_set(True)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    if len(bpy.context.selected_objects)>1:bpy.ops.object.join()
   for rootname in ['kapi_sol_on','kapi_sol_arka','kapi_sag_on','kapi_sag_arka','kaput','bagaj']:
    join_group(rootname,list(bpy.data.objects[rootname].children))
   join_group('direksiyon',[bpy.data.objects['steer_symbol']])
   join_group('doseme',[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(('doseme','konsol','koltuk','speakers','symbols'))])
   join_group('motor_bolmesi',[bpy.data.objects['motor_box']])
   join_group('govde',[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(('dis_panel','dno','trunk_box','sideskirts','roof','acces'))])
   join_group('far',[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(('headlight_led','opt_','turn_trans'))])
   result44['sonra']=counts44([o for o in bpy.context.scene.objects if o.type=='MESH'])
 bpy.ops.export_scene.fbx(filepath=str(dest/'arac.fbx'),object_types={'MESH','EMPTY'},bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',path_mode='RELATIVE',use_triangles=True)
 rawdir44.cleanup();raster44.clear()
 report=dict(v44=result44,analiz=layout43,v4=quality,kaynak=src.name,girdi=total+sum(x[1] for x in layout43["kopyalar"]),benzersiz=total,hedef=budget,cikti=actual,doku=len(imgs),uzunluk_m=round(raw*scale,3),teker_yaricap_m=round(radius*scale,4),parcalar=records,uyarilar=sorted(set(warnings)))
 (dest/'rapor.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 status(f'Tamamlandı • {report["girdi"]:,} → {actual:,} üçgen • {len(imgs)} doku')

def validate_output():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(dest/'arac.fbx'),use_custom_normals=True)
 rep=json.loads((dest/'rapor.json').read_text())
 objs=bpy.context.scene.objects
 actual=sum(len(o.data.polygons) for o in objs if o.type=='MESH')
 if budget and actual>budget:raise ValueError('FBX hedefi aşıyor. Daha yüksek hedef deneyin.')
 if actual!=rep['cikti']:rep['uyarilar'].append('FBX geri okuma sayısı farklı.')
 rep['fbx_ucgen']=actual
 rep['baglanti']=[o.name for o in objs if o.name.startswith(('kapi_','teker_','bagaj','kaput','mod_'))]
 rep['eksik_dosyalar']=[im.name for im in bpy.data.images if im.filepath and not os.path.isfile(bpy.path.abspath(im.filepath))]
 if rep['eksik_dosyalar']:rep['uyarilar'].append('Bazı doku yolları doğrulanamadı.')
 if len([n for n in rep['baglanti'] if n.startswith('teker_') and not n.endswith('_don')])!=4:raise ValueError('Teker konumları doğrulanamadı.')
 if rep.get('v44'):
  check=rep['v44']
  check['fbx']=counts44([o for o in objs if o.type=='MESH'])
  for _,tag,_ in check['alanlar']:
   if not tag.startswith(('plaka_','logo_')):continue
   m=bpy.data.materials.get(tag)
   if not m or photo44(m) or min(m.diffuse_color[:3])<.94:raise ValueError('Beyaz alan doğrulanamadı • '+tag)
  check['beyaz_kontrol']=True
 rep['teker_yontemi']=wheel_method
 (dest/'rapor.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2))
 return rep
def preview(rep):
 if red75:
  sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=8 if budget==75000 else 2;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.render.use_persistent_data=True
 else:
  sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.render.use_persistent_data=True
 sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.75,.79,.85)
 ratio=rep['uzunluk_m']/4.67
 if ratio<=0:return
 bpy.ops.mesh.primitive_plane_add(size=200*ratio,location=(0,0,-.006*ratio))
 floor=bpy.data.materials.new('floor');floor.diffuse_color=(.49,.52,.55,1);bpy.context.object.data.materials.append(floor)
 for loc,power,width,height in [((-4,3,5),630,5,2),((3,-4,5),740,4,2),((0,0,6),330,5,1.4)]:
  bpy.ops.object.light_add(type='AREA',location=Vector(loc)*ratio);a=bpy.context.object;a.data.energy=power*ratio**2;a.data.shape='RECTANGLE';a.data.size=width*ratio;a.data.size_y=height*ratio;a.rotation_euler=(Vector((0,0,.6*ratio))-a.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add();c=bpy.context.object;sc.camera=c
 if red75:
  sc.render.resolution_x=1344 if budget in (0,75000) else 960;sc.render.resolution_y=770 if budget in (0,75000) else 550;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=94
 else:
  sc.render.resolution_x=960;sc.render.resolution_y=550;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=94
 center=bpy.data.objects['teker_sol_on'].matrix_world.translation
 driver=bpy.data.objects.get('direksiyon')
 extra=[]
 if driver:
  p=driver.matrix_world.translation
  extra=[('Kabin',p+Vector((0,-.63,.34))*ratio,p+Vector((.21,.25,-.04))*ratio,19)]
 for name,loc,aim,lens in [('Genel',Vector((-5.6,6.2,2.9))*ratio,Vector((0,-.12,.65))*ratio,50),('Arka',Vector((5.6,-6.2,2.9))*ratio,Vector((0,.12,.65))*ratio,50),('Jant',center+Vector((-2.08,.95,.39))*ratio,center+Vector((0,0,.1))*ratio,71),('Yan',Vector((-8.75,.19,1.56))*ratio,Vector((0,.16,.7))*ratio,54)]+extra:
  if name=='Kabin':
   bpy.ops.object.light_add(type='POINT',location=p+Vector((0,-.28,.36))*ratio)
   light=bpy.context.object;light.data.energy=26*ratio**2;light.data.shadow_soft_size=.19*ratio
  c.location=loc;c.rotation_euler=(aim-loc).to_track_quat('-Z','Y').to_euler();c.data.lens=lens
  sc.render.filepath=str(dest/(name+'.jpg'));bpy.ops.render.render(write_still=True)
def batch():
 global dest,budget,warnings,wheel_method,materials
 import html
 targets=[budget]
 if '30k' in options:targets.append(35000 if red75 else 30000)
 if '12k' in options:targets.append(12000)
 if 'original' in options:targets.append(0)
 targets=list(dict.fromkeys(targets))
 rows=[];results=[]
 near49=None
 for k in targets:
  warnings=[];materials={};wheel_method='Kaynak teker veya tek parça azaltma'
  budget=k
  label=str(k) if k else 'Orijinal'
  dest=base/label if len(targets)>1 else base
  dest.mkdir(exist_ok=True)
  if k in (12000,35000 if red75 else 30000) and near49 and near49[1]>k and near49[1]<=80000:
   from_near49(near49[0])
  elif k==12000:
   # A standalone low export gets the same reference pipeline, outside the output tree.
   with tempfile.TemporaryDirectory(prefix='Hirt49-') as stage:
    folder=dest
    try:
     dest=Path(stage);budget=35000
     main();validate_output()
    finally:
     budget=k;dest=folder
    from_near49(Path(stage))
  else:main()
  status('FBX yeniden okunuyor…')
  rep=validate_output()
  if k>12000 and near49 is None:near49=(dest,rep['fbx_ucgen'])
  if 'preview' in options:
   status(label+' • Görünümler hazırlanıyor…')
   try:preview(rep)
   except Exception as ex:warnings.append(str(ex));rep['uyarilar'].append('Önizleme alınamadı.')
  prefix=label+'/' if len(targets)>1 else ''
  pictures=''.join('<a href="'+prefix+i+'.jpg"><img src="'+prefix+i+'.jpg"></a>' for i in ['Genel','Arka','Jant','Kabin'] if (dest/(i+'.jpg')).exists())
  if rep.get('v49'):
   pictures+='<details><summary>Parçalara ayrılan üçgenler</summary><table><tr><th>Parça</th><th>Yakın</th><th>Çıktı</th></tr>'
   for row in sorted(rep['parcalar'],key=lambda val:-val['cikti']):
    pictures+=f"<tr><td>{html.escape(row['parca'])}</td><td>{row['girdi']}</td><td>{row['cikti']}</td></tr>"
   pictures+='</table></details>'
  if rep.get('analiz',{}).get('onarim'):
   pictures+='<h3>Otomatik panel kontrolü</h3>'+''.join('<p>'+html.escape(q['parca']+' · '+q['islem'])+'</p>' for q in rep['analiz']['onarim'])
  if rep.get('v49'):
   lod=rep['v49']
   pictures+='<h3>V5.0 • Uzak model kontrolü</h3><p>Referans '+str(lod['referans'])+' üçgen. Yüzey sapmasına göre ek pay verilen parçalar • '+html.escape(', '.join(lod['onarilan']) or 'Gerekmedi')+'</p>'
  info=rep.get('v4',{})
  if info:
   pictures+=f"<h3>Seçilen profil • {info['secilen']}</h3><details><summary>12 açı ve aday puanları</summary><p>Düşük hata daha iyi. Teknik görüntüler derinlik, silüet, malzeme ve yüzey yönlerini karşılaştırır. Bir adayı tekrar üretmek için Kalite menüsünde Tek profil seç.</p><p>Kaynak</p><img src='{prefix}Kaynak.png'>"
   for x in sorted(info['adaylar'],key=lambda a:a['hata']):
    pictures+=f"<p>Profil {x['profil']} · {x['ucgen']} üçgen · hata {x['hata']:.3f} · küçük grafik alan farkı %{100*x['grafik_alan_farki']:.1f} · kaput taşması {x['kaput_tasma']} piksel</p><img loading='lazy' src='{prefix}Aday-{x['profil']:02d}.png'>"
   pictures+='</details>'
  v44=rep.get('v44')
  if v44:
   tags=sorted({tag for obj,tag,cnt in v44['alanlar'] if tag.startswith(('plaka_','logo_'))})
   pictures+=f"<h3>Malzeme sayısı {v44['once'][0]} → {v44['sonra'][0]}</h3><p>Kullanılan malzeme yuvaları {v44['once'][1]} → {v44['sonra'][1]} · Ortak dokuya alınan alan {v44['atlas_parcasi']}</p><p>Beyaz yüzeyler • "+html.escape(', '.join(tags) or 'Algılanmadı')+'</p>'
   pictures+='<p>Gösterge simgeleri korunur. Birleşik gövde dokularını, özel logoları ve kabartmaları ayrıca kontrol edin.</p>'
  analysis=rep['analiz']
  pictures+='<details><summary>Algılanan parçalar ve bağlantılar</summary><p>'+html.escape(analysis['dagitim'])+' bütçe · '+str(len(analysis['kopyalar']))+' yinelenen parça</p><table>'+''.join('<tr><td>'+html.escape(a)+'</td><td> → '+html.escape(b)+'</td><td>'+html.escape(c)+'</td></tr>' for a,b,c in analysis['parcalar'].values())+'</table></details>'
  results.append(str(rep['fbx_ucgen']))
  rows.append('<article><h2>'+label+' → '+results[-1]+' üçgen</h2>'+pictures+'<p>'+html.escape(wheel_method)+' · '+str(rep['doku'])+' doku</p><p>'+html.escape(' / '.join(rep['uyarilar']))+'</p><a href="'+prefix+'rapor.json">Parça raporu</a></article>')
  (base/'Sonuclar.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Hırt • Model kontrolü</title><style>body{font:16px system-ui;background:#111923;color:white;margin:3vw}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(370px,100%),1fr));gap:18px}img{width:100%;border-radius:8px}table{width:100%;text-align:left;font-variant-numeric:tabular-nums}summary{cursor:pointer;color:#8de4cc}a,h2{color:#8de4cc}p{line-height:1.55}</style><h1>'+html.escape(src.name)+'</h1><main>'+''.join(rows)+'</main>')
 status('Hazır • '+' / '.join(results)+' üçgen • '+str(rep['doku'])+' kaynak doku')
primary=base/(str(budget) if budget else 'Orijinal') if any(t in options for t in ('12k','30k','original')) else base
try:
 batch()
 if not (primary/'arac.fbx').is_file():primary=base
except Exception as e:
 status('Hata • '+str(e));raise
