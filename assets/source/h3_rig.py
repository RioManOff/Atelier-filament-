# Pipeline humains — étape 3 : squelette (noms communs aux deux corps -> mêmes animations) + skinning automatique
import bpy, math
from mathutils import Vector
J={ # articulations mesurées sur les maillages (x>0 = côté gauche du personnage ; -y = devant)
 'M':dict(hips=(0,.0,.93),spine=(0,.005,1.03),spine1=(0,.01,1.15),chest=(0,.005,1.27),neck=(0,-.005,1.44),head=(0,-.02,1.54),top=(0,-.02,1.70),
          clav=(.025,-.01,1.41),sho=(.175,.0,1.375),elb=(.29,.012,1.115),wri=(.37,-.045,.89),
          hip=(.09,.0,.89),kne=(.115,-.008,.49),ank=(.165,.03,.085),ball=(.19,-.075,.025),toe=(.2,-.135,.015),eye=(.0329,-.1218,1.5737)),
 'F':dict(hips=(0,.01,.90),spine=(0,.015,1.0),spine1=(0,.02,1.12),chest=(0,.01,1.24),neck=(0,-.005,1.405),head=(0,-.02,1.50),top=(0,-.02,1.66),
          clav=(.025,-.01,1.375),sho=(.165,.0,1.345),elb=(.255,.02,1.09),wri=(.335,-.025,.865),
          hip=(.085,.005,.86),kne=(.105,-.01,.47),ank=(.125,.025,.08),ball=(.14,-.075,.022),toe=(.145,-.14,.01),eye=(.0329,-.121,1.5344)),
}
def ovr(**k): return bpy.context.temp_override(**k)
def hand_marks(lp,wri):
    W=Vector(wri); V=[v.co.copy() for v in lp.data.vertices if v.co.x>0 and v.co.z<W.z+.005 and (v.co-W).length<.24 and v.co.x>W.x-.06]
    tip=min(V,key=lambda c:c.z)                       # bout du majeur
    d=(tip-W).normalized(); L=(tip-W).length
    kn=W+d*L*0.48                                      # articulations métacarpo-phalangiennes
    mid=W+d*L*0.74
    th=min(V,key=lambda c:c.y)                         # bout du pouce (le plus en avant)
    tb=W+d*.025+(th-W).normalized()*.02
    return dict(kn=kn,mid=mid,tip=tip,thb=tb,thm=tb+(th-tb)*.5,tht=th)
def build(sex):
    lp=bpy.data.objects['LP_'+sex]; R=J[sex]; name='RIG_'+sex
    if name in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[name])
    arm=bpy.data.armatures.new(name); rig=bpy.data.objects.new(name,arm); bpy.context.scene.collection.objects.link(rig)
    rig.location=lp.location; rig.show_in_front=True
    vl=bpy.context.view_layer
    for o in vl.objects: o.select_set(False)
    rig.hide_viewport=False; rig.select_set(True); vl.objects.active=rig
    win=bpy.context.window_manager.windows[0]; area=next(a for a in win.screen.areas if a.type=='VIEW_3D'); reg=next(r for r in area.regions if r.type=='WINDOW')
    hm=hand_marks(lp,R['wri'])
    with ovr(window=win,area=area,region=reg,object=rig,active_object=rig,edit_object=rig):
        bpy.ops.object.mode_set(mode='EDIT'); eb=arm.edit_bones
        def B(n,h,t,par=None,conn=False,deform=True,roll=0):
            b=eb.new(n); b.head=Vector(h); b.tail=Vector(t); b.use_deform=deform; b.roll=roll
            if par: b.parent=eb[par]; b.use_connect=conn
            return b
        B('root',(0,0,0),(0,.15,0),deform=False)
        B('hips',R['hips'],R['spine'],'root'); B('spine',R['spine'],R['spine1'],'hips',True); B('spine1',R['spine1'],R['chest'],'spine',True)
        B('chest',R['chest'],R['neck'],'spine1',True); B('neck',R['neck'],R['head'],'chest',True); B('head',R['head'],R['top'],'neck',True)
        for sd,k in (('L',1),('R',-1)):
            m=lambda p:(p[0]*k,p[1],p[2]); mv=lambda v:Vector((v.x*k,v.y,v.z))
            e=R['eye']; B('eye.'+sd,m(e),(e[0]*k,e[1]-.02,e[2]),'head')
            B('shoulder.'+sd,m(R['clav']),m(R['sho']),'chest')
            B('upper_arm.'+sd,m(R['sho']),m(R['elb']),'shoulder.'+sd)
            B('forearm.'+sd,m(R['elb']),m(R['wri']),'upper_arm.'+sd,True)
            B('hand.'+sd,m(R['wri']),mv(hm['kn']),'forearm.'+sd,True)
            B('fingers.'+sd,mv(hm['kn']),mv(hm['mid']),'hand.'+sd,True); B('fingers2.'+sd,mv(hm['mid']),mv(hm['tip']),'fingers.'+sd,True)
            B('thumb.'+sd,mv(hm['thb']),mv(hm['thm']),'hand.'+sd); B('thumb2.'+sd,mv(hm['thm']),mv(hm['tht']),'thumb.'+sd,True)
            B('thigh.'+sd,m(R['hip']),m(R['kne']),'hips'); B('shin.'+sd,m(R['kne']),m(R['ank']),'thigh.'+sd,True)
            B('foot.'+sd,m(R['ank']),m(R['ball']),'shin.'+sd,True); B('toe.'+sd,m(R['ball']),m(R['toe']),'foot.'+sd,True)
        # rolls cohérents (axe Z local vers l'avant -Y / le haut)
        for b in eb:
            if b.name=='root': continue
            ax=Vector((0,-1,0)) if abs(b.vector.normalized().z)>0.5 else Vector((0,0,1))
            b.align_roll(ax)
        bpy.ops.object.mode_set(mode='OBJECT')
    return rig
