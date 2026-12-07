# Atelier — boutique et atelier : décors fixes (d_*) et meubles achetables (types FT) pour atelier_assets.glb.
# Coordonnées = celles du code du jeu (décors : repère monde ou repère local indiqué ; meubles : repère local du meuble).
# Les parties fonctionnelles restent dans le code : objets en rayon, étiquettes, écrans, hitbox, fantôme de placement.
exec(open(r"C:\Users\rioma\Desktop\mon jeu\assets\source\a0_lib.py",encoding='utf-8').read())
import random
RH=3.0; CTOP=1.06
def shop_mats():
    mats()
    S=lambda h,r=.6,m=0.,e=None: mat('s_'+h,srgb(h),r,m,srgb(e) if e else None)
    M.update(teal=S('2f6f73',.55),teal2=S('264f52',.5),stone=S('efe9df',.22),wood=S('c8955b',.5),woodD=S('7a4f2c',.55),woodL=S('e2bf8a',.5),
             metal=S('2a2c31',.4,.6),chrome=S('c9ced4',.18,1.),kick=S('1b1b1f',.7),white=S('f7f5f0',.45),orange=S('ff5d3a',.5),
             yellow=S('ffbe0b',.5),blue=S('3a86ff',.45),green=S('8ac926',.5),red=S('d62828',.45),pink=S('ff4fa3',.45),purple=S('2a1d4a',.5),
             leaf=S('3f8f45',.7),leaf2=S('2f7a3a',.7),pot=S('c8643c',.75),soil=S('4a3324',.95),fabric=S('3a5a8c',.9),fabric2=S('4a6fa8',.9),
             kraft=S('b98b5a',.85),paper=S('fffdf9',.8),gold=S('c9a227',.3,.9),cyan=S('27e0ff',.3,0,'27e0ff'),bulb=S('fff4dc',.3,0,'fff4dc'),
             sand=S('e9d8a6',.9),screen=S('111316',.25))
    for k,h,a in (('glass','cfe9f3',.22),('aquaglass','5fb7d4',.45)):
        m=mat('s_'+k,srgb(h),.05,0); b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Alpha'].default_value=a
        try: m.surface_render_method='BLENDED'
        except AttributeError: m.blend_method='BLEND'
        M[k]=m
def slats(x0,x1,z,y0,y1,face,mk='woodL',w=.045,gap=.012,depth=.018):
    """lattes verticales devant une face (face='x' : le long de z au x donné ; 'z' : le long de x au z donné)"""
    n=int((x1-x0)/(w+gap)); off=(x1-x0-n*(w+gap)+gap)/2
    for i in range(n):
        c=x0+off+i*(w+gap)+w/2
        if face=='x': box(depth,y1-y0,w,z,(y0+y1)/2,c,mk,bevel=.004,seg=2)
        else: box(w,y1-y0,depth,c,(y0+y1)/2,z,mk,bevel=.004,seg=2)

# ---------------------------------------------------------------- décors fixes (repère monde)
def d_counter():
    # deux caissons en L : A (x 2.2..2.9, z -.2..2.4) et B (x 2.2..4.8, z 2.4..3.0), dessus pierre, devant en lattes bois
    box(.7,.92,2.6,2.55,.5,1.1,'teal',bevel=.01); box(2.6,.92,.6,3.5,.5,2.7,'teal',bevel=.01)
    box(.8,.06,2.7,2.55,1.03,1.1,'stone',bevel=.02,seg=4); box(2.7,.06,.7,3.5,1.03,2.7,'stone',bevel=.02,seg=4)
    box(.03,.08,2.56,2.205,.04,1.1,'kick'); box(2.56,.08,.03,3.5,.04,2.995,'kick')
    slats(-.12,2.32,2.19,.1,.96,'x'); slats(2.28,4.72,3.01,.1,.96,'z')
    box(.02,.02,2.5,2.183,.98,1.1,'metal'); box(2.5,.02,.02,3.5,.98,3.017,'metal')            # baguette sous le plateau
    # côté vendeur : niches ouvertes avec sacs kraft et boîtes
    for z in (.2,.9,1.6):
        box(.04,.62,.6,2.905,.45,z,'teal2'); box(.3,.02,.56,2.76,.42,z,'white')
    for i,z in enumerate((.05,.18,.75,.88,1.48)):
        box(.16,.22,.1,2.78,.55,z,'kraft',bevel=.004)
    for x in (3.0,3.4,3.8,4.2): box(.3,.04,.5,x,.55,2.42,'white')
    for x in (3.0,3.42): box(.22,.12,.22,x,.63,2.45,'kraft',bevel=.006)
    box(.18,.3,.12,4.4,.75,2.45,'orange',bevel=.01)                                           # présentoir à cartes
