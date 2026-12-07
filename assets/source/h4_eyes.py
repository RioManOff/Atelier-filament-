# Pipeline humains — étape 4 : globes oculaires légers (sclère + iris texturé teintable), skinnés sur les os eye.L/eye.R
import bpy, bmesh, math, numpy as np, os
from mathutils import Vector
TEX=r"C:\Users\rioma\Desktop\mon jeu\assets\textures\characters"
R_EYE=0.0124; IRIS=math.radians(33); PUPIL=0.33   # demi-angle de l'iris ; pupille en fraction du rayon d'iris
def iris_png(path,N=256):
    y,x=np.mgrid[0:N,0:N]/(N-1)*2-1; r=np.sqrt(x*x+y*y); a=np.arctan2(y,x)
    rng=np.random.default_rng(3); fib=np.zeros_like(r)
    for k in (23,41,67,97): fib+=np.sin(a*k+rng.uniform(0,6))*0.5/len((23,41,67,97))
    v=0.62+0.25*fib*(r<1)-0.30*np.clip((r-0.75)/0.25,0,1)                # fibres + limbe sombre
    v=v*np.clip(0.55+0.45*(r/0.5),0,1.2)                                  # collerette plus claire autour de la pupille
    v=np.where(r<PUPIL,0.02,v); v=np.where(r>1,0.85,v)
    img=np.dstack([v,v,v,np.ones_like(v)]).astype(np.float32).clip(0,1)
    im=bpy.data.images.new('iris_tex',N,N); im.pixels[:]=img[::-1].ravel(); im.filepath_raw=path; im.file_format='PNG'; im.save(); bpy.data.images.remove(im)
def mats():
    if 'EYE_SCLERA' not in bpy.data.materials:
        m=bpy.data.materials.new('EYE_SCLERA'); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value=(.86,.83,.80,1); b.inputs['Roughness'].default_value=.25
    if 'EYE_IRIS' not in bpy.data.materials:
        m=bpy.data.materials.new('EYE_IRIS'); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.join(TEX,'iris.png'),check_existing=True)
        nt.links.new(t.outputs['Color'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.2
    return bpy.data.materials['EYE_SCLERA'],bpy.data.materials['EYE_IRIS']
def eye(sex,side):
    rig=bpy.data.objects['RIG_'+sex]; bone=rig.data.bones['eye.'+side]; c=bone.head_local.copy()
    name=f'EYE_{sex}.{side}'
    if name in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[name])
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=12,radius=R_EYE)
    bmesh.ops.rotate(bm,verts=bm.verts,cent=(0,0,0),matrix=__import__('mathutils').Matrix.Rotation(math.radians(90),3,'X'))  # pôle vers -Y (regard)
    uvl=bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        cen=f.calc_center_median().normalized(); f.material_index=1 if cen.dot(Vector((0,-1,0)))>math.cos(IRIS) else 0
        f.smooth=True
        for l in f.loops:
            d=l.vert.co.normalized(); s=math.sin(IRIS)
            l[uvl].uv=(0.5+d.x/s*0.5,0.5+d.z/s*0.5)   # projection plane frontale : le disque d'iris remplit la texture
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    sc,ir=mats(); me.materials.append(sc); me.materials.append(ir)
    for v in me.vertices: v.co+=c
    g=o.vertex_groups.new(name='eye.'+side); g.add(list(range(len(me.vertices))),1.0,'REPLACE')
    md=o.modifiers.new('Armature','ARMATURE'); md.object=rig; o.parent=rig
    return o
iris_png(os.path.join(TEX,'iris.png'))
for s in globals().get('SEXES','MF'):
    for sd in 'LR': print(eye(s,sd).name)
