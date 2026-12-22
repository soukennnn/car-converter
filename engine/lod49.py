"""Build a distant mesh from the validated display model. Preserve hierarchy and material slots."""
import shutil
from collections import Counter
def cluster49(source,goal):
    pts=np.array([v.co[:] for v in source.vertices])
    tris=np.array([f.vertices[:] for f in source.polygons])
    if not len(tris) or tris.shape[1]!=3:return source
    # Collapse tiny disconnected fasteners together before sacrificing any large panels.
    extent=max(np.ptp(pts,axis=0))
    lo,hi=0.,extent
    chosen=None
    for _ in range(15):
        step=(lo+hi)/2
        _,rev=np.unique(np.floor((pts-pts.min(0))/step+.5),axis=0,return_inverse=True)
        rev=rev.ravel()
        a,b,c=rev[tris].T
        keep=(a!=b)&(b!=c)&(a!=c)
        # Keep one face per triangle. Duplicate faces vanish on FBX reimport
        # and cause flicker or inflated counts in other importers.
        ids=np.flatnonzero(keep)
        _,first=np.unique(np.sort(rev[tris[ids]],axis=1),axis=0,return_index=True)
        keep[:]=False
        keep[ids[first]]=True
        n=int(keep.sum())
        if n>goal:lo=step
        else:hi=step
        if n and (chosen is None or abs(goal-n)<chosen[0]):chosen=(abs(goal-n),rev,keep)
    if not chosen:return source
    _,rev,keep=chosen
    # Use original loop coordinates (each side of an atlas seam stays in its UV island).
    co=np.array([np.bincount(rev,weights=k)/np.bincount(rev) for k in pts.T]).T
    m=bpy.data.meshes.new("LOD49")
    m.from_pydata(co.tolist(),[],rev[tris[keep]].tolist())
    for mat in source.materials:m.materials.append(mat)
    for f,j in zip(m.polygons,np.flatnonzero(keep)):
        f.material_index=source.polygons[int(j)].material_index
        f.use_smooth=source.polygons[int(j)].use_smooth
    for u in source.uv_layers:
        layer=m.uv_layers.new(name=u.name)
        arr=np.empty(len(source.loops)*2,np.float32);u.data.foreach_get("uv",arr)
        layer.data.foreach_set("uv",arr.reshape((-1,6))[keep].ravel())
    m.update()
    return m

def reduce49(source, goal):
    if goal>=len(source.polygons): return source
    bm=bmesh.new()
    bm.from_mesh(source)
    # Collapse coincident FBX split vertices without destroying per-corner UVs.
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.000008)
    bm.normal_update()
    me=source.copy()
    bm.to_mesh(me);bm.free();me.update()
    ob=bpy.data.objects.new('reduce49',me)
    bpy.context.collection.objects.link(ob)
    mod=ob.modifiers.new("QEM","DECIMATE")
    mod.use_collapse_triangulate=True
    graph=bpy.context.evaluated_depsgraph_get()
    try:
        ratio=min(1,goal/max(len(me.polygons),1))
        best=None
        for _ in range(3):
            mod.ratio=ratio;graph.update()
            cand=bpy.data.meshes.new_from_object(ob.evaluated_get(graph))
            n=len(cand.polygons)
            if n and (best is None or abs(n-goal)<abs(len(best.polygons)-goal)):best=cand
            if abs(n-goal)<=2 or not n or ratio>=1:break
            ratio=min(1,ratio*goal/n)
        if best is None or len(best.polygons)>max(goal+5,goal*1.1):
            clustered=cluster49(source,goal)
            if best is None or abs(len(clustered.polygons)-goal)<abs(len(best.polygons)-goal):best=clustered
        return best or source
    finally:
        bpy.data.objects.remove(ob,do_unlink=True)