def d_ceiling():
    for z in (-2.6,.3,3.2): box(9.6,.16,.12,0,RH-.08,z,'metal',bevel=.006)
    cyl(.2,.2,9.5,0,RH-.45,-.95,'chrome',seg=28,axis='x')
    for x in range(-4,5,1): cyl(.205,.205,.03,x,RH-.45,-.95,'metal',seg=28,axis='x')       # colliers de gaine
    for x in (-4,-2,0,2,4): box(.05,.25,.46,x,RH-.15,-.95,'metal',bevel=.004)
    for x,z in ((-3.3,-1.5),(-3.3,1.7),(-.35,-1.5),(-.35,1.7),(2.55,-1.5),(2.55,1.7)):
        cyl(.006,.006,.6,x,RH-.3,z,'kick',seg=6)
        cyl(.06,.21,.2,x,2.42,z,'metal',seg=28,bevel=.004); cyl(.065,.065,.05,x,2.53,z,'metal',seg=16)
        cyl(.212,.212,.012,x,2.325,z,'orange',seg=28)                                          # liseré de l'abat-jour
        cyl(.05,.05,.07,x,2.37,z,'bulb',seg=14)
def d_facade():
    for x in (-4.4,-2.8,-1.2,.4): box(.07,1.8,.24,x,1.6,4.9,'metal',bevel=.008)
    box(4.9,.07,.26,-2,.7,4.9,'metal',bevel=.008); box(4.9,.07,.26,-2,2.5,4.9,'metal',bevel=.008)
    box(4.9,.04,.34,-2,.66,4.98,'stone',bevel=.01)                                            # appui de fenêtre
    box(10.2,1.1,.3,0,RH+.55,4.95,'teal',bevel=.02,seg=3)
    box(10.2,.06,.34,0,RH+.02,4.95,'orange',bevel=.01); box(10.2,.06,.34,0,RH+1.08,4.95,'metal',bevel=.01)
    box(6,.32,.06,-2,.16,5.03,'kick',bevel=.006); box(2.4,.32,.06,3.8,.16,5.03,'kick',bevel=.006)
    for x in (1,2.6): box(.06,2.45,.26,x,1.225,4.9,'metal',bevel=.006)
    box(1.66,.08,.26,1.8,2.45,4.9,'metal',bevel=.006)
    box(1.7,.04,.7,1.8,2.62,5.25,'metal',bevel=.008)                                          # auvent de porte
    for x in (1.0,2.6): cyl(.01,.01,.55,x,2.47,5.13,'metal',seg=8,axis='z')
    # store banne rayé (inclinaison .35 rad, comme le code)
    import math as _m
    for i in range(10):
        x=-4.42+i*.49; box(.49,.05,1.0,x+.245,2.64,5.38,'orange' if i%2==0 else 'white',rx=.35,bevel=.004)
    for x in (-4.4,.4): tube([[x,2.75,5.02],[x,2.55,5.5],[x,2.44,5.82]],.012,'metal')
    # appliques col de cygne au-dessus de l'enseigne
    for x in (-3.6,-.4):
        tube([[x,RH+1.15,5.1],[x,RH+1.32,5.22],[x,RH+1.3,5.42]],.012,'metal'); cyl(.05,.09,.08,x,RH+1.26,5.44,'metal',seg=16); cyl(.045,.045,.01,x,RH+1.22,5.44,'bulb',seg=14)
