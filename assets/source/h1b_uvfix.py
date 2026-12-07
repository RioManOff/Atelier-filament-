# Pipeline humains — étape 1b : UV du maillage de jeu reconstruites îlot par îlot depuis le HP
# (la réduction un-subdivide fusionne des faces à cheval sur les coutures UV)
import bpy, bmesh, math
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from collections import Counter
def fix(lp,hp):
    bm=bmesh.new(); bm.from_mesh(hp.data); bmesh.ops.triangulate(bm,faces=bm.faces[:])
    uvl=bm.loops.layers.uv['UVMap']; bm.faces.ensure_lookup_table()
    # îlots UV du HP (faces reliées par une arête dont les UV coïncident)
    par=list(range(len(bm.faces)))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for e in bm.edges:
        if len(e.link_faces)!=2: continue
        a,b=e.link_faces; ok=True
        for v in e.verts:
            ua=next(l[uvl].uv for l in a.loops if l.vert==v); ub=next(l[uvl].uv for l in b.loops if l.vert==v)
            if (ua-ub).length>1e-5: ok=False;break
        if ok: par[f(a.index)]=f(b.index)
    isl=[f(i) for i in range(len(bm.faces))]
    tri=[(tuple(l.vert.co for l in fc.loops),tuple(l[uvl].uv.to_3d() for l in fc.loops)) for fc in bm.faces]
    allv=[v.co.copy() for v in bm.verts]; polys=[[v.index for v in fc.verts] for fc in bm.faces]
    bvh=BVHTree.FromPolygons(allv,polys)
    groups={}
    for i,k in enumerate(isl): groups.setdefault(k,[]).append(i)
    trees={k:(BVHTree.FromPolygons(allv,[polys[i] for i in g]),g) for k,g in groups.items()}
    me=lp.data; uv=me.uv_layers['UVMap'].data; mw=lp.matrix_world; hi=hp.matrix_world.inverted()
    def uv_on(tree,g,co):
        loc,nor,idx,dist=tree.find_nearest(co)
        P,U=tri[g[idx]]; return barycentric_transform(loc,P[0],P[1],P[2],U[0],U[1],U[2])
    for p in me.polygons:
        cos=[hi@(mw@me.vertices[me.loops[i].vertex_index].co) for i in p.loop_indices]
        votes=Counter(isl[bvh.find_nearest(c)[2]] for c in cos+[hi@(mw@p.center)])
        k=votes.most_common(1)[0][0]; tree,g=trees[k]
        cu=uv_on(tree,g,hi@(mw@p.center)).xy
        for i,c in zip(p.loop_indices,cos):
            # un îlot peut être cousu sur lui-même (cylindre du bras) : on garde le candidat proche du centre UV de la face
            u0=uv_on(tree,g,c).xy
            if (u0-cu).length<0.08: uv[i].uv=u0; continue
            d0=tree.find_nearest(c)[3]; best=None
            for loc,nor,idx,dist in tree.find_nearest_range(c,d0+0.003):
                P,U=tri[g[idx]]; u=barycentric_transform(loc,P[0],P[1],P[2],U[0],U[1],U[2]).xy
                if best is None or (u-cu).length<best[0]: best=((u-cu).length,u)
            uv[i].uv=best[1] if best else u0
    bm.free()
def weld(lp,th=0.004):
    """Ressoude les coins d'un même sommet dont les UV sont quasi identiques (sinon les îlots se morcellent)."""
    me=lp.data; uv=me.uv_layers['UVMap'].data; by={}
    for l in me.loops: by.setdefault(l.vertex_index,[]).append(l.index)
    n=0
    for v,ls in by.items():
        cl=[]
        for i in ls:
            u=uv[i].uv.copy()
            for c in cl:
                if (c[0]-u).length<th: c[1].append(i); c[0]=(c[0]*(len(c[1])-1)+u)/len(c[1]); break
            else: cl.append([u,[i]])
        for c in cl:
            for i in c[1]: uv[i].uv=c[0]
        n+=len(cl)
    return n
