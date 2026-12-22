"""Standalone static vehicle import for Blender 5. No archive members executed."""
import sys,os,re,struct as s,zipfile,json,traceback,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
src,dest,budget,length,*options=sys.argv[sys.argv.index('--')+1:]
src=Path(src); dest=Path(dest); budget=int(budget);length=float(length)
base=dest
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
   im=clean(name,decode(v).copy());h,w,_=im.shape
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
 if paint:color=(41,98,164,255)
 mat=bpy.data.materials.new('boya' if paint else tex or ('cam' if color[3]<255 else 'kaplama'))
 materials[key]=mat;mat.use_nodes=True;tree=mat.node_tree
 shader=tree.nodes.get('Principled BSDF');inp=shader.inputs
 rgb=[(x/255)**2.2 for x in color[:3]]+[1.]
 inp['Base Color'].default_value=rgb;inp['Roughness'].default_value=.23 if paint else .5
 inp['Metallic'].default_value=.42 if paint else .03
 mat.diffuse_color=rgb;inp['Alpha'].default_value=color[3]/255
 if tex in imgs:
  node=tree.nodes.new('ShaderNodeTexImage');node.image=imgs[tex];node.location=(-430,270)
  tree.links.new(node.outputs['Color'],inp['Base Color'])
  if tex in ('lights','common_mesh','gray','bikebmw1kr_chain','badge_ind','pulsar','nsa','akra','velg1') or 'decal' in tex or 'grid' in tex or 'seam' in tex:tree.links.new(node.outputs['Alpha'],inp['Alpha'])
 elif tex:warnings.append('Eksik doku: '+tex)
 if tex in ('vehiclelights128','chrome_b','fara_pered') or (tex not in imgs and tex):
  if tex in ('vehiclelights128','chrome_b','fara_pered','vehicle_generic_tyrewallblack'):
   for link in list(inp[0].links):tree.links.remove(link)
   inp[0].default_value=(.016,.017,.02,1) if 'tyre' in tex else (.29,.33,.38,1)
   inp['Metallic'].default_value=.6 if 'tyre' not in tex else 0
 if tex in ('thread','vehicle_generic_tyrewallblack'):inp['Roughness'].default_value=.74
 if tex in ('shockcbbr','carbon_1','silper','shared_bike_brake_1'):inp['Metallic'].default_value=.65;inp['Roughness'].default_value=.29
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
 if faces.max()>=n:raise ValueError('Bozuk indis')
 bad=(~np.isfinite(xyz)|(np.abs(xyz)>5000)).any(axis=1)
 if bad.any():
  if bad[faces].any():raise ValueError('Geçersiz motosiklet yüzeyi')
  xyz=xyz.copy();xyz[bad]=0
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