def d_rack():
    # repère local de rackG (le code le place et le tourne) ; les bobines restent dessinées par le code
    for x,z in ((-.78,-.22),(.78,-.22),(-.78,.22),(.78,.22)): box(.04,2,.04,x,1,z,'metal',bevel=.004)
    for x in (-.78,.78):
        box(.006,1.9,.4,x,1,0,'metal')                                                        # flancs perforés (trous en losange)
        for y in range(8):
            for z in range(4): box(.008,.025,.025,x,.2+y*.22,-.15+z*.1,'kick',rx=.785)
    for y in (.12,.62,1.12,1.62):
        box(1.6,.03,.48,0,y,0,'woodL',bevel=.005); box(1.6,.04,.02,0,y-.005,.245,'orange',bevel=.003)
        for x in (-.5,0,.5): box(.12,.03,.004,x,y-.005,.257,'white')                           # étiquettes de rayon
    for x in (-.55,-.2,.15,.5): box(.28,.16,.36,x,1.78,0,'kraft',bevel=.008)                  # cartons de réserve au sommet
    box(1.66,.03,.5,0,2.0,0,'metal',bevel=.004)
def d_desk():
    box(2.1,.05,.7,3.35,.735,-3.86,'woodL',bevel=.008,seg=3)
    for x,z in ((2.35,-4.15),(4.35,-4.15),(2.35,-3.56),(4.35,-3.56)): box(.05,.72,.05,x,.36,z,'metal',bevel=.006)
    box(.42,.6,.62,4.05,.36,-3.86,'white',bevel=.008)                                         # caisson à tiroirs
    for y in (.17,.37,.55): box(.01,.16,.56,3.837,y,-3.86,'white',bevel=.004); box(.012,.012,.14,3.83,y+.05,-3.86,'chrome')
    box(.78,.48,.04,3.35,1.08,-4.02,'kick',bevel=.01); box(.06,.3,.06,3.35,.88,-4.05,'metal',bevel=.006); box(.3,.02,.2,3.35,.77,-4.05,'metal',bevel=.006)
    box(.46,.02,.15,3.35,.77,-3.66,'metal',bevel=.004); box(.06,.02,.1,3.75,.77,-3.66,'metal',bevel=.008)
    for i in range(5):
        for j in range(14): box(.026,.006,.022,3.35-.18+j*.027,.782,-3.70+i*.025,'kick')        # touches du clavier
    cyl(.04,.036,.1,2.62,.81,-3.72,'paper',seg=18); tube([[2.66,.84,-3.72],[2.69,.815,-3.72],[2.66,.79,-3.72]],.007,'paper')
    cyl(.035,.03,.1,2.55,.81,-4.0,'orange',seg=14)                                            # pot à crayons
    for dx in (-.01,.01): cyl(.004,.004,.14,2.55+dx,.86,-4.0,'yellow',seg=6)
    tube([[2.45,.76,-4.12],[2.45,1.05,-4.1],[2.62,1.18,-3.95]],.01,'metal'); cyl(.03,.07,.08,2.64,1.13,-3.93,'metal',seg=16)   # lampe de bureau
    cyl(.07,.06,.12,4.15,.82,-4.05,'pot',seg=16);
    for i in range(6): box(.05,.12,.01,4.15+.03*math.cos(i),.92,-4.05+.03*math.sin(i),'leaf',rz=.3*math.cos(i*2),rx=.3*math.sin(i*2))
    box(.21,.004,.3,2.9,.762,-3.75,'paper',ry=.2); box(.21,.004,.3,2.93,.766,-3.72,'paper',ry=.35)
    # chaise de bureau à roulettes (même place que le code)
    cx,cz=3.35,-3.0
    box(.48,.07,.46,cx,.47,cz,'fabric',bevel=.03,seg=3); box(.46,.52,.06,cx,.78,cz+.23,'fabric',bevel=.025,seg=3)
    cyl(.03,.03,.36,cx,.25,cz,'chrome',seg=12)
    for a in range(5):
        an=a*2*math.pi/5; ex,ez=cx+.25*math.cos(an),cz+.25*math.sin(an)
        box(.26,.03,.04,cx+.125*math.cos(an),.06,cz+.125*math.sin(an),'metal',ry=-an,bevel=.008); cyl(.025,.025,.03,ex,.025,ez,'kick',seg=10,axis='x')
    for s in (-1,1): box(.04,.04,.3,cx+s*.26,.62,cz+.02,'metal',bevel=.01)                    # accoudoirs

