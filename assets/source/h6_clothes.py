# Pipeline humains — étape 6 : vêtements, chaussures, cheveux, barbe, tablier, jupe, lunettes, casquette.
# Les pièces "moulées" sont dérivées des faces du corps (même poids de skinning, mêmes clés heavy/slim) -> déformation identique, pas de traversée.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import intersect_point_line
def sm(x,a,b):
    t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
def lm(sex):
    B=bpy.data.objects['RIG_'+sex].data.bones; h=lambda n:B[n].head_local.copy(); t=lambda n:B[n].tail_local.copy()
    return dict(hips=h('hips').z,spine=h('spine').z,chest=h('chest').z,neck=h('neck').z,head=h('head').z,top=t('head').z,
                sho=h('upper_arm.L'),elb=h('forearm.L'),wri=h('hand.L'),knee=h('shin.L').z,ank=h('foot.L').z,eye=h('eye.L'),
                hip=h('thigh.L'))
def dom(lp):
    G={g.index:g.name for g in lp.vertex_groups}; out=[]
    for v in lp.data.vertices:
        g=max(v.groups,key=lambda g:g.weight,default=None); out.append(G[g.group].split('.')[0] if g else '')
    return out
def armt(c,L):   # position le long du bras : 0 épaule, 1 coude, 2 poignet (x en valeur absolue)
    p=Vector((abs(c.x),c.y,c.z)); _,f1=intersect_point_line(p,L['sho'],L['elb']); _,f2=intersect_point_line(p,L['elb'],L['wri'])
    return f1 if f1<1 else 1+f2