import hashlib,html
clean44=False
masks={};edits=[];drop=set();seen=set()
def clean(name,im):
 h,w=im.shape[:2];key=hashlib.sha256(im.tobytes()).hexdigest()[:20]
 seen.add(name)
 original=im.copy()
 def patch(vertices,rgb,circle=None):
  # Coordinates in the 480-unit reference atlas. Fill only the marked polygon.
  x0,y0=np.floor(np.min(vertices,axis=0)*[w/480,h/480]).astype(int)
  x1,y1=np.ceil(np.max(vertices,axis=0)*[w/480,h/480]).astype(int)
  y,x=np.ogrid[y0:y1,x0:x1];x=(x+.5)*480/w;y=(y+.5)*480/h
  inside=np.zeros((y1-y0,x1-x0),bool)
  for (a,b),(c,d) in zip(vertices,vertices[1:]+vertices[:1]):
   if b!=d:inside^=((y>b)!=(y>d))&(x<(c-a)*(y-b)/(d-b)+a)
  if circle:
   a,b,r=circle;inside&=(x-a)**2+(y-b)**2<=r*r
  im[y0:y1,x0:x1,:3][inside]=rgb
 def rect(a,b,c,d,col):patch([(a,b),(c,b),(c,d),(a,d)],col)
 def disk(a,b,r,col):patch([(a-r,b-r),(a+r,b-r),(a+r,b+r),(a-r,b+r)],col,(a,b,r))
 if 'keep' not in options:
  if key=='398e25de6c96846676d9':
   for pts in [[(88,242),(182,262),(182,287),(88,266)],[(334,128),(427,109),(436,132),(342,152)]]:patch(pts,[222,220,221])
   for pts in [[(115,233),(154,230),(232,246),(218,255)],[(291,123),(305,109),(375,92),(405,99)]]:patch(pts,[40,55,153])
   rect(19,441,99,463,[40,55,153]);disk(312,442,29,[170,170,170]);disk(315,332,8,[57,68,60])
  elif key=='41a1f4d0b6ebdb1fac75':
   for pts in [[(207,144),(211,130),(254,143),(249,157)],[(208,338),(250,323),(255,337),(214,351)],[(242,106),(266,115),(268,125),(242,116)],[(242,365),(268,355),(266,365),(242,374)]]:patch(pts,[30,45,115])
   for pts in [[(191,145),(221,151),(217,158),(185,150)],[(185,330),(218,322),(223,330),(192,337)]]:patch(pts,[201,202,208])
  elif key=='f5242fc94a36706de0be':disk(220,243,29,[38,38,42])
  elif key=='1c87a577b67ccd0f6387':rect(345,158,430,230,[255,255,255])
  elif key=='209c8d8d2a114a16722a':im[:]=[47,52,61,255]
  elif key in ('0dd3873c4bacdf9588dc','69c0b1c88eb3d2e139e0','61a3e3fa9909fb02c9e3','34dfd3feeb4a9c21d81b','00666ea6caba0fdcf6f5') or re.fullmatch(r'(logo|badge|emblem|brand)([_ -].*)?',name):
   if key=='34dfd3feeb4a9c21d81b':im[:]=[36,37,40,255]
   elif key=='00666ea6caba0fdcf6f5':im[:]=[28,39,132,255]
   elif key in ('0dd3873c4bacdf9588dc','69c0b1c88eb3d2e139e0','61a3e3fa9909fb02c9e3'):drop.add(name);im[:]=0
   elif (im[:,:,3]<20).mean()>.55:drop.add(name);im[:]=0
   else:warnings.append('Amblem yüzeyi kontrol edilmeli • '+name)
 if 'platesOff' not in options and name in ('plate','nomer','numberplate','licenseplate','plateback1','plateback2','plateback3'):
  im[:]=[245,246,247,255]
 for a,b,c,d,col in masks.get(name,[]):rect(a*480,b*480,c*480,d*480,list(bytes.fromhex(col)))
 n=int(np.count_nonzero(np.any(original!=im,axis=2)))
 if n:edits.append(dict(texture=name,pixels=n,percent=round(n*100/(w*h),3),source=key))
 return im

def tris(o):return len(o.data.loop_triangles)
def tidy(o):
 used=set(p.material_index for p in o.data.polygons)
 for i in reversed(range(len(o.data.materials))):
  if i not in used:o.data.materials.pop(index=i)
def cut(o,indices):
 bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in indices],context='FACES')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00002)
 bm.to_mesh(o.data);bm.free();tidy(o)
def centerWheel(o):
 # Correct offsets between axle dummy and tire envelope before measuring radius.
 rot=o.matrix_world.to_3x3()
 yz=np.array([(rot@v.co)[1:] for v in o.data.vertices])
 delta=(yz.max(0)+yz.min(0))*.5
 if np.linalg.norm(delta)>.05*np.ptp(yz[:,1]):return
 local=rot.inverted()@Vector((0,*delta))
 o.data.transform(Matrix.Translation(-local));o.matrix_world=o.matrix_world@Matrix.Translation(local)
def simplifyPlate(o):
 # Replace embossed faces on a dedicated plate by the same local footprint.
 if 'platesOff' in options:return
 ids={i for i,m in enumerate(o.data.materials) if m.name.split('.')[0] in ('plate','nomer','licenseplate','numberplate')}
 if not ids:return
 bm=bmesh.new();bm.from_mesh(o.data)
 fs=[f for f in bm.faces if f.material_index in ids]
 if len(fs)>24:
  pts=np.array([v.co for f in fs for v in f.verts]);c=pts.mean(0)
  _,_,basis=np.linalg.svd(pts-c,full_matrices=False)
  if np.linalg.det(basis)<0:basis[2]*=-1
  uv=(pts-c)@basis.T;lo=uv.min(0);hi=uv.max(0);extent=hi-lo
  if .09<extent[0]<.65 and .045<extent[1]<.26 and extent[2]<.045:
   idx=fs[0].material_index
   bmesh.ops.delete(bm,geom=fs,context='FACES')
   cube=bmesh.ops.create_cube(bm,size=1)['verts'];extent[2]=max(extent[2],.006)
   for v in cube:
    v.co=Vector((np.array(v.co)*extent+(hi+lo)/2)@basis+c)
    for f in v.link_faces:f.material_index=idx;f.smooth=False
   bm.to_mesh(o.data)
 bm.free()