# ---------------------------------------------------------------- meubles (repère local)
LEVELS=[.35,.85,1.35]
def shelf(lv):
    top=LEVELS[lv-1]+.47
    box(.52,.1,1.64,0,.05,0,'metal',bevel=.008)
    box(.03,top-.1,1.58,-.235,(top+.1)/2,0,'white')                                           # fond perforé
    for y in range(int((top-.15)/.12)):   # perforations (allégées : jusqu'à 14 étagères à l'écran)
        for z in range(12): cyl(.006,.006,.004,-.218,.2+y*.12,-.69+z*.125,'kick',seg=6,axis='x')
    for z in (-.8,.8): box(.52,top+.04,.04,0,(top+.04)/2,z,'wood',bevel=.006)
    box(.47,.03,1.56,.005,.115,0,'white',bevel=.004)
    for y in LEVELS[:lv]: box(.47,.03,1.56,.005,y-.015,0,'white',bevel=.004); box(.018,.045,1.56,.243,y-.03,0,'teal2',bevel=.004)
    box(.56,.06,1.68,0,top+.03,0,'orange',bevel=.01); box(.04,.26,1.3,0,top+.19,0,'orange',bevel=.006)
    for z in (-.55,.55): box(.02,.1,.02,0,top+.11,z,'metal')
def plant():
    cyl(.25,.19,.46,0,.23,0,'pot',seg=24,bevel=.01); cyl(.26,.26,.04,0,.45,0,'pot',seg=24,bevel=.01); cyl(.23,.23,.01,0,.465,0,'soil',seg=24)
    random.seed(4)
    for n in range(14):
        an=n/14*math.pi*2+.3; h=.7+(n%4)*.16; r=.08+(n%3)*.07
        tube([[0,.45,0],[math.cos(an)*r*.4,.45+(h-.45)*.6,math.sin(an)*r*.4],[math.cos(an)*r,h,math.sin(an)*r]],.008,'leaf2')
        # feuille : losange plié (2 triangles) orienté vers l'extérieur
        bm=bmesh.new(); L=.22+random.random()*.06; W=.07
        v=[bm.verts.new(p) for p in ((0,0,0),(W,L*.5,.02),(0,L,0),(-W,L*.5,.02))]; bm.faces.new((v[0],v[1],v[2])); bm.faces.new((v[0],v[2],v[3]))
        bmesh.ops.transform(bm,matrix=Matrix.Translation(T(math.cos(an)*r,h,math.sin(an)*r))@Matrix.Rotation(-an+math.pi/2,4,'Z')@Matrix.Rotation(.9+random.random()*.5,4,'X'),verts=bm.verts)
        o=add_bm(bm,'leaf' if n%2 else 'leaf2','leaf'); mo=o.modifiers.new('s','SOLIDIFY'); mo.thickness=.006
def lamp():
    cyl(.18,.2,.04,0,.02,0,'metal',seg=24,bevel=.008); cyl(.02,.02,1.6,0,.82,0,'chrome',seg=12)
    cyl(.12,.22,.28,0,1.7,0,'paper',seg=28); cyl(.045,.045,.08,0,1.66,0,'bulb',seg=12); cyl(.03,.03,.02,0,1.84,0,'metal',seg=12)
def sofa():
    box(.8,.42,1.8,0,.21,0,'fabric',bevel=.04,seg=3); box(.22,.8,1.8,.29,.4,0,'fabric',bevel=.05,seg=3)
    for z in (-.85,.85): box(.8,.6,.12,0,.3,z,'fabric',bevel=.04,seg=3)
    for z in (-.45,.45): box(.55,.12,.8,-.08,.47,z,'fabric2',bevel=.05,seg=4)
    for z in (-.45,.45): box(.14,.4,.7,.16,.68,z,'fabric2',bevel=.06,seg=4,rz=-.15)
    for x,z in ((-.33,-.82),(.33,-.82),(-.33,.82),(.33,.82)): cyl(.025,.02,.06,x,.01,z,'woodD',seg=10)
def caisse():
    box(.76,.96,1.7,0,.5,0,'teal',bevel=.01); box(.84,.06,1.78,0,1.03,0,'stone',bevel=.02,seg=4)
    box(.03,.08,1.66,-.385,.04,0,'kick'); slats(-.8,.8,-.39,.1,.95,'x')
    box(.36,.12,.38,.12,CTOP+.06,-.5,'kick',bevel=.01); box(.05,.24,.32,.2,CTOP+.36,-.5,'kick',bevel=.008); box(.04,.16,.04,.18,CTOP+.2,-.5,'metal',bevel=.005)
    box(.2,.02,.12,-.05,CTOP+.01,-.1,'metal',bevel=.004)                                      # terminal de paiement
    box(.07,.11,.02,-.05,CTOP+.06,-.06,'kick',bevel=.004,rx=-.3)
