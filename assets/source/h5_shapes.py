# Pipeline humains — étape 5 : shape keys d'expression (clignement, sourire, bouche ouverte, froncement) + morphologie (corpulence)
import bpy, math
from mathutils import Vector, Matrix
def sm(x,a,b):
    t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
LM={'M':dict(mouth=Vector((0,-.150,1.504))),'F':dict(mouth=Vector((0,-.152,1.468)))}
def keys(sex,BLINK=globals().get('BLINK_DEG',38)):
    lp=bpy.data.objects['LP_'+sex]; rig=bpy.data.objects['RIG_'+sex]; me=lp.data
    if me.shape_keys:
        lp.shape_key_clear()
    lp.shape_key_add(name='Basis',from_mix=False)
    base=[v.co.copy() for v in me.vertices]
    E={sd:rig.data.bones['eye.'+sd].head_local.copy() for sd in 'LR'}
    def add(name,fn):
        k=lp.shape_key_add(name=name,from_mix=False)
        for i,c in enumerate(base):
            n=fn(c)
            if n is not None: k.data[i].co=n
        return k
    def blink(c):
        out=None
        for sd,e in E.items():
            r=c-e
            if abs(r.x)>0.026 or r.y>0.004 or r.length>0.03: continue
            if r.z>-0.001:                       # paupière supérieure : rotation vers le bas autour de l'axe X du globe
                w=(1-sm(r.z,0.010,0.019))*(1-sm(abs(r.x),0.016,0.024))
                ang=math.radians(BLINK)*w
            elif r.z>-0.012:                     # paupière inférieure : légère remontée
                w=(1-sm(-r.z,0.006,0.012))*(1-sm(abs(r.x),0.016,0.024)); ang=-math.radians(8)*w
            else: continue
            out=e+Matrix.Rotation(ang,3,"X")@r
        return out
    add('blink',blink)
    m=LM[sex]['mouth']
    def smile(c):
        best=None
        for k in (1,-1):
            corner=m+Vector((0.024*k,0.012,0.0)); d=(c-corner).length
            if d<0.035 and c.y<m.y+0.04:
                w=1-sm(d,0.004,0.035); off=Vector((0.003*k,0.003,0.0045))*w
                best=c+off
        return best
    add('smile',smile)
    def jaw(c):
        r=c-m
        if r.z>0.002 or r.y>0.07 or abs(r.x)>0.065 or r.z<-0.11: return None
        w=sm(-r.z,-0.002,0.006)*(1-sm(r.y,0.03,0.07))
        piv=m+Vector((0,0.075,0.02))
        return piv+Matrix.Rotation(math.radians(11)*w,3,'X')@(c-piv)
    add('mouth_open',jaw)
    def frown(c):
        out=None
        for sd,e in E.items():
            r=c-e
            if 0.006<r.z<0.03 and abs(r.x)<0.03 and r.y<0.01:
                w=(1-sm(abs(r.z-0.016),0.002,0.012))*(1-sm(abs(r.x),0.012,0.03))
                out=c+Vector((-0.002*(1 if e.x>0 else -1),0,-0.003))*w
        return out
    add('frown',frown)
    # corpulence : gonflement le long des normales, concentré sur ventre/hanches/cuisses/bras
    nrm=[v.normal.copy() for v in me.vertices]
    def heavy_fn(i):
        c=base[i]; z=c.z/1.7; belly=(1-sm(abs(z-0.6),0.0,0.18)); body=1-sm(z,0.82,0.86)
        amt=0.012*body+0.03*belly*(1 if c.y<0.02 else 0.4)
        if abs(c.x)>0.3 or z<0.06: amt*=0.4                      # mains / pieds peu affectés
        return c+nrm[i]*amt
    k=lp.shape_key_add(name='heavy',from_mix=False)
    for i in range(len(base)): k.data[i].co=heavy_fn(i)
    k=lp.shape_key_add(name='slim',from_mix=False)
    for i,c in enumerate(base):
        z=c.z/1.7; body=1-sm(z,0.82,0.86); k.data[i].co=c-nrm[i]*0.008*body*(0.3 if abs(c.x)>0.3 else 1)
    for kb in me.shape_keys.key_blocks[1:]: kb.value=0.0   # Blender crée les clés à 1 : tout à 0 (sinon cuisson/export déformés)
    return [kb.name for kb in me.shape_keys.key_blocks]
for s in globals().get('SEXES','MF'): print(s,keys(s))
