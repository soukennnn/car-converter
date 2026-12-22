def detail50(items,wheel,rad):
 bpy.context.view_layer.update()
 tags=set(m.name.lower().split('.')[0] for o,_,_ in items for m in o.data.materials)
 sedan='passat_limo_int' in tags
 compact='bejderi' in tags and 'nodamage_lod0' in tags
 rally='impreza08_engine11' in tags
 # Remove the relief as well as the printed mark. Regions are in wheel-radius units.
 neutral=bpy.data.materials.new('sade_metal');neutral.diffuse_color=(.046,.058,.07,1)
 neutral.use_nodes=True;neutral.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=neutral.diffuse_color
 for o,_,_ in items:
  me=o.data
  if sedan and o.name=='windscreen':o.location+=Vector((0,.005,.009))*(rad/.326)
  if o==wheel:
   # Replace only central hub graphics. Do not affect spokes, tyre, or bolts.
   ix=[f.index for f in me.polygons if f.center.x>.07*rad and math.hypot(f.center.y,f.center.z)<rad*.105 and max(math.hypot(me.vertices[j].co.y,me.vertices[j].co.z) for j in f.vertices)<.14*rad]
   if ix:
    me.materials.append(neutral)
    for i in ix:me.polygons[i].material_index=len(me.materials)-1
   continue
  if not o.name.startswith(('govde','bagaj','tampon_on','kaput','dis_panel')):continue
  v=np.array([o.matrix_world@a.co for a in me.vertices])
  if not len(v):continue
  faces=np.array([f.vertices[:] for f in me.polygons]);tri=v[faces];p=tri.mean(1)
  small=np.max(np.ptp(tri,axis=1),axis=1)<rad*.44
  paint=np.array([me.materials[f.material_index].name.startswith('boya') for f in me.polygons])
  for side in [-1,1]:
   # Cluster dense centrally positioned metal inserts near the outer skin.
   part=small & ~paint & (abs(p[:,0])<.28*rad)&(p[:,1]*side>rad*4.4)&(p[:,2]>1.36*rad)&(p[:,2]<3.1*rad)
   if part.sum()<55:continue
   best=None
   for z in np.arange(1.4,3.1,.06)*rad:
    f=part&(abs(p[:,2]-z)<rad*.19)
    if f.sum()<55:continue
    depth=np.percentile(p[f,1]*side,90)
    f&=(p[:,1]*side>depth-rad*.095)
    if f.sum()<55:continue
    lo,hi=p[f].min(0),p[f].max(0)
    w,_,h=hi-lo
    if abs(hi[0]+lo[0])>rad*.10 or not .14*rad<w<.59*rad or h<.10*rad:continue
    if best is None or f.sum()>best[0]:best=(f.sum(),depth,(lo[2]+hi[2])/2)
   if not best:continue
   _,depth,z=best
   if sedan and o.name=='govde':z=rad*1.89
   if sedan and o.name=='bagaj':z=rad*2.62
   if compact and o.name=='bagaj':z=rad*2.45
   radius=.29*rad if not rally else .154*rad
   mask=small & (np.hypot(p[:,0],p[:,2]-z)<radius) & (abs(p[:,1]*side-depth)<rad*.115) & ~paint
   if mask.sum()<38:continue
   me.materials.append(neutral)
   for i in np.flatnonzero(mask):
    me.polygons[int(i)].material_index=len(me.materials)-1
   # Flatten isolated relief without moving vertices shared with the body.
   isolated=np.setdiff1d(faces[mask],faces[~mask])
   inv=o.matrix_world.inverted()
   for i in isolated:
    x,y,h=v[i];me.vertices[int(i)].co=inv@Vector((x,side*(depth+.001),h))
   me.update()
   print("Sade yüzey",o.name,side,int(mask.sum()),z,flush=True)