def paint():
    box(.7,.05,1.8,0,.74,0,'woodL',bevel=.01,seg=3)
    for x,z in ((-.3,-.85),(.3,-.85),(-.3,.85),(.3,.85)): box(.05,.72,.05,x,.36,z,'metal',bevel=.006)
    box(.6,.03,1.7,0,.2,0,'metal',bevel=.004)                                                 # tablette basse
    for z in (-.45,.45):
        cyl(.17,.16,.07,.72,.49,z,'orange',seg=24,bevel=.01); cyl(.18,.18,.03,.72,.445,z,'woodL',seg=24)
        for dx,dz in ((-.1,-.1),(.1,-.1),(-.1,.1),(.1,.1)): cyl(.013,.013,.43,.72+dx,.215,z+dz,'metal',seg=8)
        cyl(.12,.12,.012,.72,.16,z,'metal',seg=24)
    box(.3,.012,.4,-.12,.772,.05,'paper',ry=.1)                                               # palette + pinceaux
    for i in range(3): cyl(.004,.004,.18,.12,.79,-.6+i*.03,'woodD',seg=6,axis='z')
def aqua():
    box(.6,.75,1.2,0,.375,0,'woodD',bevel=.01); box(.62,.04,1.22,0,.77,0,'metal',bevel=.006)
    box(.56,.55,1.16,0,1.03,0,'aquaglass'); box(.6,.05,1.2,0,1.33,0,'metal',bevel=.008)
    box(.5,.06,1.1,0,.79,0,'sand')
    for i,mk in enumerate(('orange','yellow','red','blue')):
        b=box(.03,.07,.12,(.1 if i%2 else -.1),.95+i*.07,-.35+i*.22,mk,bevel=.012); cyl(.0,.04,.05,(.1 if i%2 else -.1),.95+i*.07,-.35+i*.22+.08,mk,seg=8,axis='z')
    for i in range(5): tube([[.15-i*.06,.82,.3-i*.08],[.12-i*.06,.95,.32-i*.08],[.16-i*.06,1.12,.3-i*.08]],.012,'leaf')
    for x,z in ((-.15,-.3),(.05,.1)): cyl(.06,.08,.07,x,.85,z,'stone',seg=8)
def bonbon():
    cyl(.14,.18,.5,0,.25,0,'red',seg=24,bevel=.01); cyl(.2,.2,.03,0,.51,0,'chrome',seg=24)
    cyl(.19,.19,.34,0,.7,0,'glass',seg=28); cyl(.06,.06,.06,0,.92,0,'red',seg=16,bevel=.006)
    random.seed(2)
    for i in range(26):
        a=random.random()*6.28; r=random.random()*.15; y=.56+random.random()*.2
        cyl(.035,.035,.03,math.cos(a)*r,y,math.sin(a)*r,('yellow','blue','green','orange','pink')[i%5],seg=10,bevel=.012)
    cyl(.04,.04,.03,-.15,.34,0,'chrome',seg=14,axis='x'); box(.05,.06,.08,-.16,.18,0,'chrome',bevel=.006)
def distrib():
    box(.8,1.85,.7,0,.925,0,'red',bevel=.015,seg=3); box(.03,1.22,.52,-.405,1.15,0,'kick',bevel=.006)
    box(.02,1.2,.5,-.41,1.15,0,'glass')
    for i in range(4):
        box(.4,.012,.48,-.18,.66+i*.26,0,'white')
        for j in range(3): cyl(.03,.03,.14,-.36,.75+i*.26,-.16+j*.16,('yellow','blue','green','orange')[i],seg=12)
    box(.04,.2,.3,-.41,.3,0,'kick',bevel=.006); box(.02,.22,.1,-.41,1.0,.31,'metal',bevel=.004)   # trappe + monnayeur
    box(.82,.12,.72,0,1.79,0,'white',bevel=.01)
