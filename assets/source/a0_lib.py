# Atelier — bibliothèque de modélisation commune (repère Three.js, matériaux, primitives biseautées, fusion par matériau).
# Même repère et mêmes cotes que bodyGeo() du jeu : la tête, le portique, le plateau, la vitre, les écrans et les LED
# restent dessinés/animés par le code (instancing) ; le GLB ne remplace que le corps fixe.
# Repère Three.js (x, y haut, z avant) -> Blender (x, -z, y) : helpers en coordonnées Three.js.
import bpy, bmesh, math
from mathutils import Vector, Matrix

def col(name):
    c=bpy.data.collections.get(name)
    if not c: c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def mat(name,rgb,rough=.5,metal=0.,emit=None):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=1.0
    return m
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c)
M={}
def mats():
    M['frame']=mat('prn_frame',(1,1,1),.38,.15)       # recoloré par le jeu (couleur du modèle)
    M['acc']=mat('prn_accent',(1,1,1),.35,.1)         # recoloré par le jeu (accent)
    M['alu']=mat('p_alu',srgb('b9bec6'),.32,.85); M['steel']=mat('p_steel',srgb('9aa0a8'),.28,.9)
    M['blk']=mat('p_black',srgb('1d1e22'),.55,0); M['rub']=mat('p_rubber',srgb('141416'),.9,0)
    M['brass']=mat('p_brass',srgb('d0a248'),.3,.9); M['dark']=mat('p_dark',srgb('2b2d33'),.6,0)
    M['panel']=mat('p_panel',srgb('1a1b1f'),.7,0); M['label']=mat('p_label',srgb('f4f1ea'),.6,0)

PARTS=[]   # (obj, matkey)
def T(x,y,z): return Vector((x,-z,y))
def add_bm(bm,mk,name='p',bevel=0.0,seg=2):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if bevel>0:
        md=o.modifiers.new('bv','BEVEL'); md.width=bevel; md.segments=seg; md.limit_method='ANGLE'; md.harden_normals=False
    PARTS.append((o,mk)); return o
def box(w,h,d,x,y,z,mk,bevel=0.0,seg=2,rx=0,ry=0,rz=0):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    bmesh.ops.scale(bm,vec=Vector((w,d,h)),verts=bm.verts)
    R=Matrix.Rotation(rx,4,'X')@Matrix.Rotation(-rz,4,'Y')@Matrix.Rotation(ry,4,'Z')   # rotations Three.js -> Blender
    bmesh.ops.transform(bm,matrix=Matrix.Translation(T(x,y,z))@R,verts=bm.verts)
    return add_bm(bm,mk,'box',bevel,seg)
def cyl(r1,r2,h,x,y,z,mk,seg=16,axis='y',bevel=0.0):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r1,radius2=r2,depth=h)
    R={'y':Matrix(),'x':Matrix.Rotation(math.pi/2,4,'Y'),'z':Matrix.Rotation(math.pi/2,4,'X')}[axis]
    bmesh.ops.transform(bm,matrix=Matrix.Translation(T(x,y,z))@R,verts=bm.verts)
    o=add_bm(bm,mk,'cyl',bevel,1)
    for p in o.data.polygons: p.use_smooth=True
    return o
