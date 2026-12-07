# Atelier — imprimantes 3D (corps statiques). Helpers communs : a0_lib.py
exec(open(r"C:\Users\rioma\Desktop\mon jeu\assets\source\a0_lib.py",encoding='utf-8').read())
def std():
    box(.58,.05,.5,0,.037,0,'frame',bevel=.008,seg=3)                                    # socle
    box(.56,.012,.004,0,.054,.251,'acc',bevel=.001)                                       # liseré
    for x,z in [(-.25,-.21),(.25,-.21),(-.25,.21),(.25,.21)]: cyl(.024,.028,.012,x,.006,z,'rub',seg=14,bevel=.002)
    box(.06,.1,.24,.32,.06,-.04,'dark',bevel=.006,seg=2)                                  # alimentation
    vents(.351,.03,-.04,5,.016,.2,True)
    box(.03,.012,.5,0,.068,0,'steel',bevel=.002)                                          # rail Y
    for x in (-.1,.1): cyl(.006,.006,.48,x,.07,0,'alu',seg=10,axis='z')
    box(.008,.004,.46,0,.076,0,'blk'); box(.045,.045,.045,0,.085,-.232,'blk',bevel=.004); box(.047,.006,.047,0,.11,-.232,'alu',bevel=.001)
    box(.03,.012,.02,0,.085,-.2075,'label')                                               # étiquette moteur
    for x in (-.27,.27):
        extrusion(x,-.12,.06,.70,'frame')                                                  # montants 2040 -> 2 x 2020
        cyl(.006,.006,.58,x*.89,.38,-.095,'alu',seg=10); cyl(.005,.005,.56,x*.78,.38,-.12,'brass',seg=10)   # guide + vis Z
        box(.05,.045,.05,x*.78,.085,-.12,'blk',bevel=.004); box(.052,.006,.052,x*.78,.11,-.12,'alu',bevel=.001)
        cyl(.012,.012,.02,x*.78,.122,-.12,'brass',seg=12)                                  # accouplement
        screws([(x,.09,-.0985,'z'),(x,.68,-.0985,'z')])
    box(.6,.04,.04,0,.72,-.12,'frame',bevel=.004)                                         # traverse haute
    box(.02,.12,.02,0,.8,-.12,'frame',bevel=.003); cyl(.01,.01,.11,0,.86,-.12,'alu',seg=12,axis='x')   # porte-bobine
    cyl(.016,.016,.008,.06,.86,-.12,'blk',seg=14,axis='x')
    b=box(.23,.095,.04,-.17,.12,.266,'frame',bevel=.006,rx=-.5)                           # boîtier de commande
    cyl(.014,.014,.012,-.06,.105,.29,'blk',seg=18,axis='z'); cyl(.009,.009,.016,-.06,.105,.297,'alu',seg=14,axis='z')  # molette
    tube([[-.17,.1,.24],[-.25,.075,.15],[-.27,.075,-.02],[-.21,.08,-.1]],.006,'blk')
    tube([[.3,.06,.08],[.2,.07,.2],[.05,.07,.24],[-.06,.09,.25]],.005,'blk')
    tube([[-.27,.66,-.1],[-.23,.6,-.03],[-.2,.5,-.03]],.004,'blk')
    # chaîne porte-câbles du plateau (maillons)
    for i in range(9): box(.018,.012,.022,.14,.08+.0*i,-.2+i*.024,'blk',bevel=.002)