def arcade():
    box(.7,1.7,.75,0,.85,0,'purple',bevel=.012); box(.5,.05,.65,-.33,1.0,0,'kick',bevel=.008)
    box(.06,.5,.6,-.34,1.35,0,'kick',bevel=.008); box(.02,.45,.55,-.37,1.35,0,'cyan')
    cyl(.012,.012,.07,-.42,1.06,-.12,'metal',seg=8); cyl(.025,.025,.04,-.42,1.1,-.12,'pink',seg=14,bevel=.01)
    for z,mk in ((.05,'yellow'),(.15,'green'),(.25,'orange')): cyl(.025,.025,.03,-.42,1.04,z,mk,seg=14,bevel=.006)
    box(.72,.22,.77,0,1.8,0,'pink',bevel=.012); box(.02,.16,.6,-.365,1.8,0,'cyan')
    for s in (-1,1): box(.72,1.6,.02,0,.85,s*.385,'pink',bevel=.006)                            # flancs décorés
def vitrine():
    box(.66,.7,1.46,0,.35,0,'wood',bevel=.01); box(.03,.6,1.4,-.335,.35,0,'woodD',bevel=.004)
    box(.64,.9,1.44,0,1.15,0,'glass'); box(.7,.05,1.5,0,1.62,0,'metal',bevel=.008)
    for x,z in ((-.32,-.71),(.32,-.71),(-.32,.71),(.32,.71)): box(.025,.9,.025,x,1.15,z,'chrome')
    box(.6,.012,1.4,0,1.1,0,'glass')                                                          # tablette verre
    for z in (-.4,0,.4): cyl(.045,.045,.006,0,1.598,z,'bulb',seg=12)                           # spots
def trophy():
    box(.55,1.9,1.15,0,.95,0,'woodD',bevel=.012); box(.5,1.7,1.08,.02,.95,0,'paper')
    for s in range(3):
        box(.48,.03,1.06,.02,.5+s*.5,0,'wood',bevel=.004)
        for i in range(3):
            x,y,z=.04,.55+s*.5,-.35+i*.35
            cyl(.04,.06,.06,x,y,z,'kick',seg=14); cyl(.012,.012,.06,x,y+.06,z,'gold',seg=8)
            cyl(.07,.03,.12,x,y+.15,z,'gold',seg=18); tube([[x,y+.18,z-.07],[x,y+.13,z-.1],[x,y+.11,z-.06]],.006,'gold'); tube([[x,y+.18,z+.07],[x,y+.13,z+.1],[x,y+.11,z+.06]],.006,'gold')
    box(.02,1.7,1.08,-.255,.95,0,'glass')
def photo():
    box(1,2,.95,0,1,0,'orange',bevel=.02,seg=3); box(.02,1.6,.6,-.51,1,.1,'kick')
    box(.03,.25,.9,-.5,1.9,0,'yellow',bevel=.006); box(.02,.3,.3,-.51,1.4,-.3,'screen',bevel=.006)
    cyl(.05,.05,.03,-.52,1.55,-.3,'kick',seg=18,axis='x'); cyl(.03,.03,.01,-.535,1.55,-.3,'cyan',seg=14,axis='x')
    for i in range(8): cyl(.012,.012,.004,-.515,1.85,-.38+i*.11,'bulb',seg=8,axis='x')
    box(.04,.6,.02,-.5,1.0,.41,'kick')                                                       # rideau (pli)
def promo():
    cyl(.55,.55,.06,0,.72,0,'woodL',seg=40,bevel=.012); cyl(.07,.1,.7,0,.35,0,'metal',seg=16); cyl(.32,.32,.03,0,.015,0,'metal',seg=28,bevel=.008)
    cyl(.03,.03,.2,-.05,.85,-.02,'metal',seg=10); cyl(.2,.2,.035,-.05,.96,-.02,'woodL',seg=32,bevel=.008)

DECOR={'d_counter':d_counter,'d_ceiling':d_ceiling,'d_facade':d_facade,'d_rack':d_rack,'d_desk':d_desk}
FURN={'shelf2':lambda:shelf(2),'shelf3':lambda:shelf(3),'plant':plant,'lamp':lamp,'sofa':sofa,'caisse':caisse,'paint':paint,'aqua':aqua,'bonbon':bonbon,
      'distrib':distrib,'arcade':arcade,'vitrine':vitrine,'trophy':trophy,'photo':photo,'promo':promo}
def build_shop(only=None):
    shop_mats(); out={}
    for name,f in list(DECOR.items())+list(FURN.items()):
        if only and name not in only: continue
        PARTS.clear(); f()
        root,n=finish(name,'DECOR' if name.startswith('d_') else 'FURNITURE'); out[name]=n
    print(out)
build_shop(globals().get('ONLY'))
