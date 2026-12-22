def redwheel(ob):
 global wheel_method
 src=ob.data
 rims={j for j,m in enumerate(src.materials) if m.name.startswith('jant_grafit')}
 assert rims
 ob.data=section43(src,rims)
 collapse(ob,3550,'rim')
 rest=section43(src,set(range(len(src.materials)))-rims)
 bm=bmesh.new();bm.from_mesh(ob.data);bm.from_mesh(rest);bm.to_mesh(ob.data);bm.free();ob.data.update()
 restore(src,ob.data)
 wheel_method='Orijinal lastik profili, çift kollu jant, havalandırmalı disk ve bijonlar'

def tread75(me):
 # Develop tyre cross section by arc length, with a continuous angular wrap.
 ix=next(i for i,m in enumerate(me.materials) if m.name=='tire')
 mat=me.materials[ix]
 uv=me.uv_layers.active.data
 for f in me.polygons:
  if f.material_index!=ix:continue
  angle=math.atan2(f.center.z,f.center.y)
  for j in f.loop_indices:
   x,y,z=me.vertices[me.loops[j].vertex_index].co*(.35148/rad)
   v=angle+math.remainder(math.atan2(z,y)-angle,math.tau)
   u=abs(x)+max(0,.35-math.hypot(y,z))
   uv[j].uv=(.5+math.copysign(u,x)/.45,v/math.tau)
 y,x=np.mgrid[0:1024,0:512]
 x=(x+.5-256)/256
 a=abs(x);v=(y+.5)/1024
 noise=np.random.default_rng(73).normal(0,1.95,size=a.shape)
 value=np.where(a<.59,40.,32.)+noise
 for t in (.145,.425):
  value-=21*(abs(a-t)<.022)
  value+=6*(abs(a-t-.024)<.006)
 line=(v*64+np.where(x>0,.43,0)+a*(.44+1.12*a))%1
 value-=np.where((line<.13)&(a>.28)&(a<.694),18.,0.)
 value+=np.where((line>.13)&(line<.19)&(a>.28)&(a<.68),6.,0.)
 value-=np.where(((v*64-a*.76)%1<.083)&(a>.045)&(a<.31),14.,0.)
 for t in (.745,.77,.919):value+=6*(abs(a-t)<.006)
 rgba=np.stack([value,value+.5,value+1.3,np.full_like(value,255)],2).clip(0,255).astype('u1')
 path=Path(rawdir44.name)/'sport_tire.png';page44(rgba,path);raster44[str(path)]=rgba
 tree=mat.node_tree
 for node in tree.nodes:
  if node.type=='TEX_IMAGE':node.image=bpy.data.images.load(str(path))
 b=tree.nodes.get('Principled BSDF')
 b.inputs['Roughness'].default_value=.66

def tail75(ob):
 me=ob.data
 for name,val in [('karbon_ic',.003),('nikel',.125)]:
  m=bpy.data.materials.new(name);m.use_nodes=True
  m.diffuse_color=(val,val,val,1)
  m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=m.diffuse_color
  me.materials.append(m)
 for f in me.polygons:
  x,y,z=(f.center+ob.location)*(.35148/rad)
  radius=math.hypot(min(abs(abs(x)-.273),abs(abs(x)-.387)),z-.353)
  if y< -2.06 and radius<.054:
   f.material_index=len(me.materials)-(2 if radius<.035 else 1)
