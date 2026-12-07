# Pipeline humains — étape 8 : jupe, tablier (employés), lunettes, casquette.
# Réutilise les helpers de h6 (lm, dom, garment, hairline...). Chaque pièce : poids de skinning + clés heavy/slim
# copiés du sommet de peau le plus proche (sauf zones flottantes : poids hanches/cuisses mélangés pour ne pas se déchirer).
import bpy, bmesh, math
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
_src=open(r"C:\Users\rioma\Desktop\mon jeu\assets\source\h6_clothes.py",encoding='utf-8').read()
exec(_src.split("for s in globals().get('SEXES','MF'): print(s,build_all(s))")[0])   # définitions seules

def mat(name,col,rough=.8,alpha=1.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True; m.use_backface_culling=False
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Alpha'].default_value=alpha
    if alpha<1:
        try: m.surface_render_method='BLENDED'
        except Exception: pass
    return m
def body(sex):
    lp=bpy.data.objects['LP_'+sex]; me=lp.data; kd=KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(v.co,v.index)
    kd.balance(); return lp,me,kd
def torso_bvh(sex):   # corps sans bras/mains (les rayons du tablier ne doivent pas toucher les mains)
    lp,me,_=body(sex); D=dom(lp); keep=[p for p in me.polygons if not any(D[i] in ARM or D[i] in HAND for i in p.vertices)]
    return BVHTree.FromPolygons([v.co for v in me.vertices],[tuple(p.vertices) for p in keep])
def new_obj(sex,name,bm):
    oname=f'{name}_{sex}'
    if oname in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[oname])
    for f in bm.faces: f.smooth=True
    me=bpy.data.meshes.new(oname); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(oname,me); bpy.context.scene.collection.objects.link(o); return o
def skin(o,sex,weights=None,m=None,keys=True):
    """weights : liste (par sommet) de dict os->poids, ou None/{} = copie du sommet de peau le plus proche"""
    lp,me,kd=body(sex); rig=bpy.data.objects['RIG_'+sex]; G={g.index:g.name for g in lp.vertex_groups}
    near=[kd.find(v.co)[1] for v in o.data.vertices]; VG={}
    for k in range(len(o.data.vertices)):
        w=(weights[k] if weights else None) or {G[g.group]:g.weight for g in me.vertices[near[k]].groups}
        for n,x in w.items():
            if x<=1e-4: continue
            if n not in VG: VG[n]=o.vertex_groups.new(name=n)
            VG[n].add([k],x,'REPLACE')
    sk=me.shape_keys
    if keys and sk:
        o.shape_key_add(name='Basis',from_mix=False)
        for kn in ('heavy','slim'):
            K=sk.key_blocks[kn].data; B0=sk.reference_key.data; kb=o.shape_key_add(name=kn,from_mix=False); kb.value=0
            for k,ob in enumerate(near): kb.data[k].co=o.data.vertices[k].co+(K[ob].co-B0[ob].co)
    md=o.modifiers.new('Armature','ARMATURE'); md.object=rig; o.parent=rig
    if m: o.data.materials.append(m)
    return o
def legs_w(x,z,L,amax,lo=-0.16,hi=-0.02):   # bas flottant : hanches -> cuisses selon le côté (x+ = gauche)
    a=amax*(1-sm(z,L['hips']+lo,L['hips']+hi)); wl=sm(x,-0.1,0.1)   # plein effet dès la mi-cuisse
    return {'hips':1-a,'thigh.L':a*wl,'thigh.R':a*(1-wl)}
def tube(bm,pts,r,sides=6,uvl=None):
    rings=[]
    for i,P in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=(Vector((1,0,0)) if abs(t.x)<.9 else Vector((0,1,0))).cross(t).normalized(); v=t.cross(u)
        rings.append([bm.verts.new(P+u*r*math.cos(2*math.pi*j/sides)+v*r*math.sin(2*math.pi*j/sides)) for j in range(sides)])
    for a,b in zip(rings,rings[1:]):
        for j in range(sides): bm.faces.new((a[j],a[(j+1)%sides],b[(j+1)%sides],b[j]))
    return rings
def surf_path(sex,pts,off):   # projette des points-guides sur la peau (+ décalage le long de la normale)
    bv=torso_bvh(sex); out=[]
    for P in pts:
        loc,n,_,_=bv.find_nearest(P); out.append(loc+n*off)
    return out