def tube(pts,r,mk,res=10):
    cu=bpy.data.curves.new('cable','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=2; cu.resolution_u=res
    sp=cu.splines.new('NURBS'); sp.points.add(len(pts)-1)
    for i,p in enumerate(pts): sp.points[i].co=(*T(*p),1)
    sp.use_endpoint_u=True; sp.order_u=min(4,len(pts))
    o=bpy.data.objects.new('cable',cu); bpy.context.scene.collection.objects.link(o)
    for sp in cu.splines: sp.use_smooth=True
    PARTS.append((o,mk)); return o   # converti en maillage à la fusion (depsgraph)
def extrusion(x,z,y0,y1,mk='frame',s=.04):
    """profilé alu 2020 à l'échelle s : carré + rainures en T sur les 4 faces (section extrudée sur la hauteur)"""
    h=s/2; g=s*.15; d=s*.18; P=[]
    # contour d'un quart, répété 4 fois (rainure au milieu de chaque face)
    for k in range(4):
        a=k*math.pi/2; ca,sa=math.cos(a),math.sin(a)
        for (u,v) in [(h,-h),(h,-g),(h-d,-g),(h-d,g),(h,g)]:
            P.append((u*ca-v*sa,u*sa+v*ca))
    bm=bmesh.new(); vs=[bm.verts.new((px,py,0)) for px,py in P]; f=bm.faces.new(vs)
    ext=bmesh.ops.extrude_face_region(bm,geom=[f]); top=[e for e in ext['geom'] if isinstance(e,bmesh.types.BMVert)]
    bmesh.ops.translate(bm,vec=Vector((0,0,y1-y0)),verts=top)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bmesh.ops.translate(bm,vec=T(x,y0,z),verts=bm.verts)
    return add_bm(bm,mk,'extr')
def screws(pts,mk='steel',r=.0045):
    for (x,y,z,ax) in pts: cyl(r,r,.003,x,y,z,mk,seg=8,axis=ax)
def vents(x,y0,z,n,step,w,axis_side,mk='panel'):
    for i in range(n): box(.004 if axis_side else w,.01,w if axis_side else .004,x,y0+i*step,z,mk,bevel=.0015,seg=1)
def spool(x,y,z,s,colkey):
    # bobine : flasques + moyeu + fil (même silhouette que itemGeo('spool'))
    for dx in (-.045*s,.045*s): cyl(.12*s,.12*s,.012*s,x+dx,y,z,'blk',seg=28,axis='x')
    cyl(.09*s,.09*s,.08*s,x,y,z,colkey,seg=28,axis='x'); cyl(.03*s,.03*s,.1*s,x,y,z,'dark',seg=14,axis='x')


def finish(name,colname,loc=None):
    """évalue (biseaux, courbes) puis fusionne PARTS par matériau sous une racine vide `name` : 1 maillage par matériau"""
    global PARTS
    old=bpy.data.objects.get(name)
    if old and old not in [o for o,_ in PARTS]:
        for ch in list(old.children): bpy.data.objects.remove(ch)
        bpy.data.objects.remove(old)
    C=col(colname)
    # évalue (biseaux, courbes) puis fusionne par matériau sans opérateurs : 1 maillage par matériau et par modèle
    root=bpy.data.objects.new(name,None); C.objects.link(root)
    dg=bpy.context.evaluated_depsgraph_get(); dg.update(); bymat={}
    for o,mk in PARTS: bymat.setdefault(mk,[]).append(o)
    for mk,L in bymat.items():
        bm=bmesh.new()
        for o in L:
            me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
            if o.type=='CURVE':
                for p in me.polygons: p.use_smooth=True
            bm.from_mesh(me); bpy.data.meshes.remove(me)
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
        me=bpy.data.meshes.new(f'{name}_{mk}'); bm.to_mesh(me); bm.free(); me.materials.append(M[mk])
        # lissage par angle : ombrage doux sur les cylindres/biseaux, arêtes vives sur les boîtes
        for p in me.polygons: p.use_smooth=True
        try: me.set_sharp_from_angle(angle=math.radians(35))
        except AttributeError: pass
        ob=bpy.data.objects.new(f'{name}_{mk}',me); C.objects.link(ob); ob.parent=root
        for o in L:
            d=o.data; bpy.data.objects.remove(o)
            if d and d.users==0: (bpy.data.curves if isinstance(d,bpy.types.Curve) else bpy.data.meshes).remove(d)
    n=sum(len(o.data.polygons) for o in root.children); PARTS=[]
    if loc: root.location=loc
    return root,n
