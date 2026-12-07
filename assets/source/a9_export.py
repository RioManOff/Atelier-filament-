# Export atelier_assets.glb (+ atelier_assets.js en base64 pour file://) : toutes les racines (empties) des collections d'assets.
# Le jeu lit chaque racine par son nom (prn_std, d_counter, shelf2, ...) via initGLB() : racines remises à l'origine.
import bpy, os, base64
ROOT=r"C:\Users\rioma\Desktop\mon jeu"
OUT=os.path.join(ROOT,'assets','atelier_assets.glb')
COLS=[c for c in bpy.data.collections if c.name in ('PRINTERS','DECOR','FURNITURE','PROPS')]
roots=[o for c in COLS for o in c.objects if o.type=='EMPTY' and o.parent is None]
saved={o:o.location.copy() for o in roots}
for o in bpy.data.objects: o.select_set(False)
for o in roots:
    o.location=(0,0,0); o.hide_set(False); o.select_set(True)
    for ch in o.children_recursive: ch.hide_set(False); ch.select_set(True)
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True,export_apply=True,export_yup=True,
    export_animations=False,export_texcoords=False,export_skins=False,export_morph=False,export_materials='EXPORT',export_image_format='JPEG',export_image_quality=85)
for o,l in saved.items(): o.location=l
js=os.path.join(ROOT,'atelier_assets.js')
with open(js,'w',encoding='ascii') as f: f.write('window.ATELIER_GLB="'+base64.b64encode(open(OUT,'rb').read()).decode()+'";'+chr(10))
print('GLB',round(os.path.getsize(OUT)/1e6,2),'Mo ; JS',round(os.path.getsize(js)/1e6,2),'Mo ;',len(roots),'racines :',sorted(o.name for o in roots))
