# Pipeline humains — étape 2 : UV du maillage de jeu + cuissons depuis le sculpt (normal map, occlusion, masques de peau)
import bpy, math, os, random
import numpy as np
from mathutils import Vector
OUT=r"C:\Users\rioma\Desktop\mon jeu\assets\textures\characters"
os.makedirs(OUT,exist_ok=True)
RES=int(globals().get('BAKE_RES',1024))
def ovr(o,sel=None): sel=sel or [o]; return bpy.context.temp_override(object=o,active_object=o,selected_objects=sel,selected_editable_objects=sel)
LM={'M':dict(mouth=(0,-.150,1.504),eyez=1.5737,eyey=-.1218),'F':dict(mouth=(0,-.152,1.468),eyez=1.5344,eyey=-.121)}
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16
try: sc.cycles.use_denoising=False
except: pass
def uv_unwrap(o):
    vl=bpy.context.view_layer
    for x in vl.objects: x.select_set(False)
    o.select_set(True); vl.objects.active=o
    win=bpy.context.window_manager.windows[0]; area=next(a for a in win.screen.areas if a.type=='VIEW_3D'); reg=next(r for r in area.regions if r.type=='WINDOW')
    with bpy.context.temp_override(window=win,area=area,region=reg,object=o,active_object=o,edit_object=o,selected_objects=[o]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0.004,area_weight=0.0,scale_to_bounds=True)
        bpy.ops.uv.pack_islands(margin=0.004)
        bpy.ops.object.mode_set(mode='OBJECT')