# ---------------- jupe ----------------
def skirt(sex,R=11,seg=36):
    lp,me,_=body(sex); L=lm(sex); D=dom(lp)
    zt=L['hips']+0.045; zb=L['knee']+0.07
    pts=[v.co for v in me.vertices if D[v.index] not in ARM and D[v.index] not in HAND]
    top=[p for p in pts if abs(p.z-zt)<0.02]; cy=sum(p.y for p in top)/len(top)
    bm=bmesh.new(); rings=[]; prev=None
    for i in range(R):
        t=i/(R-1); z=zt+(zb-zt)*t
        sl=[p for p in pts if abs(p.z-z)<0.025] or top; rr=[]
        for j in range(seg):
            a=2*math.pi*j/seg; d=Vector((math.sin(a),-math.cos(a),0))
            r=max((Vector((p.x,p.y-cy,0))).dot(d) for p in sl)+0.010+0.012*t
            if prev: r=max(r,prev[j]+0.003)   # la jupe tombe : jamais plus étroite que la rangée du dessus
            rr.append(r)
        prev=rr; rings.append([bm.verts.new((math.sin(2*math.pi*j/seg)*rr[j],cy-math.cos(2*math.pi*j/seg)*rr[j],z)) for j in range(seg)])
    uvl=bm.loops.layers.uv.new('UVMap')
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(seg):
            f=bm.faces.new((a[j],b[j],b[(j+1)%seg],a[(j+1)%seg]))
            for l,(du,dv) in zip(f.loops,((0,0),(0,1),(1,1),(1,0))): l[uvl].uv=((j+du)/seg,1-(i+dv)/(R-1))
    bm.normal_update()
    o=new_obj(sex,'skirt',bm)
    W=[legs_w(v.co.x,v.co.z,L,1.0,-0.10,0.0) if v.co.z<L['hips']-0.02 else None for v in o.data.vertices]   # suit plus tôt les cuisses : assis 10,6 % -> 8,8 % (h9)
    return skin(o,sex,W,bpy.data.materials['CLOTH_BOTTOM'])

# ---------------- tablier ----------------
def apron(sex,NX=11,NZ=26):
    lp,me,_=body(sex); L=lm(sex); bv=torso_bvh(sex)
    sk=bpy.data.objects.get('skirt_'+sex)   # le tablier se porte par-dessus la jupe
    bs=BVHTree.FromPolygons([v.co for v in sk.data.vertices],[tuple(p.vertices) for p in sk.data.polygons]) if sk else None
    zt=L['chest']+0.07; zw=L['spine']+0.02; zb=L['knee']+0.03
    D=dom(lp); hw=max(abs(v.co.x) for v in me.vertices if abs(v.co.z-L['hips'])<0.03 and D[v.index] not in ARM and D[v.index] not in HAND)
    wb=min(0.165,hw*0.82)   # bas du tablier : reste devant les hanches (les mains pendent à côté)
    def width(z): return 0.085+(wb-0.085)*sm(z,zw+0.08,zw-0.02)
    Z=[zt+(zb-zt)*i/(NZ-1) for i in range(NZ)]; Y=[]
    for z in Z:
        row=[]
        for i in range(NX):
            x=(2*i/(NX-1)-1)*width(z); hit=bv.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
            y=hit[0].y-0.012-0.008*sm(z,zw,L['chest']) if hit[0] else None   # plus d'aisance sur la poitrine (tee-shirt dessous)
            if bs:
                h2=bs.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
                if h2[0]: y=min(y if y is not None else 9,h2[0].y-0.008)
            row.append(y)
        good=[y for y in row if y is not None]; row=[y if y is not None else min(good) for y in row]
        if z<L['hips']-0.03:   # en bas le tablier tombe à plat devant les cuisses
            f=sm(z,L['hips']-0.03,L['hips']-0.13); m=min(row); row=[y*(1-f)+m*f for y in row]
        Y.append(row)
    for i in range(NX):   # enveloppe avant par colonne : pas de creux sous la poitrine ni au ventre
        col=[Y[k][i] for k in range(NZ)]
        for k in range(NZ):
            for a in range(k):
                for b in range(k+1,NZ):
                    t=(Z[k]-Z[a])/(Z[b]-Z[a]); col[k]=min(col[k],Y[a][i]*(1-t)+Y[b][i]*t)
        for k in range(NZ): Y[k][i]=col[k]
    bm=bmesh.new(); V=[[bm.verts.new(((2*i/(NX-1)-1)*width(Z[k]),Y[k][i],Z[k])) for i in range(NX)] for k in range(NZ)]
    uvl=bm.loops.layers.uv.new('UVMap')
    for k in range(NZ-1):
        for i in range(NX-1):
            f=bm.faces.new((V[k][i],V[k+1][i],V[k+1][i+1],V[k][i+1]))
            for l,(di,dk) in zip(f.loops,((0,0),(0,1),(1,1),(1,0))): l[uvl].uv=((i+di)/(NX-1),1-(k+dk)/(NZ-1))
    bmesh.ops.solidify(bm,geom=bm.faces[:],thickness=0.004)
    # bride de cou + liens de taille
    for s in (1,-1):
        g=[Vector((s*0.075,Y[0][0 if s<0 else -1]+0.004,zt)),Vector((s*0.07,-0.06,L['neck']-0.035)),Vector((s*0.06,-0.02,L['neck']+0.0)),
           Vector((s*0.045,0.035,L['neck']+0.01)),Vector((s*0.012,0.06,L['neck']-0.005)),Vector((0,0.062,L['neck']-0.008))]
        tube(bm,surf_path(sex,g,0.007),0.0055)
        kw=min(range(NZ),key=lambda k:abs(Z[k]-zw)); xe=s*width(Z[kw])
        g=[Vector((xe,Y[kw][-1 if s>0 else 0],Z[kw]))]+[Vector((s*math.sin(a)*0.2,-math.cos(a)*0.2,Z[kw])) for a in (1.75,2.2,2.65,3.05)]+[Vector((0,0.2,Z[kw]))]
        tube(bm,surf_path(sex,g,0.008),0.007)
    bm.normal_update(); o=new_obj(sex,'apron',bm)
    W=[legs_w(v.co.x,v.co.z,L,0.9) if v.co.z<L['hips']-0.02 else None for v in o.data.vertices]
    return skin(o,sex,W,mat('APRON',(0.18,0.43,0.45),0.85))

