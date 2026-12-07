# Pipeline humains — contrôle : pénétration vêtements/corps sur toutes les animations.
# % de sommets du vêtement à plus de 4 mm sous la peau, moins le même % en pose de repos (les ourlets rentrent volontairement).
import bpy
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
PIECES=globals().get('PIECES',('apron','skirt','top_tee','top_long','pants','shorts','shoes'))
def evm(o):
    oe=o.evaluated_get(dg); m=oe.to_mesh(); M=o.matrix_world
    V=[M@v.co for v in m.vertices]; P=[tuple(p.vertices) for p in m.polygons]; oe.to_mesh_clear(); return V,P
def inside(body,g):
    V,P=evm(body); bv=BVHTree.FromPolygons(V,P); GV,_=evm(g); n=0
    for p in GV:
        loc,nr,_,_=bv.find_nearest(p)
        if loc and (p-loc).dot(nr)<-0.004: n+=1
    return 100*n/len(GV)
REPORT={}
for s in globals().get('SEXES','MF'):
    rig=bpy.data.objects['RIG_'+s]; body=bpy.data.objects['LP_'+s]; act0=rig.animation_data.action
    G=[bpy.data.objects[f'{n}_{s}'] for n in PIECES if f'{n}_{s}' in bpy.data.objects]
    rig.data.pose_position='REST'; dg.update(); base={g.name:inside(body,g) for g in G}; rig.data.pose_position='POSE'
    for a in [x for x in bpy.data.actions if x.name.startswith(s+'_')]:
        rig.animation_data.action=a; f0,f1=map(int,a.frame_range); w={}
        for f in range(f0,f1+1,max(1,(f1-f0)//8)):
            sc.frame_set(f); dg.update()
            for g in G: w[g.name]=max(w.get(g.name,0),round(inside(body,g)-base[g.name],1))
        REPORT[a.name]=w
    rig.animation_data.action=act0
for k,v in REPORT.items(): print(k,v)