def refine(o,rim=False):
 # Split angular spans without stretching the source UVs or flattening tire profiles.
 bm=bmesh.new();bm.from_mesh(o.data)
 rot=o.matrix_world.to_3x3();inv=rot.inverted()
 def radial(v):
  p=rot@v.co;p.x=0;return p
 R=max(radial(v).length for v in bm.verts)
 for _ in range(2):
  edges=[];targets={}
  for e in bm.edges:
   a,b=map(radial,e.verts)
   if min(a.length,b.length)<(.835 if rim else .69)*R or abs(a.length-b.length)>.14*R:continue
   if (.124 if rim else .144)<a.angle(b)<(.66 if rim else .45):
    edges.append(e);targets[tuple(round(x,5) for x in (e.verts[0].co+e.verts[1].co)*.5)]=(a.length+b.length)*.5
  if not edges:break
  bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
  for v in bm.verts:
   r=targets.get(tuple(round(x,5) for x in v.co))
   if r:
    point=rot@v.co;v.co=inv@Vector((point.x,*(radial(v).normalized()*r)[1:]))
  bmesh.ops.triangulate(bm,faces=list(bm.faces))
 bm.to_mesh(o.data);bm.free()
 return R
def reduce(o,target):
 if target>=tris(o):return
 bpy.context.view_layer.objects.active=o
 m=o.modifiers.new('Profil','DECIMATE');m.ratio=max(4,target)/tris(o);m.use_collapse_triangulate=True
 if o.get('rim'):
  group=o.vertex_groups.new(name='Ring')
  rot=o.matrix_world.to_3x3()
  rr=[math.hypot(*(rot@v.co)[1:]) for v in o.data.vertices]
  maxR=max(rr)
  group.add([i for i,x in enumerate(rr) if x>.82*maxR],.82,'REPLACE')
  m.vertex_group=group.name;m.invert_vertex_group=True;m.vertex_group_factor=14
 bpy.ops.object.modifier_apply(modifier=m.name)
 if o.get('rim'):
  o.vertex_groups.clear();o['rim']=False
  if tris(o)>target+10:reduce(o,target)
def allocate(items,goal,weight):
 sizes=[tris(o) for o in items];weights=[weight(o)*n**.84 for o,n in zip(items,sizes)]
 lo,hi=0,1000
 for _ in range(32):
  mid=(lo+hi)/2
  if sum(min(n,max(14,w*mid)) for n,w in zip(sizes,weights))>goal:hi=mid
  else:lo=mid
 for o,w in zip(items,weights):reduce(o,int(max(14,w*lo)))
 for _ in range(10):
  extra=sum(tris(o) for o in items)-goal
  if extra<=0:return
  item=max(items,key=tris);reduce(item,tris(item)-extra-3)
def clone(o):
 c=o.copy();c.data=o.data.copy();bpy.context.collection.objects.link(c);return c