# ---------------- lunettes ----------------
def glasses(sex):
    L=lm(sex); E=L['eye']; lp,me,_=body(sex)
    hw=max(abs(v.co.x) for v in me.vertices if abs(v.co.z-E.z-0.01)<0.01 and E.y<v.co.y<E.y+0.06 and v.co.z>L['neck'])   # tempes (devant les oreilles)
    yf=min(v.co.y for v in me.vertices if abs(v.co.z-E.z)<0.012 and abs(abs(v.co.x)-E.x)<0.012)-0.016   # devant les yeux/sourcils
    bm=bmesh.new(); rx,rz=0.024,0.018
    for s in (1,-1):
        C=Vector((s*(E.x+0.003),yf,E.z-0.002))
        ring=[C+Vector((rx*math.cos(a),0.004*math.cos(a)*s,rz*math.sin(a))) for a in [2*math.pi*j/18 for j in range(19)]]
        tube(bm,ring,0.0023,5)
        lens=bmesh.ops.create_circle(bm,cap_ends=True,segments=18,radius=1.0)['verts']
        for v in lens: v.co=C+Vector((v.co.x*rx*0.97,0.0006,v.co.y*rz*0.97))
        for f in {f for v in lens for f in v.link_faces}: f.material_index=1
        tube(bm,[C+Vector((s*rx,0,0.004)),Vector((s*(hw+0.006),yf+0.03,E.z+0.004)),Vector((s*(hw+0.005),E.y+0.095,E.z-0.004)),Vector((s*(hw-0.004),E.y+0.115,E.z-0.025))],0.0022,5)
    tube(bm,[Vector((-(E.x-rx+0.003),yf,E.z+0.004)),Vector((0,yf-0.004,E.z+0.009)),Vector((E.x-rx+0.003,yf,E.z+0.004))],0.002,5)
    bm.normal_update(); o=new_obj(sex,'glasses',bm)
    o=skin(o,sex,[{'head':1.0}]*len(o.data.vertices),mat('FRAME',(0.06,0.06,0.07),0.35),keys=False)
    o.data.materials.append(mat('LENS',(0.75,0.85,0.9),0.05,0.25)); return o

