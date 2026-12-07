# Pipeline humains — étape 7 : bibliothèque d'animations (mêmes noms d'os pour H et F -> mêmes clips)
# Conventions mesurées sur le squelette : x+ = flexion vers l'avant (bras, cuisses, colonne, tête) ; tibia x- = plier le genou ;
# upper_arm.L z- / upper_arm.R z+ = rapprocher le bras du corps ; tête y = tourner, z = incliner.
import bpy, math
FPS=30
S=math.sin; C=math.cos; TAU=2*math.pi
BONES=None
def base(side_k=1):
    """pose de base : bras le long du corps, doigts détendus"""
    p={}
    for sd,k in (('L',1),('R',-1)):
        p['upper_arm.'+sd]=[4,0,-17*k]; p['forearm.'+sd]=[12,0,-6*k]; p['hand.'+sd]=[0,0,4*k]
        p['fingers.'+sd]=[14,0,0]; p['fingers2.'+sd]=[18,0,0]; p['thumb.'+sd]=[8,0,0]; p['thumb2.'+sd]=[10,0,0]
        p['shoulder.'+sd]=[0,0,0]
        for b in ('thigh','shin','foot','toe'): p[b+'.'+sd]=[0,0,0]
        p['eye.'+sd]=[0,0,0]
    for b in ('hips','spine','spine1','chest','neck','head'): p[b]=[0,0,0]
    p['@loc']=[0,0,0]
    return p
def add(p,b,x=0,y=0,z=0):
    v=p[b]; p[b]=[v[0]+x,v[1]+y,v[2]+z]
def breathe(p,t,amp=1.0):
    b=S(TAU*t/4.0)*amp; add(p,'chest',x=-1.2*b); add(p,'spine1',x=-0.6*b); add(p,'neck',x=1.0*b)
    for sd,k in (('L',1),('R',-1)): add(p,'shoulder.'+sd,z=0.8*b*k)
def arms_hold(p,fx=35,fe=70,wide=6):   # tenir quelque chose devant soi à deux mains
    for sd,k in (('L',1),('R',-1)):
        p['upper_arm.'+sd]=[fx,0,-(17-wide)*k]; p['forearm.'+sd]=[fe,0,-4*k]; p['hand.'+sd]=[-10,0,-12*k]
# ---------------- clips ----------------
def idle(t):
    p=base(); breathe(p,t)
    s=S(TAU*t/6.0)
    p['@loc']=[0.012*s,0,0]; add(p,'hips',z=1.5*s); add(p,'spine',z=-0.8*s); add(p,'chest',z=-0.6*s)
    add(p,'thigh.L',z=-1.5*s,x=1); add(p,'thigh.R',z=-1.5*s,x=-1); add(p,'shin.L',x=-2-2*max(0,-s)); add(p,'shin.R',x=-2-2*max(0,s))
    add(p,'head',y=6*S(TAU*t/8.0+1),x=2*S(TAU*t/5.0))
    for sd,k in (('L',1),('R',-1)): add(p,'upper_arm.'+sd,x=1.5*S(TAU*t/6+k),z=-1*s*k)
    return p
def walk(t,carry=False,period=0.8):
    p=base(); ph=TAU*t/period; s=S(ph); c=C(ph)
    p['@loc']=[0,0,0.025*abs(C(ph))-0.012]
    add(p,'hips',y=6*s,z=2.5*c); add(p,'spine',y=-3*s); add(p,'chest',y=-4*s,x=3); add(p,'head',y=3*s,x=-2)
    for sd,k,o in (('L',1,0),('R',-1,math.pi)):
        q=ph+o; sq=S(q)
        add(p,'thigh.'+sd,x=26*sq+4)
        knee=-8-48*max(0,S(q+1.9))**1.5                       # le genou se plie pendant la phase d'élan
        add(p,'shin.'+sd,x=knee)
        add(p,'foot.'+sd,x=-12*S(q-0.6)-4)
        add(p,'toe.'+sd,x=10*max(0,-S(q-0.3)))
        if not carry:
            add(p,'upper_arm.'+sd,x=-20*sq); add(p,'forearm.'+sd,x=10+10*max(0,-sq))
    if carry: arms_hold(p,40,75)
    breathe(p,t,0.5)
    return p
def walk_carry(t): return walk(t,True)
def idle_carry(t):
    p=idle(t); arms_hold(p,40,75); return p
def reach(t,dur=1.4):   # tendre le bras vers un rayon, saisir, ramener
    p=idle(t*0.5); u=t/dur
    a=S(math.pi*min(1,u/0.5))**1 if u<0.5 else 1-0.6*((u-0.5)/0.5)
    a=max(0,min(1,a))
    add(p,'upper_arm.R',x=62*a,z=12*a); add(p,'forearm.R',x=-10*a); add(p,'hand.R',x=-15*a)
    g=1 if 0.4<u else 0
    for f in ('fingers.R','fingers2.R'): add(p,f,x=-14*a*(1-g)+45*g*a)
    add(p,'chest',x=8*a,y=-8*a); add(p,'head',x=-4*a,y=-6*a); add(p,'spine1',x=5*a)
    return p