ARM={'upper_arm','forearm','shoulder'}; HAND={'hand','fingers','fingers2','thumb','thumb2'}; LEG={'thigh','shin'}; FOOT={'foot','toe'}
def garment(sex,name,pred,off,hem=0.012,sole=False,mat=None,cuts=(),smooth=0):
    """pred : sélection large des faces du corps ; cuts : plans (P, n, zone) -> coupe nette, on garde (c-P).n<0 dans la zone."""
    from mathutils.kdtree import KDTree
    lp=bpy.data.objects['LP_'+sex]; rig=bpy.data.objects['RIG_'+sex]; me=lp.data; L=lm(sex); D=dom(lp)
    oname=f'{name}_{sex}'
    if oname in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[oname])
    vin=[pred(v.co,D[v.index],L) for v in me.vertices]
    faces=[p for p in me.polygons if sum(vin[i] for i in p.vertices)>=len(p.vertices)-1]
    used=sorted({i for p in faces for i in p.vertices}); idx={o:n for n,o in enumerate(used)}
    bm=bmesh.new(); vs=[bm.verts.new(me.vertices[o].co) for o in used]
    uvsrc=me.uv_layers['UVMap'].data; uvl=bm.loops.layers.uv.new('UVMap')
    for p in faces:
        try: f=bm.faces.new([vs[idx[i]] for i in p.vertices])
        except ValueError: continue
        for l,li in zip(f.loops,p.loop_indices): l[uvl].uv=uvsrc[li].uv
    for P,n,zone in cuts(L) if callable(cuts) else cuts:
        P=Vector(P); n=Vector(n).normalized()
        g=[x for x in list(bm.verts)+list(bm.edges)+list(bm.faces) if zone((x.co if isinstance(x,bmesh.types.BMVert) else (x.verts[0].co+x.verts[1].co)/2 if isinstance(x,bmesh.types.BMEdge) else x.calc_center_median()))]
        bmesh.ops.bisect_plane(bm,geom=g,plane_co=P,plane_no=n,clear_outer=False,clear_inner=False)
        bad=[f for f in bm.faces if zone(f.calc_center_median()) and (f.calc_center_median()-P).dot(n)>0]
        bmesh.ops.delete(bm,geom=bad,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
    # nettoyage des petits morceaux isolés (îlots < 12 faces)
    seen=set()
    for f in list(bm.faces):
        if f in seen or not f.is_valid: continue
        isl=[f]; st=[f]; seen.add(f)
        while st:
            x=st.pop()
            for e in x.edges:
                for y in e.link_faces:
                    if y not in seen: seen.add(y); isl.append(y); st.append(y)
        if len(isl)<12: bmesh.ops.delete(bm,geom=isl,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
    for f in bm.faces: f.smooth=True
    bm.normal_update(); bm.verts.ensure_lookup_table(); bm.verts.index_update()
    B={v:v.co.copy() for v in bm.verts}                          # position sur la peau (pour poids/clés), par sommet
    for v in bm.verts: v.co=v.co+v.normal*off(v.co,'',L)
    if smooth:
        for _ in range(smooth): bmesh.ops.smooth_vert(bm,verts=[v for v in bm.verts if not (sole and v.co.z<0.02)],factor=0.6,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    if sole:
        for v in bm.verts:
            if v.co.z<0.014: v.co.z=0.0
    nb=len(bm.verts)
    if hem>0:
        orig={v:i for i,v in enumerate(bm.verts)}; be=[e for e in bm.edges if e.is_boundary]
        r=bmesh.ops.extrude_edge_only(bm,edges=be); bm.normal_update()
        for v in [x for x in r['geom'] if isinstance(x,bmesh.types.BMVert)]:
            src=next((e.other_vert(v) for e in v.link_edges if e.other_vert(v) in orig),None)
            if src: v.co=src.co-src.normal*hem; B[v]=B[src]
            else: B[v]=v.co.copy()
    base=[B.get(v,v.co).copy() for v in bm.verts]   # ordre = index des sommets (l'ordre de r['geom'] ne l'est pas -> pics)
    nm=bpy.data.meshes.new(oname); bm.to_mesh(nm); bm.free()
    o=bpy.data.objects.new(oname,nm); bpy.context.scene.collection.objects.link(o)
    kd=KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(v.co,v.index)
    kd.balance()
    near=[kd.find(c)[1] for c in base]
    G={g.index:g.name for g in lp.vertex_groups}; VG={}
    for k,ob in enumerate(near):
        for g in me.vertices[ob].groups:
            if G[g.group] not in VG: VG[G[g.group]]=o.vertex_groups.new(name=G[g.group])
            VG[G[g.group]].add([k],g.weight,'REPLACE')
    sk=me.shape_keys
    if sk:
        o.shape_key_add(name='Basis',from_mix=False)
        for kn in ('heavy','slim'):
            K=sk.key_blocks[kn].data; B0=sk.reference_key.data; kb=o.shape_key_add(name=kn,from_mix=False); kb.value=0
            for k,ob in enumerate(near): kb.data[k].co=nm.vertices[k].co+(K[ob].co-B0[ob].co)
    md=o.modifiers.new('Armature','ARMATURE'); md.object=rig; o.parent=rig
    if mat: nm.materials.append(mat)
    return o
def smooth_weights(o,rep=8,f=.5):
    """lissage laplacien des poids (hauts) : supprime les sauts bras/torse aux flancs -> plus de plis en dents de scie quand le bras descend ; garde 4 os max (limite glTF), normalisé"""
    me=o.data; G={g.index:g.name for g in o.vertex_groups}; n=len(me.vertices)
    W=[{G[g.group]:g.weight for g in v.groups if g.weight>1e-4} for v in me.vertices]; N=[[] for _ in range(n)]
    for e in me.edges: a,b=e.vertices; N[a].append(b); N[b].append(a)
    for _ in range(rep):
        W2=[]
        for i in range(n):
            if not N[i]: W2.append(W[i]); continue
            acc={k:(1-f)*x for k,x in W[i].items()}
            for j in N[i]:
                for k,x in W[j].items(): acc[k]=acc.get(k,0)+f*x/len(N[i])
            W2.append(acc)
        W=W2
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    VG={}
    for i,w in enumerate(W):
        top=sorted(w.items(),key=lambda t:-t[1])[:4]; tot=sum(x for _,x in top) or 1
        for k,x in top:
            if x/tot<1e-3: continue
            if k not in VG: VG[k]=o.vertex_groups.new(name=k)
            VG[k].add([i],x/tot,'REPLACE')
    return o
def clearance(o,sex,margin,zmin=0.012,it=3):
    """repousse hors de la peau les sommets à moins de `margin` (orteils qui traversaient les chaussures) ; semelle (z<zmin) intacte"""
    from mathutils.bvhtree import BVHTree
    me=bpy.data.objects['LP_'+sex].data; bv=BVHTree.FromPolygons([v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); sk=o.data.shape_keys
    for _ in range(it):
        for v in o.data.vertices:
            if v.co.z<zmin: continue
            loc,n,_,_=bv.find_nearest(v.co); d=(v.co-loc).dot(n)
            if d<margin:
                dv=n*(margin-d); v.co+=dv
                if sk:
                    for kb in sk.key_blocks: kb.data[v.index].co+=dv
    return o
def cloth_mat(name,rough=.85):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.8,.8,.8,1); b.inputs['Roughness'].default_value=rough
    return m
# ---------- définitions ----------
def neckline(c,L,deep):
    f=max(0,-c.y)/0.12*(1-sm(abs(c.x),0.03,0.09)); return c.z<L['neck']-0.03-deep*f
def P_tee(c,d,L):
    if d in HAND or d in LEG or d in FOOT or d=='head': return False
    if d in ARM or abs(c.x)>L['sho'].x-0.02: return armt(c,L)<0.42 and c.z>L['hips']-0.07
    return L['hips']-0.07<c.z and neckline(c,L,0.05)
def P_long(c,d,L):
    if d in HAND or d in LEG or d in FOOT or d=='head': return False
    if d in ARM or abs(c.x)>L['sho'].x-0.02: return armt(c,L)<1.93 and c.z>L['hips']-0.07
    return L['hips']-0.07<c.z and neckline(c,L,0.02)
def P_pants(c,d,L): return (d not in HAND and d not in ARM) and L['ank']+0.05<c.z<L['hips']+0.035
def P_shorts(c,d,L): return (d not in HAND and d not in ARM) and L['knee']+0.09<c.z<L['hips']+0.035
def P_shoes(c,d,L): return (d in FOOT or d=='shin') and c.z<L['ank']+0.045
def hairline(c,L,back,front=0.07):
    e=L['eye']; fz=e.z+front
    a=max(0,c.y-e.y)/0.17   # 0 devant -> 1 derrière
    return c.z>fz-(fz-(L['head']-back))*sm(a,0.25,0.95) and not (abs(c.x)>0.06 and c.y<e.y+0.1 and c.z<e.z+0.035)
def P_hair_short(c,d,L): return d in ('head','neck') and hairline(c,L,0.02) and c.z>L['head']-0.03
def P_hair_med(c,d,L): return d in ('head','neck') and hairline(c,L,0.075,0.06) and c.z>L['head']-0.085
def hair_cut(front,back):   # plan incliné front->nuque : ligne de cheveux nette (la sélection par faces donnait des dents de scie)
    def f(L):
        E=L['eye']; A=Vector((0,E.y-0.02,E.z+front)); B=Vector((0,E.y+0.2,L['head']-back)); n=Vector((1,0,0)).cross((B-A).normalized())
        return [(A,-n if n.z>0 else n,ALL)]
    return f
def P_hair_wide(back,front,zmin):   # sélection un peu plus large que la coupe
    return lambda c,d,L: d in ('head','neck') and hairline(c,L,back+0.015,front-0.015) and c.z>L['head']-zmin
def P_beard(c,d,L):
    e=L['eye']; return d in ('head','neck') and c.y<e.y+0.075 and c.z<e.z-0.045 and c.z>L['head']-0.075 and abs(c.x)<0.075
WAIST=lambda c,L:0.007*(1-sm(c.z,L['hips']+0.02,L['hips']+0.12))   # aisance en bas des hauts : passent toujours par-dessus la ceinture du bas (taches bleues en marchant)
TH={'top_tee':.010,'top_long':.011,'top_sweat':.018,'pants':.006,'shorts':.006,'shoes':.016}
ALL=lambda c:True
def armzone(c,L): return abs(c.x)>L['sho'].x-0.035
def sleeve(L,t):   # plans perpendiculaires au bras, pour les deux côtés
    out=[]
    for k in (1,-1):
        S=Vector((L['sho'].x*k,L['sho'].y,L['sho'].z)); E=Vector((L['elb'].x*k,L['elb'].y,L['elb'].z)); W=Vector((L['wri'].x*k,L['wri'].y,L['wri'].z))
        P,n=(S+(E-S)*t,E-S) if t<=1 else (E+(W-E)*(t-1),W-E)
        d=(E-S).normalized(); m=Vector((-d.z,0,d.x)) if k>0 else Vector((d.z,0,-d.x)); A=Vector(((L['sho'].x-0.02)*k,0,L['sho'].z-0.12))
        out.append((P,n,(lambda c,k=k,A=A,m=m:c.x*k>0.1 and (Vector((c.x,0,c.z))-A).dot(m)>0)))   # zone bras : côté extérieur de la ligne d'aisselle
    return out
def neck_cut(L,drop):   # plan incliné : décolleté plus bas devant
    zf=L['neck']-0.03-drop; zb=L['neck']-0.015; P=Vector((0,-0.12,zf)); Q=Vector((0,0.09,zb))
    t=(Q-P).normalized(); n=Vector((1,0,0)).cross(t)
    if n.z<0: n=-n
    return (P,n,lambda c:abs(c.x)<0.085 and c.z>L['neck']-0.15)
CUT_TEE=lambda L:[(Vector((0,0,L['hips']-0.06)),Vector((0,0,-1)),ALL),neck_cut(L,0.05)]+sleeve(L,0.42)
CUT_LONG=lambda L:[(Vector((0,0,L['hips']-0.06)),Vector((0,0,-1)),ALL),neck_cut(L,0.02)]+sleeve(L,1.93)
CUT_PANTS=lambda L:[(Vector((0,0,L['hips']+0.03)),Vector((0,0,1)),ALL),(Vector((0,0,L['ank']+0.05)),Vector((0,0,-1)),ALL)]
CUT_SHORTS=lambda L:[(Vector((0,0,L['hips']+0.03)),Vector((0,0,1)),ALL),(Vector((0,0,L['knee']+0.09)),Vector((0,0,-1)),ALL)]
CUT_SHOES=lambda L:[(Vector((0,0,L['ank']+0.04)),Vector((0,0,1)),ALL)]
def P_torso_wide(c,d,L): return not (d in HAND or d in FOOT or d=='head') and c.z>L['hips']-0.12
def P_legs_wide(c,d,L): return d not in HAND and d not in ARM and c.z<L['hips']+0.08
def P_feet_wide(c,d,L): return (d in FOOT or d=='shin') and c.z<L['ank']+0.09
def build_all(sex):
    out=[]
    mt=cloth_mat('CLOTH_TOP'); mb=cloth_mat('CLOTH_BOTTOM'); ms=cloth_mat('SHOES',.6); mh=cloth_mat('HAIR',.55)
    out.append(smooth_weights(garment(sex,'top_tee',P_torso_wide,lambda c,d,L:TH['top_tee']+WAIST(c,L),mat=mt,cuts=CUT_TEE)))
    out.append(smooth_weights(garment(sex,'top_long',P_torso_wide,lambda c,d,L:TH['top_long']+WAIST(c,L),mat=mt,cuts=CUT_LONG)))
    out.append(smooth_weights(garment(sex,'top_sweat',P_torso_wide,lambda c,d,L:TH['top_sweat']+WAIST(c,L),hem=0.016,mat=mt,cuts=CUT_LONG,smooth=2)))
    out.append(garment(sex,'pants',P_legs_wide,lambda c,d,L:TH['pants'],mat=mb,cuts=CUT_PANTS))
    out.append(garment(sex,'shorts',P_legs_wide,lambda c,d,L:TH['shorts'],mat=mb,cuts=CUT_SHORTS))
    out.append(clearance(garment(sex,'shoes',P_feet_wide,lambda c,d,L:TH['shoes'],sole=True,hem=0.006,mat=ms,cuts=CUT_SHOES,smooth=12),sex,0.007,zmin=0.002))
    out.append(garment(sex,'hair_short',P_hair_wide(0.02,0.07,0.045),lambda c,d,L:0.004+0.012*sm(c.z,L['eye'].z,L['top']),hem=0.006,mat=mh,cuts=hair_cut(0.07,0.02)))
    out.append(garment(sex,'hair_buzz',P_hair_wide(0.02,0.07,0.045),lambda c,d,L:0.0025,hem=0.002,mat=mh,cuts=hair_cut(0.07,0.02)))
    out.append(garment(sex,'hair_med',P_hair_wide(0.075,0.06,0.10),lambda c,d,L:0.006+0.016*sm(c.z,L['eye'].z-0.04,L['top']),hem=0.008,mat=mh,cuts=hair_cut(0.06,0.075)))
    if sex=='M': out.append(garment(sex,'beard',P_beard,lambda c,d,L:0.0035,hem=0.002,mat=mh))
    return [(o.name,len(o.data.polygons)) for o in out]
for s in globals().get('SEXES','MF'): print(s,build_all(s))

# ---------- texture de cheveux : mèches qui partent du sommet du crâne (UV sphériques, raccord périodique en u)
import numpy as np, os
TEXD=r"C:\Users\rioma\Desktop\mon jeu\assets\textures\characters"
def hair_png(path,N=512):
    rng=np.random.default_rng(11); u=np.arange(N)/N; v=np.arange(N)/N
    col=np.zeros(N)
    for k in range(4,160,3): col+=np.sin(2*np.pi*(k*u+rng.uniform()))*rng.uniform(.3,1)/np.sqrt(k)
    col=(col-col.min())/(col.max()-col.min())
    img=np.zeros((N,N))
    for r in range(N):   # légère ondulation le long de la mèche
        sh=int(6*np.sin(r/N*np.pi*3+1.3)); img[r]=np.roll(col,sh)
    img=0.55+0.45*img; img*= (0.85+0.15*np.sin(np.linspace(0,np.pi,N)))[:,None]
    a=np.dstack([img,img,img,np.ones_like(img)]).astype(np.float32)
    im=bpy.data.images.new('hair_tex',N,N); im.pixels[:]=a.ravel(); im.filepath_raw=path; im.file_format='PNG'; im.save(); bpy.data.images.remove(im)
def hair_uv(o,sex):
    L=lm(sex); H=Vector((0,-0.02,L['head']+0.06)); me=o.data; uv=me.uv_layers['UVMap'].data
    for p in me.polygons:
        us=[]
        for li in p.loop_indices:
            d=(me.vertices[me.loops[li].vertex_index].co-H).normalized()
            us.append([math.atan2(d.x,d.y)/(2*math.pi)+0.5, math.acos(max(-1,min(1,d.z)))/math.pi*1.6])
        if max(u[0] for u in us)-min(u[0] for u in us)>0.5:   # face à cheval sur la couture
            for u in us:
                if u[0]<0.5: u[0]+=1
        for li,u in zip(p.loop_indices,us): uv[li].uv=u
def hair_mat():
    m=bpy.data.materials['HAIR']; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    t=next((n for n in nt.nodes if n.type=='TEX_IMAGE'),None) or nt.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(os.path.join(TEXD,'hair.png'),check_existing=True); t.image.reload()
    nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
hair_png(os.path.join(TEXD,'hair.png')); hair_mat()
for s in globals().get('SEXES','MF'):
    for n in ('hair_short','hair_buzz','hair_med','beard'):
        o=bpy.data.objects.get(f'{n}_{s}')
        if o: hair_uv(o,s)

# ---------- chignon / queue de cheval (géométrie propre, skinnée sur la tête)
def hair_extra(sex,name,center,radii,seg=14,tail=None):
    rig=bpy.data.objects['RIG_'+sex]; oname=f'{name}_{sex}'
    if oname in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[oname])
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=max(6,seg*2//3),radius=1.0)
    for v in bm.verts: v.co=Vector((v.co.x*radii[0],v.co.y*radii[1],v.co.z*radii[2]))+Vector(center)
    if tail:   # queue : étire les sommets arrière-bas vers un point
        P=Vector(tail)
        for v in bm.verts:
            w=max(0,(v.co-Vector(center)).normalized().dot((P-Vector(center)).normalized()))**3
            v.co=v.co.lerp(P,w*0.85)
    for f in bm.faces: f.smooth=True
    uvl=bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            d=(l.vert.co-Vector(center)).normalized(); l[uvl].uv=(math.atan2(d.x,d.y)/(2*math.pi)+0.5,math.acos(max(-1,min(1,d.z)))/math.pi)
    me=bpy.data.meshes.new(oname); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(oname,me); bpy.context.scene.collection.objects.link(o)
    g=o.vertex_groups.new(name='head'); g.add(list(range(len(me.vertices))),1.0,'REPLACE')
    md=o.modifiers.new('Armature','ARMATURE'); md.object=rig; o.parent=rig; me.materials.append(bpy.data.materials['HAIR'])
    return o
for s in globals().get('SEXES','MF'):
    L=lm(s); top=L['top']
    hair_extra(s,'hair_bun',(0,0.075,top-0.035),(0.045,0.04,0.04))
    hair_extra(s,'hair_tail',(0,0.085,L['eye'].z+0.01),(0.03,0.035,0.035),tail=(0,0.12,L['neck']-0.06))
