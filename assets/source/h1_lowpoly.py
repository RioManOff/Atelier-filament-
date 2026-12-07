# Pipeline humains — étape 1 : maillages haute (HP, pour la cuisson) et basse résolution (LP, pour le jeu)
# Source : Blender Studio "Human Base Meshes" v1.2 (CC0) — assets/source/human_base_meshes_bundle.blend
import bpy
def ovr(o): return bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o])
def dup(o,name):
    n=o.copy(); n.data=o.data.copy(); n.name=n.data.name=name; bpy.context.scene.collection.objects.link(n); return n
SRC=r"C:\Users\rioma\Desktop\mon jeu\assets\source\human_base_meshes_bundle.blend"
BODIES=(('M','GEO-body_male_realistic'),('F','GEO-body_female_realistic'))
need=[s for _,s in BODIES if s not in bpy.data.objects]
if need:
    with bpy.data.libraries.load(SRC,link=False) as (a,b): b.objects=need+[n+'.eye.L' for n in need]+[n+'.eye.R' for n in need]
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
for sex,src in BODIES:
    s=bpy.data.objects[src]; s.location.x=0
    for nm in ('HP_'+sex,'LP_'+sex):
        if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
    hp=dup(s,'HP_'+sex); hp.modifiers['Multires'].levels=2            # ~169k faces, source de cuisson
    with ovr(hp): bpy.ops.object.modifier_apply(modifier='Multires')
    lp=dup(s,'LP_'+sex)                                                # maillage de jeu
    with ovr(lp): bpy.ops.object.multires_base_apply(modifier='Multires')
    lp.modifiers.remove(lp.modifiers['Multires'])
    d=lp.modifiers.new('u','DECIMATE'); d.decimate_type='UNSUBDIV'; d.iterations=1
    with ovr(lp): bpy.ops.object.modifier_apply(modifier='u')
    # pas de décimation par fusion : elle casse les coutures UV (le budget est tenu en retirant la peau cachée sous les vêtements)
    print(sex,'HP',len(hp.data.polygons),'LP tris',sum(len(p.vertices)-2 for p in lp.data.polygons))