def examine(t):   # regarder un objet tenu à hauteur de poitrine, le tourner
    p=base(); breathe(p,t)
    arms_hold(p,30,95,10)
    w=S(TAU*t/3.0)
    add(p,'hand.R',y=25*w,x=10*S(TAU*t/2.2)); add(p,'hand.L',y=15*w)
    add(p,'forearm.R',x=8*S(TAU*t/3.3)); add(p,'head',x=22+3*S(TAU*t/2.7),y=8*w,z=4*S(TAU*t/4))
    add(p,'neck',x=8); add(p,'chest',x=4)
    return p
def pay(t,dur=1.5):   # tendre la main au comptoir
    p=idle(t); u=t/dur; a=S(math.pi*min(1,u))
    add(p,'upper_arm.R',x=52*a,z=8*a); add(p,'forearm.R',x=28*a); add(p,'hand.R',x=-12*a,y=-30*a); add(p,'head',x=10*a); add(p,'chest',x=5*a)
    return p
def talk(t):
    p=idle(t)
    g=S(TAU*t/1.7); h=S(TAU*t/2.3+1)
    add(p,'upper_arm.R',x=18+10*g,z=6); add(p,'forearm.R',x=55+25*h); add(p,'hand.R',y=-30*g,x=-10)
    add(p,'upper_arm.L',x=10+6*h,z=-3); add(p,'forearm.L',x=35+20*g)
    add(p,'head',x=4*S(TAU*t/0.9),y=10*S(TAU*t/3.1),z=3*h)
    return p
def work(t):   # manipuler un objet à hauteur de taille (imprimante, rayon)
    p=base(); breathe(p,t)
    arms_hold(p,45,55,8)
    add(p,'forearm.R',x=12*S(TAU*t/0.9)); add(p,'hand.R',y=20*S(TAU*t/1.3),x=10*S(TAU*t/0.7))
    add(p,'forearm.L',x=8*S(TAU*t/1.6+2)); add(p,'hand.L',y=-15*S(TAU*t/1.1))
    add(p,'chest',x=10); add(p,'spine1',x=6); add(p,'head',x=18+4*S(TAU*t/2.5),y=6*S(TAU*t/3.7))
    return p
def wait(t):    # patienter : mains jointes devant, regard qui se promène, appui changeant
    p=idle(t)
    for sd,k in (('L',1),('R',-1)): p['upper_arm.'+sd]=[14,0,-10*k]; p['forearm.'+sd]=[62,0,-18*k]; p['hand.'+sd]=[0,0,-10*k]
    add(p,'head',y=22*S(TAU*t/7.0),x=-3*S(TAU*t/5.0))
    return p
def sit(t):     # assis (atelier de peinture) : mains qui travaillent sur la table
    p=base(); breathe(p,t)
    p['@loc']=[0,0.02,-0.43]
    for sd in 'LR': p['thigh.'+sd]=[88,0,0]; p['shin.'+sd]=[-86,0,0]; p['foot.'+sd]=[-4,0,0]
    add(p,'thigh.L',z=-4); add(p,'thigh.R',z=4)
    arms_hold(p,38,60,6)
    add(p,'hand.R',y=18*S(TAU*t/1.4),x=12*S(TAU*t/0.8)); add(p,'chest',x=12); add(p,'head',x=22+3*S(TAU*t/3),y=5*S(TAU*t/5))
    return p
CLIPS={'idle':(idle,8.0),'walk':(walk,0.8),'walk_carry':(walk_carry,0.8),'idle_carry':(idle_carry,8.0),'reach':(reach,1.4),
       'examine':(examine,6.0),'pay':(pay,1.5),'talk':(talk,6.0),'work':(work,6.0),'wait':(wait,14.0),'sit':(sit,6.0)}
def bake_clip(rig,name,fn,dur,step=2):
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    act=bpy.data.actions.new(name); act.use_fake_user=True
    rig.animation_data_create(); rig.animation_data.action=act
    for pb in rig.pose.bones: pb.rotation_mode='XYZ'
    n=int(round(dur*FPS))
    for f in list(range(0,n,step))+[n]:
        p=fn(f/FPS if f<n else (0 if name.split('_',1)[1] in LOOPS else dur))
        for pb in rig.pose.bones:
            if pb.name=='root': continue
            v=p.get(pb.name,[0,0,0]); pb.rotation_euler=[math.radians(a) for a in v]
            pb.keyframe_insert('rotation_euler',frame=f+1)
        h=rig.pose.bones['hips']
        # @loc est en repère monde (x droite, y avant/arrière, z haut) -> repère local de l'os hips (y=haut, z=-Y monde)
        lx,ly,lz=p['@loc']; h.location=(lx,lz,-ly); h.keyframe_insert('location',frame=f+1)
    return act
LOOPS={'idle','walk','walk_carry','idle_carry','examine','talk','work','wait','sit'}
def build(sex):   # actions préfixées par sexe (le jeu retire le préfixe)
    rig=bpy.data.objects['RIG_'+sex]
    for name,(fn,dur) in CLIPS.items(): bake_clip(rig,f'{sex}_{name}',fn,dur)
    rig.animation_data.action=bpy.data.actions[f'{sex}_idle']
    return list(CLIPS)
for s in globals().get('SEXES','MF'): print(s,build(s))