def enclosed(k):
    box(.66,.1,.6,0,.05,0,'frame',bevel=.012,seg=3)                                       # socle
    box(.66,.05,.6,0,.675,0,'frame',bevel=.012,seg=3)                                     # capot
    box(.66,.6,.03,0,.38,-.285,'frame',bevel=.006)                                        # dos
    for s in (-1,1): box(.03,.6,.6,s*.315,.38,0,'frame',bevel=.006)                        # flancs
    box(.66,.03,.03,0,.69,.29,'acc',bevel=.005); box(.66,.025,.02,0,.115,.3,'acc',bevel=.004)
    for x in (-.32,.32): box(.02,.54,.02,x,.38,.3,'frame',bevel=.004)                      # cadre de porte
    box(.64,.02,.02,0,.65,.3,'frame',bevel=.004)
    for y in (.22,.54): box(.012,.04,.02,-.333,y,.3,'alu',bevel=.002)                      # charnières
    for y in (.22,.54): cyl(.004,.004,.05,-.333,y,.3,'steel',seg=8)
    box(.015,.13,.025,.27,.4,.315,'alu',bevel=.005)                                       # poignée
    for y in (.35,.45): cyl(.005,.005,.02,.27,y,.302,'steel',seg=8,axis='z')
    for s in (-1,1): vents(s*.332,.17,-.04,5,.026,.26,True)
    cyl(.062,.062,.008,-.334,.49,-.05,'dark',seg=24,axis='x')                              # ventilateur latéral
    cyl(.018,.018,.012,-.338,.49,-.05,'blk',seg=14,axis='x')
    for a in range(4): box(.004,.11,.012,-.338,.49,-.05,'panel',rx=a*math.pi/4)
    box(.6,.56,.004,0,.38,-.268,'panel'); box(.6,.004,.54,0,.102,0,'dark')
    for s in (-1,1):
        box(.02,.02,.5,s*.27,.575,0,'alu',bevel=.002); box(.004,.012,.48,s*.256,.575,0,'blk')
        box(.045,.045,.045,s*.265,.575,-.245,'blk',bevel=.004); box(.03,.012,.002,s*.265,.575,-.2215,'label')
        cyl(.006,.006,.47,s*.22,.34,-.24,'brass',seg=10); cyl(.005,.005,.47,s*.285,.34,.2,'steel',seg=10)
    for (x,z) in [(-.29,-.26),(.29,-.26),(-.29,.26),(.29,.26)]: cyl(.03,.034,.012,x,-.004,z,'rub',seg=14,bevel=.002)
    screws([(x,y,.3115,'z') for x in (-.32,.32) for y in (.13,.63)])
    if k=='ultra':
        for x,z in [(-.32,-.29),(.32,-.29),(-.32,.29),(.32,.29)]: cyl(.036,.036,.66,x,.36,z,'frame',seg=20,bevel=.004)
        for x,z in [(-.32,-.29),(.32,-.29),(-.32,.29),(.32,.29)]: cyl(.039,.039,.012,x,.69,z,'acc',seg=20)
    if k=='fast':
        box(.06,.04,.04,.35,.42,-.05,'frame',bevel=.005); cyl(.01,.01,.12,.4,.42,-.05,'alu',seg=12,axis='x')
        cyl(.016,.016,.008,.44,.42,-.05,'blk',seg=14,axis='x')
    else:
        ay=.79   # boîte multi-bobines ouverte devant : les 3 bobines se voient
        box(.6,.014,.38,0,ay-.073,-.05,'frame',bevel=.005); box(.6,.014,.38,0,ay+.073,-.05,'frame',bevel=.005)
        box(.6,.16,.014,0,ay,-.233,'frame',bevel=.005)
        for x in (-.293,.293): box(.014,.16,.38,x,ay,-.05,'frame',bevel=.005)
        box(.57,.13,.004,0,ay,-.224,'panel')                                               # fond intérieur sombre
        box(.6,.02,.38,0,ay+.09,-.05,'acc',bevel=.006)                                     # couvercle
        for y in (ay-.068,ay+.068): box(.6,.016,.018,0,y,.137,'acc',bevel=.004)             # cadre avant
        for x in (-.29,-.134,0,.134,.29): box(.014,.13,.018,x,ay,.137,'frame',bevel=.003)   # séparations des 4 baies
        for x in (-.067,.067,.2): box(.03,.008,.002,x,ay-.055,.147,'label')                 # étiquettes de baie
        for x,ck in ((-.067,'label'),(.067,'dark'),(.2,'acc')): spool(x,ay,-.03,.52,ck)   # mêmes places que le code
        tube([[0,.71,-.2],[.02,.70,-.25],[.15,.70,-.27],[.25,.66,-.27]],.005,'blk')         # tubes PTFE

def build():
    mats()
    for k in ('std','fast','pro','ultra'):
        PARTS.clear()
        std() if k=='std' else enclosed(k)
        root,n=finish('prn_'+k,'PRINTERS'); print(root.name,n,'faces')
build()