def skin(sex):
    lp=bpy.data.objects['LP_'+sex]; rig=bpy.data.objects['RIG_'+sex]
    for m in [m for m in lp.modifiers if m.type=='ARMATURE']: lp.modifiers.remove(m)
    lp.vertex_groups.clear(); lp.parent=None
    vl=bpy.context.view_layer
    for o in vl.objects: o.select_set(False)
    lp.select_set(True); rig.select_set(True); vl.objects.active=rig
    win=bpy.context.window_manager.windows[0]; area=next(a for a in win.screen.areas if a.type=='VIEW_3D'); reg=next(r for r in area.regions if r.type=='WINDOW')
    with ovr(window=win,area=area,region=reg,object=rig,active_object=rig,selected_objects=[lp,rig],selected_editable_objects=[lp,rig]):
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    # les yeux sont des objets séparés : la peau ne dépend pas des os des yeux
    for g in ('eye.L','eye.R'):
        if g in lp.vertex_groups: lp.vertex_groups.remove(lp.vertex_groups[g])
    empty=[v.index for v in lp.data.vertices if not v.groups]
    return len(empty)
for s in globals().get('SEXES','MF'):
    build(s); print(s,'sans poids:',skin(s))

# --- skinning par distance aux os (remplace la chaleur automatique, qui échoue sur la tête de ces maillages)
RAD={'hips':.11,'spine':.12,'spine1':.12,'chest':.12,'neck':.045,'head':.085,'shoulder':.04,'upper_arm':.045,'forearm':.034,'hand':.022,
     'fingers':.008,'fingers2':.007,'thumb':.01,'thumb2':.008,'thigh':.07,'shin':.042,'foot':.03,'toe':.02}
def skin_dist(sex,P=5.0,smooth_iter=4,maxinf=4):
    import bmesh
    from mathutils.geometry import intersect_point_line
    lp=bpy.data.objects['LP_'+sex]; rig=bpy.data.objects['RIG_'+sex]
    bones=[b for b in rig.data.bones if b.use_deform and not b.name.startswith('eye')]
    segs=[(b.name,b.head_local.copy(),b.tail_local.copy(),RAD[b.name.split('.')[0]]) for b in bones]
    me=lp.data; nv=len(me.vertices); names=[s[0] for s in segs]; W=[[0.0]*len(segs) for _ in range(nv)]
    for v in me.vertices:
        c=v.co; side='L' if c.x>0.015 else 'R' if c.x<-0.015 else None
        for j,(n,h,t,r) in enumerate(segs):
            if side and n.endswith('.'+('R' if side=='L' else 'L')): continue
            p,f=intersect_point_line(c,h,t); f=min(1,max(0,f)); d=(c-(h+(t-h)*f)).length
            W[v.index][j]=1.0/(max(d-r,0)+0.004)**P
    # lissage laplacien des poids sur la surface
    adj=[[] for _ in range(nv)]
    for e in me.edges: a,b=e.vertices; adj[a].append(b); adj[b].append(a)
    for row in W:
        s=sum(row); 
        for j in range(len(row)): row[j]/=s
    for _ in range(smooth_iter):
        N=[]
        for i in range(nv):
            nb=adj[i]; row=W[i]
            N.append([0.5*row[j]+0.5*sum(W[k][j] for k in nb)/len(nb) for j in range(len(row))] if nb else row)
        W=N
    lp.vertex_groups.clear()
    G={n:lp.vertex_groups.new(name=n) for n in names}
    for i,row in enumerate(W):
        top=sorted(range(len(row)),key=lambda j:-row[j])[:maxinf]; s=sum(row[j] for j in top)
        for j in top:
            w=row[j]/s
            if w>0.01: G[names[j]].add([i],w,'REPLACE')
    if not any(m.type=='ARMATURE' for m in lp.modifiers):
        m=lp.modifiers.new('Armature','ARMATURE'); m.object=rig
    lp.parent=rig; lp.matrix_parent_inverse.identity()
    return len(names)
