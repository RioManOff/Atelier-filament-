# Atelier — meuble sous imprimante (d_bench). Repère du code : y=0 = dessus du plateau (BTOP), avant = +z, emprise .74 x .68.
exec(open(r"C:\Users\rioma\Desktop\mon jeu\assets\source\a0_lib.py",encoding='utf-8').read())
H=.82
def bench_mats():
    mats()
    S=lambda k,h,r=.6,m=0.: M.__setitem__(k,mat('b_'+k,srgb(h),r,m))
    S('top','b07a4a',.45); S('edge','8a5a33',.5); S('body','ece5d8',.55); S('front','e3dccd',.45); S('plinth','2b2d31',.7)
    S('pull','b9bec6',.25,1.); S('mat','3b3f46',.85); S('tag','ff7a3d',.5); S('tag2','3fb6c9',.5); S('tag3','f2c14e',.5)
def bench():
    box(.74,.04,.68,0,-.02,0,'top',bevel=.006,seg=3)                      # plateau bois
    box(.744,.006,.684,0,-.043,0,'edge',bevel=.002)                        # chant
    box(.5,.004,.4,-.02,.002,-.02,'mat',bevel=.002)                        # tapis caoutchouc sous la machine
    box(.68,H-.12,.6,0,-(H-.12)/2-.045,-.01,'body',bevel=.006)            # caisson
    for s in (-1,1): box(.012,H-.14,.56,s*.343,-(H-.12)/2-.045,-.01,'body',bevel=.003)   # joues
    box(.64,.075,.56,0,-H+.0375,-.03,'plinth',bevel=.004)                 # socle en retrait
    for x in (-.3,.3):
        for z in (-.27,.25): cyl(.02,.022,.012,x,-H+.006,z,'plinth',seg=12)  # vérins
    for i,(y,tg) in enumerate(((-.17,'tag'),(-.39,'tag2'),(-.61,'tag3'))):
        box(.62,.2,.016,0,y,.296,'front',bevel=.006,seg=2)                 # façade de tiroir
        box(.2,.016,.02,0,y+.055,.316,'pull',bevel=.006)                   # poignée barre
        for x in (-.1,.1): cyl(.007,.007,.02,x,y+.055,.305,'pull',seg=8,axis='z')
        box(.07,.03,.003,-.24,y+.055,.305,tg,bevel=.001)                    # étiquette couleur
        box(.05,.012,.002,-.24,y+.055,.307,'body')
    cyl(.025,.025,.05,.28,-.03,-.26,'plinth',seg=16)                       # passe-câble arrière
    box(.3,.08,.012,0,-.2,-.317,'plinth',bevel=.003)                       # bloc multiprise au dos
    for x in (-.09,0,.09): box(.03,.03,.004,x,-.2,-.324,'body')
def build():
    bench_mats(); PARTS.clear(); bench(); root,n=finish('d_bench','DECOR'); print('d_bench',n,'faces')
build()
