# Atelier — objets de décor (x_*) : fixés aux murs/plafond qui ne bougent pas avec les agrandissements, ou au mur du fond
# de la boutique via son groupe (backG) qui suit l'agrandissement. Aucun objet au sol : le placement libre des meubles reste intact.
# Coordonnées = monde du jeu (x_back : repère de backG = monde quand la boutique n'est pas agrandie).
exec(open(r"C:\Users\rioma\Desktop\mon jeu\assets\source\a0_lib.py",encoding='utf-8').read())
exec(open(r"C:\Users\rioma\Desktop\mon jeu\assets\source\a2_shop.py",encoding='utf-8').read().split("DECOR={")[0])   # matériaux + helpers boutique
import random
PAL=['orange','yellow','blue','green','red','pink','white','teal']
def lathe(prof,x,y,z,mk,seg=20,s=1.0):
    """objet de révolution (profil [(r,h)] en m) : vases, pièces d'échecs, fusées"""
    bm=bmesh.new(); vs=[bm.verts.new((r*s,0,h*s)) for r,h in prof]
    for a,b in zip(vs,vs[1:]): bm.edges.new((a,b))
    bmesh.ops.spin(bm,geom=bm.verts[:]+bm.edges[:],cent=(0,0,0),axis=(0,0,1),angle=2*math.pi,steps=seg,use_merge=True)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bmesh.ops.translate(bm,vec=T(x,y,z),verts=bm.verts)
    o=add_bm(bm,mk,'lathe')
    for p in o.data.polygons: p.use_smooth=True
    return o
VASE=[(0,0),(.03,0),(.04,.03),(.035,.07),(.022,.1),(.026,.12),(0,.12)]
PAWN=[(0,0),(.022,0),(.022,.008),(.014,.014),(.009,.04),(.014,.045),(.012,.05),(.0,.06)]
ROOK=[(0,0),(.024,0),(.024,.008),(.015,.016),(.013,.055),(.019,.06),(.019,.075),(0,.075)]
KING=[(0,0),(.026,0),(.026,.009),(.016,.018),(.011,.075),(.018,.08),(.01,.09),(.004,.105),(0,.105)]
def rocket(x,y,z,mk,s=1):
    lathe([(0,0),(.018,0),(.02,.02),(.02,.09),(.012,.12),(0,.14)],x,y,z,mk,s=s)
    for a in range(3): box(.003*s,.035*s,.03*s,x+math.cos(a*2.1)*.02*s,y+.015*s,z+math.sin(a*2.1)*.02*s,'kick',ry=-a*2.1)
def gear(x,y,z,mk,r=.05,face='z'):
    cyl(r,r,.012,x,y,z,mk,seg=24,axis=face)
    for a in range(10):
        an=a*math.pi/5; dx,dy=math.cos(an)*(r+.008),math.sin(an)*(r+.008)
        if face=='z': box(.014,.014,.012,x+dx,y+dy,z,mk,rz=an)
        else: box(.012,.014,.014,x,y+dy,z+dx,mk,rx=an)
    cyl(r*.3,r*.3,.014,x,y,z,'kick',seg=14,axis=face)
def benchy(x,y,z,mk,s=1):   # petit bateau stylisé (silhouette du test d'impression)
    box(.09*s,.03*s,.045*s,x,y+.015*s,z,mk,bevel=.01*s); box(.04*s,.035*s,.035*s,x-.01*s,y+.045*s,z,mk,bevel=.004*s)
    cyl(.008*s,.008*s,.025*s,x+.01*s,y+.07*s,z,mk,seg=10)
def frame(x,y,z,w,h,face,mk='metal',art=None,seed=0):
    """cadre + affiche géométrique (face : direction de la normale 'z-' (regarde -z), 'z+', 'x-', 'x+')"""
    random.seed(seed); n,s=face[0],(1 if face[1]=='+' else -1)
    th=.02; depth=lambda d: (d if n=='x' else 0, d if n=='z' else 0)
    def B(ww,hh,u,v,off,mkk,dd=.006):
        if n=='z': box(ww,hh,dd,x+u,y+v,z+s*off,mkk,bevel=.002)
        else: box(dd,hh,ww,x+s*off,y+v,z+u,mkk,bevel=.002)
    B(w,h,0,0,0,mk,.025); B(w-.05,h-.05,0,0,.013,'paper',.004)
    cols=art or random.sample(PAL,3)
    for i in range(3):
        ww=(w-.12)*random.uniform(.3,.7); hh=(h-.12)*random.uniform(.2,.5)
        B(ww,hh,random.uniform(-(w-.12-ww)/2,(w-.12-ww)/2),random.uniform(-(h-.12-hh)/2,(h-.12-hh)/2),.017+i*.002,cols[i],.003)