def export(level,items):
 for o in bpy.context.scene.objects:o.select_set(o in items)
 bpy.context.view_layer.objects.active=items[0]
 bpy.ops.export_scene.fbx(filepath=str(dest/f'LOD{level}.fbx'),use_selection=True,object_types={'MESH'},path_mode='RELATIVE',bake_anim=False,use_triangles=True,axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL')
def main():
 global imgs
 dest.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 mid,far=map(int,options[:2] or [28500,11500])
 if not (1500<=mid<=budget<=2000000 and (far==0 or 1500<=far<=mid)):raise ValueError('Yakın ≥ orta ≥ uzak ≥ 1500 olmalı')
 if 'mask' in options:
  for rule in options[options.index('mask')+1].split(';'):
   t,coords,rgb=rule.strip().split(':');a,b,c,d=map(float,coords.split(','))
   if not (0<=a<c<=1 and 0<=b<d<=1 and re.fullmatch('[0-9A-Fa-f]{6}',rgb)):raise ValueError('Geçersiz maske')
   masks.setdefault(t.lower(),[]).append((a,b,c,d,rgb))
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
 status('Jantlar ve lastik çevreleri ayrılıyor…')
 body=[];wheels=[];origin={};radius={};sourceCount=0
 for i,j in ats:
  name=names[i]
  if 'vlo' in name or '_dam' in name:continue
  o=obj(name,None,me=mesh(gs[j],name));o.matrix_world=world[i];sourceCount+=tris(o)
  remove={ma for (color,t),ma in materials.items() if t in drop}
  cut(o,{k for k,m in enumerate(o.data.materials) if m in remove})
  if not tris(o):bpy.data.objects.remove(o,do_unlink=True);continue
  simplifyPlate(o)
  origin[o]=o.name
  if re.search(r'wheel|teker|^tyre|^tire',name):wheels.append(o)
  else:body.append(o)
 bpy.context.view_layer.update()
 if len(wheels)!=2 or not body:raise ValueError('İki ayrı tekerlek pivotu ve gövde gerekli. Bulunan tekerlek '+str(len(wheels)))
 wheels.sort(key=lambda o:-o.location.y)
 for o in wheels:centerWheel(o);radius[o]=refine(o)
 f,r=wheels;v=f.location-r.location
 if v.y<.2:raise ValueError('Tekerlek eksenleri örtüşüyor')
 rot=Matrix.Rotation(math.asin((radius[f]-radius[r])/math.hypot(v.y,v.z))-math.atan2(v.z,v.y),4,'X')
 dz=radius[f]-(rot@f.location).z
 points=[(rot@o.matrix_world@Vector(p)).y for o in body+wheels for p in o.bound_box]
 scale=length/(max(points)-min(points)) if length else 1.
 transform=Matrix.Scale(scale,4)@Matrix.Translation((0,0,dz))@rot
 for o in body+wheels:o.matrix_world=transform@o.matrix_world
 bpy.context.view_layer.update()
 report=dict(source=sourceCount,edits=edits,warnings=warnings,levels=[],wheels=[])
 tire={};groups={}
 for i,o in enumerate(wheels):
  origin[o]=['wheel_front','wheel_rear'][i]
  report['wheels'].append(dict(name=origin[o],pivot=list(o.location),radius=radius[o]*scale))
  # Keep all rubber faces independent of the rim reduction.
  ids={i for i,m in enumerate(o.data.materials) if re.search('tyre|tire|thread|rubber|lastik',m.name.lower())}
  groups[o]=[]
  if ids and len(ids)<len(o.data.materials):
   t=clone(o);cut(t,set(range(len(o.data.materials)))-ids);tire[o]=t;cut(o,ids)
  else:warnings.append('Karma teker malzemesi • '+origin[o])
  # Separate the largest radial rim surface from disc, hub and caliper details.
  if len(o.data.materials)>1:
   radii=[0.]*len(o.data.materials)
   for face in o.data.polygons:
    p=o.matrix_world.to_3x3()@face.center;radii[face.material_index]=max(radii[face.material_index],math.hypot(p.y,p.z))
   ix=radii.index(max(radii));hub=clone(o);cut(hub,{ix});cut(o,set(range(len(radii)))-{ix})
   if tris(hub):groups[o].append(hub)
  o['rim']=True;groups[o].insert(0,o)
 for o in body+wheels:o.name='SRC_'+origin[o]
 if masks.keys()-seen:warnings.append('Bulunamayan maske • '+', '.join(masks.keys()-seen))
 if not edits:warnings.append('Tanımlı işaret bulunmadı. Doku kontrolü önerilir.')
 def priority(o):
  n=o.name.lower()
  return .42 if re.search('speedo|engine|baut|gear|bolt',n) else 1.62 if re.search('body|chassis|mudguard|fairing',n) else 1.
 if not far:
  far=min(mid,16500 if sourceCount>250000 else 11500)
 report['targets']=[budget,mid,far]
 for k,goal in enumerate((budget,mid,far)):
  status('LOD '+str(k)+' • yüzeyler ve jantlar işleniyor…')
  active=[]
  for o in wheels:
   pieces=list(map(clone,groups[o]));limit=int(goal*(.16 if k<2 else .178))
   if o in tire:
    t=clone(tire[o]);reduce(t,min(tris(t),int(limit*(.65 if k<2 else .52))))
    limit-=tris(t)
   allocate(pieces,limit,lambda x:1.85 if x==pieces[0] else 1)
   if k<2 and goal>=20000 and len(groups[o])>1:
    ring=clone(pieces[0]);refine(ring,True)
    if tris(ring)-tris(pieces[0])<goal*.043:
     bpy.data.objects.remove(pieces[0],do_unlink=True);pieces[0]=ring
    else:bpy.data.objects.remove(ring,do_unlink=True)
   if o in tire:pieces.append(t)
   for p in bpy.context.scene.objects:p.select_set(p in pieces)
   w=pieces[0];bpy.context.view_layer.objects.active=w
   if len(pieces)>1:bpy.ops.object.join()
   w.name=origin[o];active.append(w)
  nw=sum(map(tris,active));parts=list(map(clone,body))
  for o,p in zip(body,parts):p.name=origin[o]
  allocate(parts,goal-nw,priority)
  active+=parts;total=sum(map(tris,active))
  if total>goal:raise ValueError('Bu profil için üçgen bütçesi yetersiz • '+str(total))
  for o in active:tidy(o)
  report['levels'].append(dict(level=k,triangles=total,wheels=nw,parts={o.name:tris(o) for o in active}))
  export(k,active)
  for o in active:bpy.data.objects.remove(o,do_unlink=True)
 import runpy
 files={t:Path(img.filepath).name for t,img in imgs.items()}
 studio=runpy.run_path(str(Path(__file__).with_name('studio51.py')))['studio']
 shotScale=1 if 1.35<=scale*v.y<=1.65 else scale*v.y/1.49
 for k,level in enumerate(report['levels']):
  status('FBX kontrolü • LOD '+str(k))
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.fbx(filepath=str(dest/f'LOD{k}.fbx'),use_image_search=False)
  obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
  counts={o.name:tris(o) for o in obs}
  if not all(counts.get(n) for n in ('wheel_front','wheel_rear')):raise ValueError('FBX tekerlek kontrolü başarısız')
  missing=[i.name for i in bpy.data.images if i.source=='FILE' and not Path(bpy.path.abspath(i.filepath)).is_file()]
  if missing:raise ValueError('Eksik FBX görseli • '+str(missing))
  level.update(beforeExport=level['triangles'],triangles=sum(counts.values()),parts=counts,wheels=counts['wheel_front']+counts['wheel_rear'])
  level['groundMM']=[round(min((o.matrix_world@pt.co).z for pt in o.data.vertices)*1000,2) for o in obs if o.name in ('wheel_front','wheel_rear')]
  if 'preview' in options:
   status('Stüdyo • LOD '+str(k))
   studio(dest,k,obs,shotScale)
 stats=[v['triangles'] for v in report['levels']]
 (dest/'tri.json').write_text(json.dumps(stats))
 (dest/'rapor.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 page='<meta charset=utf-8><style>body{background:#101821;color:#eee;font:16px system-ui;margin:4%}img{width:32%;vertical-align:top}a{color:#68dcbc}small{color:#bbb}</style><h1>Motosiklet • 5.1</h1>'
 for k,n in enumerate(stats):page+=f'<a href="LOD{k}.fbx">LOD {k} · {n:,} üçgen</a>　　 '
 page+='<p><a href="rapor.json">İşlem raporu</a> · İşaretleri ve geçişleri yakından kontrol et.</p>'
 for n in ('mesafe0','mesafe1','mesafe2','yan','arka','jant'):
  if (dest/(n+'.png')).exists():page+=f'<a href="{n}.png"><img src="{n}.png"></a> '
 page+='<p>'+html.escape(' • '.join(dict.fromkeys(warnings)))+'</p><h2>Doku kontrolü</h2>'
 for t in sorted(imgs):
  path='Textures/'+files[t]
  page+=f'<a href="{path}">{html.escape(t)}</a>　'
 if imgs:page+=Path(__file__).with_name('mask51.html').read_text()
 (dest/'Sonuclar.html').write_text(page)
 status('Hazır • '+' / '.join(map(str,stats))+' üçgen • Doku kontrolü için Karşılaştır’a bas.')
try:main()
except Exception as error:status('Hata • '+str(error));raise