HEADK=float(globals().get('HEADK',2.0))
def uv_pack(o):
    vl=bpy.context.view_layer
    for x in vl.objects: x.select_set(False)
    o.select_set(True); vl.objects.active=o
    win=bpy.context.window_manager.windows[0]; area=next(a for a in win.screen.areas if a.type=='VIEW_3D'); reg=next(r for r in area.regions if r.type=='WINDOW')
    with bpy.context.temp_override(window=win,area=area,region=reg,object=o,active_object=o,edit_object=o,selected_objects=[o]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,scale=True,margin=0.003,shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
def uv_fresh(o,me):
    head=set()
    for p in me.polygons:
        src=me.uv_layers['UVsrc'].data; u=sum(src[i].uv.x for i in p.loop_indices)/p.loop_total; v=sum(src[i].uv.y for i in p.loop_indices)/p.loop_total
        if math.floor(u) in (0,1) and math.floor(v) in (0,2): head.add(p.index)
    win=bpy.context.window_manager.windows[0]; area=next(a for a in win.screen.areas if a.type=='VIEW_3D'); reg=next(r for r in area.regions if r.type=='WINDOW')
    vl=bpy.context.view_layer
    for x in vl.objects: x.select_set(False)
    o.select_set(True); vl.objects.active=o
    with bpy.context.temp_override(window=win,area=area,region=reg,object=o,active_object=o,edit_object=o,selected_objects=[o]):
        me.uv_layers.active=me.uv_layers['UVsrc']
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.mesh.mark_seam(clear=True); bpy.ops.uv.seams_from_islands()   # coutures = îlots d'origine (tête et corps jamais mélangés)
        bpy.ops.object.mode_set(mode='OBJECT'); me.uv_layers.active=me.uv_layers['UVMap']
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',margin=0.003)
        bpy.ops.object.mode_set(mode='OBJECT')
    d=me.uv_layers['UVMap'].data
    for i in head:
        for l in me.polygons[i].loop_indices: d[l].uv=d[l].uv*HEADK
    xs=[x.uv.x for x in d]; ys=[x.uv.y for x in d]; x0,y0=min(xs),min(ys); m=max(max(xs)-x0,max(ys)-y0)*1.001
    for x in d: x.uv=((x.uv.x-x0)/m,(x.uv.y-y0)/m)   # tout dans la tuile 0 avant l'empaquetage
def uv_overlaps(o):
    import bmesh
    from mathutils.geometry import intersect_tri_tri_2d
    me=o.data; bm=bmesh.new(); bm.from_mesh(me); lay=bm.loops.layers.uv['UVMap']
    tris=bm.calc_loop_triangles(); T=[tuple(l[lay].uv.copy() for l in t) for t in tris]; F=[t[0].face.index for t in tris]
    G={}; cs=1/64
    for i,t in enumerate(T):
        xs=[p.x for p in t]; ys=[p.y for p in t]
        for gx in range(int(min(xs)/cs),int(max(xs)/cs)+1):
            for gy in range(int(min(ys)/cs),int(max(ys)/cs)+1): G.setdefault((gx,gy),[]).append(i)
    bad=set()
    def shrink(t):
        c=(t[0]+t[1]+t[2])/3; return [c+(p-c)*0.98 for p in t]
    for cell in G.values():
        for a in range(len(cell)):
            for b in range(a+1,len(cell)):
                i,j=cell[a],cell[b]
                if F[i]==F[j] or (i,j) in bad: continue
                if intersect_tri_tri_2d(*shrink(T[i]),*shrink(T[j])): bad.add((i,j))
    bm.free(); return len({F[i] for p in bad for i in p})
def sm(x,a,b):  # smoothstep
    t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
for sex in globals().get('SEXES','MF'):
    lp=bpy.data.objects['LP_'+sex]; hp=bpy.data.objects['HP_'+sex]; L=LM[sex]
    hp.location=lp.location=(0,0,0)
    for o in (lp,hp): o.hide_viewport=False; o.hide_render=False; o.hide_set(False)
    # --- UV du maillage de jeu (BAKE_ONLY : on garde les UV existantes)
    me=lp.data
    if not globals().get('BAKE_ONLY'):
     if True:
      if 'UVsrc' not in me.uv_layers: me.uv_layers['UVMap'].name='UVsrc'
      if 'UVMap' in me.uv_layers: me.uv_layers.remove(me.uv_layers['UVMap'])
      uvn=me.uv_layers.new(name='UVMap'); src=me.uv_layers['UVsrc'].data; dst=uvn.data; me.uv_layers.active=uvn
      for p in me.polygons:   # UDIM -> une seule tuile ; la tête (tuiles 0 et 1) reçoit plus de pixels
          u=sum(src[i].uv.x for i in p.loop_indices)/p.loop_total; v=sum(src[i].uv.y for i in p.loop_indices)/p.loop_total
          tu,tv=math.floor(u),math.floor(v); k=HEADK if (tu in (0,1) and tv in (0,2)) else 1.0
          for i in p.loop_indices: dst[i].uv=((src[i].uv.x-tu)*k+tu*1.3,(src[i].uv.y-tv)*k+tv*1.3)
      if globals().get('UV_FRESH'): uv_fresh(lp,me)   # UV neuves sans chevauchement (coutures = îlots d'origine)
      uv_pack(lp)
      uvn=me.uv_layers['UVMap']; uvn.active_render=True; me.uv_layers.active=uvn
      me.uv_layers.remove(me.uv_layers['UVsrc']) if globals().get('DROP_SRC') else None
    # --- masques de peau en couleurs de sommets sur le HP (169k sommets : résolution fine)
    hm=hp.data
    if 'mask' in hm.color_attributes: hm.color_attributes.remove(hm.color_attributes['mask'])
    ca=hm.color_attributes.new('mask','FLOAT_COLOR','POINT')
    mx,my,mz=L['mouth']; ez,ey=L['eyez'],L['eyey']; rnd=random.Random(7)
    cols=np.ones((len(hm.vertices),4),dtype=np.float32)
    for v in hm.vertices:
        x,y,z=v.co; c=np.array([1.0,1.0,1.0])
        ax=abs(x)
        if z>ez-.16:
            # lèvres : ellipse devant la bouche
            d=(x/.0235)**2+((z-mz)/.0125)**2
            if y<my+.016 and d<1.35:
                k=(1-sm(d,.45,1.35))*.85; c=c*(1-k)+np.array([.80,.52,.50])*k
            # rougeurs : pommettes, bout du nez, oreilles
            for cx,cz,cy,r,s in ((.045,ez-.03,ey-.005,.03,.10),(0,mz+.042,my-.012,.014,.10),(.07,ez-.01,ey+.11,.03,.08)):
                dd=math.dist((ax,z,y),(cx,cz,cy))
                if dd<r: k=(1-dd/r)*s; c=c*(1-k)+np.array([1.0,.62,.6])*k
            # sourcils : arc au-dessus des yeux
            if y<ey+.012 and .008<ax<.062:
                t=(ax-.008)/.054; zc=ez+.019+.008*math.sin(math.pi*min(1,t*1.25))-.004*t; th=.0055*(1-.55*t)+.0015
                dz=abs(z-zc)
                if dz<th:
                    k=(1-sm(dz,th*.35,th))*(.8+.2*rnd.random())*(1-sm(t,.88,1.0)); c=c*(1-k)+np.array([.13,.10,.085])*k
            # ligne des cils (paupière supérieure)
            for ex in (.0329,-.0329):
                dd=math.dist((x,y,z),(ex,ey,ez))
                if .0145<dd<.0185 and z>ez-.0015 and y<ey-.004:
                    k=.8*(1-sm(abs(dd-.016),.0006,.0024)); c=c*(1-k)+np.array([.22,.18,.17])*k
        # ongles et paumes un peu plus clairs, coudes/genoux légèrement rosés
        cols[v.index,:3]=c
    ca.data.foreach_set('color',cols.ravel())
    # matériau d'émission pour cuire les masques
    mm=bpy.data.materials.get('BAKE_MASK') or bpy.data.materials.new('BAKE_MASK'); mm.use_nodes=True; nt=mm.node_tree; nt.nodes.clear()
    a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='mask'; e=nt.nodes.new('ShaderNodeEmission'); o=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(a.outputs['Color'],e.inputs['Color']); nt.links.new(e.outputs[0],o.inputs['Surface'])
    hp.data.materials.clear(); hp.data.materials.append(mm)
    # matériau cible du LP avec une image par cuisson
    def target(name,col=False):
        img=bpy.data.images.get(name)
        if img: bpy.data.images.remove(img)
        img=bpy.data.images.new(name,RES,RES,alpha=False,float_buffer=False); img.colorspace_settings.name='sRGB' if col else 'Non-Color'
        lm=bpy.data.materials.get('LPBAKE_'+sex) or bpy.data.materials.new('LPBAKE_'+sex); lm.use_nodes=True; t=lm.node_tree
        for n in [n for n in t.nodes if n.type=='TEX_IMAGE']: t.nodes.remove(n)
        tx=t.nodes.new('ShaderNodeTexImage'); tx.image=img; t.nodes.active=tx
        lp.data.materials.clear(); lp.data.materials.append(lm); return img
    bk=sc.render.bake; bk.use_selected_to_active=True; bk.cage_extrusion=float(globals().get('CAGE',.012)); bk.max_ray_distance=float(globals().get('RAY',.03)); bk.margin=8
    res={}
    hidden=[o for o in bpy.data.objects if o not in (lp,hp) and not o.hide_render]
    for o in hidden: o.hide_render=True
    if not sc.world: sc.world=bpy.data.worlds.new('W')
    sc.world.light_settings.distance=0.15
    for k in ('visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'): setattr(lp,k,False)
    for kind,typ,col in (('normal','NORMAL',False),('ao','AO',False),('mask','EMIT',True)):
        img=target('H%s_%s'%(sex,kind),col)
        if typ=='NORMAL': bk.normal_space='TANGENT'
        sc.cycles.samples=64 if typ=='AO' else 1
        with ovr(lp,[hp,lp]): bpy.ops.object.bake(type=typ)
        res[kind]=img
    for k in ('visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'): setattr(lp,k,True)
    for o in hidden: o.hide_render=False
    # albédo = masques × occlusion adoucie
    n=RES*RES*4; ao=np.empty(n,np.float32); mk=np.empty(n,np.float32)
    res['ao'].pixels.foreach_get(ao); res['mask'].pixels.foreach_get(mk)
    ao=ao.reshape(-1,4)[:,:1]; mk=mk.reshape(-1,4)
    ao=np.where(ao<0.02,0.6,ao)   # AO=0 = rayons perdus (narines, bouche) -> taches grises plates sinon
    alb=mk.copy(); alb[:,:3]=mk[:,:3]*(0.45+0.55*ao)**0.9; alb[:,3]=1
    out=bpy.data.images.new('H%s_albedo'%sex,RES,RES); out.pixels.foreach_set(alb.ravel())
    for img,nm in ((out,'skin_%s_albedo.png'%sex),(res['normal'],'skin_%s_normal.png'%sex)):
        img.filepath_raw=os.path.join(OUT,nm); img.file_format='PNG'; img.save()
    print(sex,'ok',os.listdir(OUT))

# --- dilatation des textures hors des îlots UV (évite que le mipmapping/filtrage ramène du noir sur les coutures)
def uv_cover(lp,N):
    me=lp.data; uv=me.uv_layers['UVMap'].data; m=np.zeros((N,N),bool); me.calc_loop_triangles()
    for t in me.loop_triangles:
        P=np.array([uv[l].uv[:] for l in t.loops])*N
        x0,y0=np.maximum(np.floor(P.min(0)).astype(int),0); x1,y1=np.minimum(np.ceil(P.max(0)).astype(int),N-1)
        if x1<x0 or y1<y0: continue
        xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        a,b,c=P; v0=c-a; v1=b-a; d00=v0@v0; d01=v0@v1; d11=v1@v1; den=d00*d11-d01*d01
        if abs(den)<1e-12: continue
        d20=(xs-a[0])*v0[0]+(ys-a[1])*v0[1]; d21=(xs-a[0])*v1[0]+(ys-a[1])*v1[1]
        u=(d11*d20-d01*d21)/den; v=(d00*d21-d01*d20)/den; e=1.5/np.sqrt(max(d00,d11))
        m[y0:y1+1,x0:x1+1]|=(u>=-e)&(v>=-e)&(u+v<=1+e)
    return m
def dilate_png(path,m,it=24):
    img=bpy.data.images.load(path,check_existing=False); N=img.size[0]
    a=np.array(img.pixels[:],dtype=np.float32).reshape(N,N,4); filled=m.copy()
    for _ in range(it):
        acc=np.zeros_like(a); cnt=np.zeros((N,N,1),np.float32)
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
            f=np.roll(np.roll(filled,dy,0),dx,1); acc+=np.roll(np.roll(a,dy,0),dx,1)*f[...,None]; cnt+=f[...,None]
        new=(~filled)&(cnt[...,0]>0); a[new]=acc[new]/cnt[new]; filled|=new
    a[...,3]=1; img.pixels[:]=a.ravel(); img.filepath_raw=path; img.file_format='PNG'; img.save(); bpy.data.images.remove(img)
for sex in globals().get('SEXES','MF'):
    msk=uv_cover(bpy.data.objects['LP_'+sex],RES)
    for k in ('albedo','normal'): dilate_png(os.path.join(OUT,f'skin_{sex}_{k}.png'),msk)
for im in bpy.data.images:
    if im.filepath and 'characters' in im.filepath: im.reload()