def wall_shelf(x0,x1,y,z,face,mk='woodL',d=.22):
    n,s=face[0],(1 if face[1]=='+' else -1); L=x1-x0; c=(x0+x1)/2
    if n=='z':
        box(L,.025,d,c,y,z+s*d/2,mk,bevel=.004)
        for u in (x0+.08,x1-.08): box(.02,.12,.02,u,y-.07,z+s*.012,'metal'); box(.02,.02,d*.8,u,y-.02,z+s*d*.4,'metal',rx=0)
    else:
        box(d,.025,L,z+s*d/2,y,c,mk,bevel=.004)
        for u in (x0+.08,x1-.08): box(.02,.12,.02,z+s*.012,y-.07,u,'metal'); box(d*.8,.02,.02,z+s*d*.4,y-.02,u,'metal')

# ---------------------------------------------------------------- boutique : mur du fond (groupe backG)
def x_back():
    Z=-4.19
    for i,(cx,w,h) in enumerate(((-4.0,.5,.7),(-3.25,.7,.5),(-2.45,.5,.7))): frame(cx,2.25,Z,w,h,'z+',seed=10+i)
    wall_shelf(-4.4,-2.05,1.6,Z-.01,'z+')
    xs=[-4.3,-4.12,-3.95,-3.7,-3.45,-3.2,-2.95,-2.7,-2.45,-2.25]
    for i,xx in enumerate(xs):
        zz=Z+.11; y=1.6125; mk=PAL[i%len(PAL)]
        k=i%5
        if k==0: lathe(VASE,xx,y,zz,mk,s=1.1)
        elif k==1: benchy(xx,y,zz,mk,1.2)
        elif k==2: lathe(KING,xx,y,zz,mk)
        elif k==3: rocket(xx,y,zz,mk)
        else: lathe(ROOK,xx,y,zz,mk)
    # deuxième étagère entre l'enseigne et l'horloge
    wall_shelf(1.05,2.75,1.45,Z-.01,'z+')
    for i,xx in enumerate((1.2,1.45,1.7,1.95,2.2,2.45,2.65)):
        mk=PAL[(i+3)%len(PAL)]; y=1.4625; zz=Z+.11
        (lathe(PAWN,xx,y,zz,mk,s=1.3) if i%3==0 else lathe(VASE,xx,y,zz,mk) if i%3==1 else gear(xx,y+.06,zz-.04,mk,.045))
    frame(1.9,2.15,Z,.9,.55,'z+',art=['orange','teal','yellow'],seed=3)

# ---------------------------------------------------------------- boutique : intérieur de la façade, à droite de la porte (x 2.6..4.8)
def x_facade_in():
    Z=4.79
    frame(3.2,1.95,Z,.6,.8,'z-',seed=21); frame(4.15,2.05,Z,.6,.6,'z-',seed=22)
    wall_shelf(2.8,4.6,1.45,Z+.01,'z-')
    for i,xx in enumerate((2.95,3.2,3.45,3.7,3.95,4.2,4.45)):
        mk=PAL[(i+1)%len(PAL)]; y=1.4625; zz=Z-.11
        [lambda:benchy(xx,y,zz,mk,1.3),lambda:lathe(VASE,xx,y,zz,mk),lambda:rocket(xx,y,zz,mk),lambda:lathe(KING,xx,y,zz,mk)][i%4]()

# ---------------------------------------------------------------- boutique : plantes suspendues devant la vitrine
def x_hang():
    random.seed(7)
    for x in (-3.8,-2.0,-.4):
        z=4.35; y=2.1
        for a in range(3):   # suspente en macramé
            an=a*2.1; tube([[x,RH,z],[x+math.cos(an)*.09,y+.1,z+math.sin(an)*.09],[x+math.cos(an)*.08,y,z+math.sin(an)*.08]],.004,'paper')
        lathe([(0,0),(.07,0),(.1,.04),(.11,.12),(0,.12)],x,y-.02,z,'white',seg=20)
        for n in range(9):
            an=n/9*6.283; L=.25+random.random()*.25
            tube([[x,y+.1,z],[x+math.cos(an)*.12,y+.08,z+math.sin(an)*.12],[x+math.cos(an)*.18,y+.1-L,z+math.sin(an)*.18]],.006,'leaf' if n%2 else 'leaf2')

