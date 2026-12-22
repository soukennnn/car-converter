import bpy,sys,json
from pathlib import Path
from mathutils import Vector
def studio(folder,k,obs,scale=1):
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=5;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.render.resolution_percentage=100
 sc.world=bpy.data.worlds.new('studio');sc.world.color=(.54,.58,.67)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.003));floor=bpy.context.object
 m=bpy.data.materials.new('zemin');m.diffuse_color=(.18,.21,.26,1);floor.data.materials.append(m)
 for pos,pow in [((3,4,5),550),((-3,-2,3),650),((1,-4,2),200)]:
  bpy.ops.object.light_add(type='AREA',location=Vector(pos)*scale);light=bpy.context.object;light.data.energy=pow*scale**2;light.data.shape='DISK';light.data.size=4*scale;light.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add();cam=sc.camera=bpy.context.object;cam.data.lens=54
 def render(name,vec,d,size,target=(0,0,.59)):
  target=Vector(target)*scale;cam.location=target+Vector(vec).normalized()*scale*d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  sc.render.resolution_x=size;sc.render.resolution_y=int(size*.69);sc.render.filepath=str(folder/(name+'.png'));bpy.ops.render.render(write_still=True)
 if k==0:
  render('yan',(1,.14,.135),3.92,1100)
  render('arka',(-1,-.83,.38),3.94,960)
  render('jant',(1,.31,.13),2.04,960,(0,.69,.398))
 render('mesafe'+str(k),(-1,.65,.29),[3.86,4.6,7][k],960)