def score49(src,low):
    if src==low:return 0.
    def tree(m):return BVHTree.FromPolygons([v.co for v in m.vertices],[p.vertices[:] for p in m.polygons],all_triangles=True)
    def delta(m,bvh):
        faces=sorted(m.polygons,key=lambda f:-f.area)
        samples=faces[:100]+faces[100::max(1,len(faces)//160)]
        ds=[bvh.find_nearest(f.center)[3] for f in samples]
        return max(ds,default=0.)*.4+float(np.percentile(ds,95))*.6
    return max(delta(src,tree(low)),delta(low,tree(src)))

def distant49(objects,limit,rr):
    def simplify(mesh, goal):
        # Retain the low, disconnected sump and mounts. QEM alone can discard
        # every face there, leaving orphan vertices and false FBX bounds.
        if not red75 or owners[mesh].name != 'motor_bolmesi' or len(mesh.polygons)<=goal:
            return reduce49(mesh, goal)
        z=min(v.co.z for v in mesh.vertices)+rr*.65
        def section(lower):
            bm=bmesh.new()
            bm.from_mesh(mesh)
            skip=[f for f in bm.faces if (min(v.co.z for v in f.verts)<z)!=lower]
            bmesh.ops.delete(bm,geom=skip,context='FACES')
            copy=mesh.copy()
            bm.to_mesh(copy)
            bm.free()
            copy.update()
            return copy
        fixed=section(True)
        n=len(fixed.polygons)
        if not 0<n<goal//3:
            return reduce49(mesh, goal)
        low=reduce49(section(False),goal-n)
        bm=bmesh.new()
        bm.from_mesh(low)
        bm.from_mesh(fixed)
        bm.to_mesh(low)
        bm.free()
        low.update()
        return low
    counts=Counter(o.data for o in objects)
    owners={o.data:o for o in objects}
    groups={}
    for m,o in owners.items():
        name=o.name.lower()
        pts=np.asarray([v.co[:] for v in m.vertices])
        if not len(pts) or not m.polygons:continue
        extent=np.ptp(pts,0)
        area=sum(f.area for f in m.polygons)
        n=len(m.polygons)
        tire=name.startswith('lastik_')
        shell=name.startswith(('govde','kapi_','kaput','bagaj','tampon','dis_panel','cam','far','stop','panjur'))
        painted=any(a and a.name.startswith('boya') for a in m.materials)
        interior=name.startswith(('konsol','ic','direksiyon','koltuk','doseme','motor_bolmesi','anten','hava','silecek'))
        span=sorted(extent)[-2]
        protected=any(a and a.name.startswith(('plaka_','logo_','cam','glass')) for a in m.materials)
        # A wire or an antenna must not claim the same budget as a wheel arch.
        role='teker' if tire else 'ic' if interior else 'panel' if shell or painted or span>rr*2 else 'detay'
        weight=(max(area,1e-6)/rr**2)**.52*n**.35
        weight*=dict(teker=1.1,ic=.19,panel=1.65,detay=.56)[role]
        floor=min(n, max(6, int(min(64,n*.28)) if protected else 0, int(min(690,limit*.052)) if tire else 0))
        cap=n if role!='ic' else min(n,max(20,int(n*.35)))
        groups[m]=[n,weight,floor,max(floor,cap),role]
    # The middle level should retain small parts rather than stripping its interior.
    if limit>=24000:
        for m,row in groups.items():
            row[1]=row[0]*(.60 if row[-1]=='ic' else 1.05 if row[-1]=='panel' else 1.)
            row[3]=row[0]
    if red75:
        for m,row in groups.items():
            name=owners[m].name
            row[1]=row[0]*(.44 if row[-1]=='ic' else .87 if row[-1]=='teker' else 1.19 if name.startswith(('govde','kapi','kaput','cam','bagaj')) else .85)
            row[2]=min(row[0],max(row[2],int(row[0]*.16),60))
            row[3]=row[0]
    def assign(k):
        return {m:min(cap,max(floor,int(w*k))) for m,(n,w,floor,cap,role) in groups.items()}
    def size(plan):return sum(counts[m]*v for m,v in plan.items())
    a,b=0.,1.
    while size(assign(b))<limit and b<1e7:b*=2
    for _ in range(30):
        mid=(a+b)/2
        if size(assign(mid))>limit*(.988 if limit>=24000 else .95):b=mid
        else:a=mid
    plan=assign(a)
    low={m:simplify(m,g) for m,g in plan.items()}

    def total():return sum(len(v.polygons)*counts[m] for m,v in low.items())
    def loss(m):
        if groups[m][-1]=='ic':return 0.
        return score49(m,low[m])/rr
    errors={m:loss(m) for m in low}
    improved=[]
    for m in sorted(low,key=lambda m:(groups[m][-1] in ('panel','teker'),errors[m]),reverse=True):
        if errors[m]<.035:continue
        old=len(low[m].polygons)
        goal=min(len(m.polygons),old+max(0,(limit-total()-4)//counts[m]),max(old+24,int(old*1.5)))
        if goal<=old:continue
        trial=simplify(m,goal)
        if total()+(len(trial.polygons)-old)*counts[m]>limit:continue
        e=score49(m,trial)/rr
        if e<errors[m]:
            low[m]=trial;errors[m]=e;improved.append(owners[m].name)
    if total()>limit:
        for m in sorted(low,key=lambda m:(groups[m][-1]!='ic',-len(low[m].polygons))):
            if total()<=limit:break
            old=len(low[m].polygons)
            goal=max(groups[m][2],old-(total()-limit)//counts[m]-4)
            if goal<old:
                cand=simplify(m,goal)
                if len(cand.polygons)<old:low[m]=cand;errors[m]=loss(m)
    if total()>limit:raise ValueError('Uzak model güvenli parça sınırına sığmadı. Üçgen hedefini artırın.')
    records=[]
    for m,v in low.items():
        if m!=v:
            if groups[m][-1]=='teker':
                round49(m,v)
                errors[m]=loss(m)
            if red75:
                tree=BVHTree.FromPolygons([x.co for x in m.vertices],[x.vertices[:] for x in m.polygons],all_triangles=True)
                for x in v.vertices:
                    pt,_,_,d=tree.find_nearest(x.co)
                    if d>.010:x.co=pt
                if groups[m][-1]=='ic':
                    a=np.array([x.co[:] for x in m.vertices]);b=np.array([x.co[:] for x in v.vertices])
                    scale=np.clip(np.ptp(a,0)/np.maximum(1e-6,np.ptp(b,0)),.9,1.15)
                    for x,pt in zip(v.vertices,(b-(b.max(0)+b.min(0))*.5)*scale+(a.max(0)+a.min(0))*.5):x.co=pt
                if owners[m].name=='motor_bolmesi':
                    z0=min(x.co.z for x in v.vertices)
                    for x in v.vertices:x.co.z=z0+.96*(x.co.z-z0)
                if owners[m].name=='doseme':
                    z0=min(x.co.z for x in v.vertices)
                    for x in v.vertices:x.co.z=z0+.972*(x.co.z-z0)
                v.update()
                errors[m]=loss(m)
            restore(m,v)
            if red75:
                if owners[m].name.startswith(('govde','kapi_','kaput','bagaj')):fit_clearcoat(m,v)
        records.append(dict(parca=owners[m].name,adet=counts[m],girdi=len(m.polygons),cikti=len(v.polygons),tur=groups[m][-1],sapma_mm=round(errors[m]*rr*1000,2) if groups[m][-1]!='ic' else None))
    for o in objects:
        if o.data in low:o.data=low[o.data]
    return records,improved

def round49(src,mesh):
    # Fit only the tread of round, upright wheels; leave the spoke design intact.
    pts=np.array([v.co[:] for v in src.vertices])
    wide=np.ptp(pts,0)
    axis=int(np.argmin(wide))
    j,k=[a for a in range(3) if a!=axis]
    if wide[j]<1e-6 or wide[axis]>.77*wide[j] or abs(wide[j]-wide[k])>.06*wide[j]:return
    center=(pts.min(0)+pts.max(0))*.5
    radii=np.linalg.norm((pts-center)[:,[j,k]],axis=1)
    r=np.percentile(radii,99)
    if r<1e-4:return
    for v in mesh.vertices:
        a=v.co[j]-center[j];b=v.co[k]-center[k]
        d=math.hypot(a,b)
        if .976*r<d<1.028*r:
            v.co[j]=center[j]+a*r/d
            v.co[k]=center[k]+b*r/d
    mesh.update()

def paint49(objects):
    # Match only untextured GTA paint placeholders to a single flat paint map.
    # Never recolour explicit liveries, tinted windows or interior leather.
    panels=[o for o in objects if o.name.startswith(('govde','kapi_','kaput','bagaj','tampon'))]
    surfaces=defaultdict(float)
    for ob in panels:
        for f in ob.data.polygons:
            if not ob.data.materials:continue
            m=ob.data.materials[f.material_index]
            if m and m.name.startswith('boya'):surfaces[m]+=f.area
    if not surfaces:return
    main=max(surfaces,key=surfaces.get)
    im=photo44(main)
    if not im or im.filepath not in raster44:return
    rgba=raster44[im.filepath].reshape(-1,4)
    if np.ptp(rgba[:,:3],axis=0).max()>1:return
    for o in objects:
        for i,m in enumerate(o.data.materials):
            if m and m!=main and m.name.startswith('boya') and not photo44(m) and m.diffuse_color[:]==main.diffuse_color[:]:
                o.data.materials[i]=main
                layout43['onarim'].append(dict(parca=o.name,islem='Düz ana boya ile eşlendi'))

def from_near49(folder):
    global rad,wheel_method
    report=json.loads((folder/'rapor.json').read_text())
    rad=report['teker_yaricap_m']
    status('V5.0 • Uzak model, yüzey ve teker kontrolleri')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(folder/'arac.fbx'),use_custom_normals=True)
    shutil.copytree(folder/'Textures',dest/'Textures',dirs_exist_ok=True)
    for im in bpy.data.images:
        if im.filepath:
            path=dest/'Textures'/Path(bpy.path.abspath(im.filepath)).name
            if path.exists():im.filepath=str(path)
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    records,improved=distant49(objs,budget,rad)
    wheel_method='V5.0 • Ortak referans, teker başına korumalı bütçe'
    report.update(hedef=budget,cikti=sum(i['cikti']*i['adet'] for i in records),parcalar=records,v4={},v49=dict(referans=report['cikti'],onarilan=improved))
    for row in records:
        if row['tur']=='panel' and (row['sapma_mm'] or 0)>rad*120:
            report['uyarilar'].append('Uzak paneli görsel kontrol edin • '+row['parca'])
    report['v44']['sonra']=counts44(objs)
    report['v44']['alanlar']=[a for a in report['v44']['alanlar'] if any(m and m.name==a[1] for o in objs for m in o.data.materials)]
    report['uyarilar']=[s for s in report['uyarilar'] if not s.startswith('Hedef yaklaşık')]
    bpy.ops.export_scene.fbx(filepath=str(dest/'arac.fbx'),object_types={'MESH','EMPTY'},bake_anim=False,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',path_mode='RELATIVE',use_triangles=True)
    (dest/'rapor.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