# ---------------------------------------------------------------- atelier : établi mural / panneau perforé (mur z=5, x 5.3..6.9)
def x_peg():
    Z=4.99; x0,x1=5.3,6.95; c=(x0+x1)/2
    box(x1-x0,1.0,.02,c,1.7,Z,'white',bevel=.004)
    box(x1-x0+.04,.03,.04,c,2.215,Z-.01,'metal'); box(x1-x0+.04,.03,.04,c,1.185,Z-.01,'metal')
    for i in range(14):
        for j in range(8): cyl(.005,.005,.004,x0+.08+i*.115,1.26+j*.115,Z-.011,'kick',seg=6,axis='z')
    zz=Z-.03
    # tournevis
    for i,mk in enumerate(('orange','yellow','blue','red')):
        x=x0+.12+i*.07; cyl(.012,.014,.09,x,1.95,zz,mk,seg=10); cyl(.003,.003,.12,x,1.84,zz,'chrome',seg=6)
    # pinces
    for k,x in enumerate((5.75,5.9)):
        for s in (-1,1): tube([[x,2.05,zz],[x+s*.015,1.95,zz],[x+s*.03,1.85,zz]],.006,'red' if k==0 else 'blue')
        cyl(.008,.008,.01,x,2.05,zz,'chrome',seg=8,axis='z'); box(.012,.05,.006,x,2.09,zz,'chrome')
    # spatules de décollage
    for i,x in enumerate((6.1,6.22)):
        box(.03,.1,.01,x,1.97,zz,'kick',bevel=.004); box(.05,.06,.002,x,1.89,zz,'chrome')
    # pied à coulisse
    box(.02,.18,.006,6.45,1.92,zz,'chrome'); box(.05,.012,.006,6.44,2.0,zz,'chrome'); box(.04,.012,.006,6.445,1.86,zz,'chrome'); box(.03,.03,.008,6.46,1.95,zz,'kick')
    # rouleaux de ruban, clé, ciseaux
    for i,(x,mk) in enumerate(((6.65,'blue'),(6.8,'yellow'))): cyl(.04,.04,.025,x,1.95,zz-.01,mk,seg=20,axis='z'); cyl(.025,.025,.027,x,1.95,zz-.01,'kraft',seg=16,axis='z')
    box(.02,.16,.006,5.45,1.5,zz,'chrome',rz=.3); cyl(.018,.018,.006,5.42,1.59,zz,'chrome',seg=12,axis='z')
    for s in (-1,1): tube([[5.65,1.55,zz],[5.65+s*.02,1.48,zz],[5.65+s*.02,1.4,zz]],.005,'chrome'); cyl(.02,.02,.006,5.65+s*.025,1.6,zz,'orange',seg=12,axis='z')
    # boîtes de rangement (petites pièces) sur une tablette
    wall_shelf(5.95,6.9,1.45,Z-.01,'z-',mk='metal',d=.16)
    for i,mk in enumerate(('orange','blue','yellow','green','red')):
        box(.15,.08,.12,6.03+i*.18,1.505,Z-.08,mk,bevel=.008); box(.06,.015,.004,6.03+i*.18,1.505,Z-.142,'white')
    box(.3,.4,.008,6.1,1.4-.25,Z,'yellow',bevel=.004)   # panneau sécurité (lunettes obligatoires)
    cyl(.07,.07,.004,6.1,1.22,Z-.006,'blue',seg=24,axis='z'); box(.09,.025,.003,6.1,1.22,Z-.009,'white')

# ---------------------------------------------------------------- atelier : étagères murales à bobines (mur x=11.8, au-dessus des imprimantes)
def x_spoolwall():
    X=11.79
    for (z0,z1) in ((-4.3,-2.2),(3.1,4.6)):
        for y in (2.1,2.55):
            wall_shelf(z0,z1,y,X,'x-',mk='woodL',d=.2)
            n=int((z1-z0-.1)/.17)
            for i in range(n):
                zz=z0+.12+i*.17; mk=PAL[(i+int(y*10))%len(PAL)]
                if (i+int(y*10))%4==3: box(.16,.16,.15,X-.1,y+.093,zz,'kraft',bevel=.006)
                else:
                    cyl(.075,.075,.012,X-.1,y+.088,zz-.035,'kick',seg=22,axis='z'); cyl(.075,.075,.012,X-.1,y+.088,zz+.035,'kick',seg=22,axis='z')
                    cyl(.062,.062,.06,X-.1,y+.088,zz,mk,seg=22,axis='z')
    # extincteur + panneau
    cyl(.07,.07,.42,X-.09,1.0,4.72,'red',seg=18,bevel=.01); lathe([(0,0),(.07,0),(.05,.05),(0,.06)],X-.09,1.21,4.72,'red',seg=18)
    cyl(.018,.018,.06,X-.09,1.29,4.72,'kick',seg=10); tube([[X-.09,1.3,4.71],[X-.03,1.25,4.64],[X-.03,1.05,4.64]],.008,'kick')
    box(.02,.04,.18,X-.01,1.0,4.72,'metal'); box(.004,.25,.25,X-.004,1.42,4.72,'red',bevel=.002)
    box(.004,.12,.06,X-.007,1.42,4.72,'white')

# ---------------------------------------------------------------- atelier : chemin de câbles au plafond
def x_tray():
    for z in (-.2,):
        box(6.4,.012,.2,8.5,2.78,z,'metal');
        for s in (-1,1): box(6.4,.05,.012,8.5,2.8,z+s*.1,'metal')
        for x in (5.6,7.2,8.8,10.4,11.6): box(.02,.2,.02,x,2.9,z,'metal'); box(.02,.02,.22,x,2.775,z,'metal')
        for k,mk in enumerate(('blue','orange','kick','yellow')): cyl(.008,.008,6.3,8.5,2.795,z-.06+k*.04,mk,seg=8,axis='x')

PROPS={'x_back':x_back,'x_facade_in':x_facade_in,'x_peg':x_peg,'x_spoolwall':x_spoolwall,'x_tray':x_tray}
def build_props(only=None):
    shop_mats(); out={}
    for name,f in PROPS.items():
        if only and name not in only: continue
        PARTS.clear(); f(); root,n=finish(name,'PROPS'); out[name]=n
    print(out)
build_props(globals().get('ONLY'))