# ---------------- chaussures (remplacent shoes_x de h6 : moulées sur les orteils, elles avaient des creux et laissaient passer les orteils)
def shoes(sex,off=0.008):
    lp,me,_=body(sex); L=lm(sex); D=dom(lp); zc=L['ank']+0.035; bm=bmesh.new()
    for k in (1,-1):
        pts=[v.co for v in me.vertices if (D[v.index] in FOOT or D[v.index]=='shin') and v.co.z<zc+0.03 and v.co.x*k>0]
        part=bmesh.new(); vs=[part.verts.new(p) for p in pts]
        bmesh.ops.convex_hull(part,input=vs); bmesh.ops.delete(part,geom=[v for v in part.verts if not v.link_faces],context='VERTS')
        bmesh.ops.subdivide_edges(part,edges=[e for e in part.edges if e.calc_length()>0.025],cuts=1,use_grid_fill=True)
        part.normal_update()
        for v in part.verts: v.co+=v.normal*off
        for v in part.verts:
            if v.co.z<0.012: v.co.z=0.0 if v.co.z<0.006 else v.co.z   # semelle à plat
        bmesh.ops.bisect_plane(part,geom=part.verts[:]+part.edges[:]+part.faces[:],plane_co=(0,0,zc),plane_no=(0,0,1),clear_outer=True)   # col net
        bmesh.ops.delete(part,geom=[v for v in part.verts if not v.link_faces],context='VERTS')
        for _ in range(4): bmesh.ops.smooth_vert(part,verts=[v for v in part.verts if v.co.z>0.004 and not v.is_boundary],factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
        tmp=bpy.data.meshes.new('tmp'); part.to_mesh(tmp); part.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bm.normal_update()
    nm=f'shoes_{sex}'; m=bpy.data.objects[nm].data.materials[0] if nm in bpy.data.objects and bpy.data.objects[nm].data.materials else bpy.data.materials['SHOES']
    o=new_obj(sex,'shoes',bm); B=bpy.data.objects['RIG_'+sex].data.bones; W=[]
    for v in o.data.vertices:   # poids continus (copier le sommet de peau voisin déchirait le col en marchant)
        sd='L' if v.co.x>0 else 'R'; ty=B['toe.'+sd].head_local.y
        wt=sm(ty-v.co.y,0.0,0.03); ws=0.6*sm(v.co.z,L['ank'],zc); wf=max(0.0,1-wt-ws)
        W.append({'foot.'+sd:wf,'toe.'+sd:wt,'shin.'+sd:ws})
    o=skin(o,sex,W,m)
    clearance(o,sex,0.006,zmin=0.003); return o

# ---------------- casquette ----------------
def cap(sex):
    L=lm(sex); E=L['eye']
    P=lambda c,d,L:d in ('head','neck') and c.z>L['head']-0.04 and not (c.y<E.y+0.05 and c.z<E.z+0.03)
    A=Vector((0,E.y-0.02,E.z+0.045)); B=Vector((0,E.y+0.2,L['head']-0.015)); t=(B-A).normalized(); n=Vector((1,0,0)).cross(t)
    if n.z>0: n=-n   # garde le dessus du plan incliné (bord net, plus bas derrière)
    o=garment(sex,'cap',P,lambda c,d,L:0.022+0.012*sm(c.z,E.z+0.04,L['top']),hem=0.004,mat=mat('CAP',(0.85,0.2,0.22),0.8),smooth=2,cuts=[(A,n,ALL)])
    for vg in list(o.vertex_groups): o.vertex_groups.remove(vg)
    g=o.vertex_groups.new(name='head'); g.add(list(range(len(o.data.vertices))),1.0,'REPLACE')
    if o.data.shape_keys: o.shape_key_clear()
    # visière : demi-ellipse posée sur le bord avant, légèrement inclinée
    me=o.data; front=[v.co for v in me.vertices if v.co.y<E.y+0.03]
    zb=min(c.z for c in front); yb=min(c.y for c in front)
    bm=bmesh.new(); bm.from_mesh(me); seg=14; W=0.088; D=0.085
    rows=[[bm.verts.new((W*math.cos(math.pi*j/seg)*(1-0.25*k),yb+0.012-D*k*math.sin(math.pi*j/seg)**0.7,zb+0.004-0.018*k*math.sin(math.pi*j/seg))) for j in range(seg+1)] for k in (0,1)]
    for j in range(seg): bm.faces.new((rows[0][j],rows[0][j+1],rows[1][j+1],rows[1][j]))
    bmesh.ops.solidify(bm,geom=[f for f in bm.faces if all(v in rows[0]+rows[1] for v in f.verts)],thickness=0.005)
    bm.to_mesh(me); bm.free()
    for v in me.vertices:
        if not any(g.group==0 for g in v.groups): o.vertex_groups[0].add([v.index],1.0,'REPLACE')
    return o

def build8(sex):
    out=[skirt(sex)] if sex=='F' else []
    out+=[shoes(sex),apron(sex),glasses(sex),cap(sex)]
    return [(o.name,len(o.data.polygons)) for o in out]
for s in globals().get('SEXES','MF'): print(s,build8(s))
