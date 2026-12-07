# Pipeline humains — export GLB par sexe (rig + corps + yeux + toutes les variantes de vêtements/cheveux/accessoires + clips).
# Échelle du jeu appliquée sur l'objet rig au moment de l'export seulement (la source reste à taille réelle).
import bpy, os
OUT=r"C:\Users\rioma\Desktop\mon jeu\assets\characters"
HEIGHT={'F':1.50,'M':1.55}   # personnages actuels du jeu : ~1,55 m cheveux compris
def export(sex):
    rig=bpy.data.objects['RIG_'+sex]; top=rig.data.bones['head'].tail_local.z
    saved=(rig.location.copy(),rig.scale.copy(),rig.animation_data.action,rig.data.pose_position)
    objs=[rig]+list(rig.children)
    vis={o:(o.hide_viewport,o.hide_render,o.hide_get()) for o in bpy.data.objects}
    for o in bpy.data.objects: o.select_set(False)
    for o in objs: o.hide_viewport=False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    rig.location=(0,0,0); s=HEIGHT[sex]/top; rig.scale=(s,s,s); rig.data.pose_position='POSE'
    # une piste NLA par clip de ce sexe -> une animation glTF nommée sans préfixe (le mode ACTIONS exportait aussi les clips de l'autre sexe)
    rig.animation_data.action=None; ad=rig.animation_data; tracks=[]
    for a in sorted((a for a in bpy.data.actions if a.name.startswith(sex+'_')),key=lambda a:a.name):
        t=ad.nla_tracks.new(); t.name=a.name[2:]; t.strips.new(t.name,int(a.frame_range[0]),a); tracks.append(t)
    path=os.path.join(OUT,f'human_{sex}.glb')
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,export_apply=False,export_yup=True,
        export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_frame_step=2,
        export_skins=True,export_def_bones=True,export_morph=True,export_morph_normal=False,export_morph_animation=False,
        export_image_format='JPEG',export_image_quality=int(globals().get('JPEG_Q',88)),export_anim_slide_to_zero=True,export_optimize_animation_size=True)
    for t in tracks: ad.nla_tracks.remove(t)
    rig.location,rig.scale,rig.animation_data.action,rig.data.pose_position=saved
    for o,(a,b,c) in vis.items(): o.hide_viewport=a; o.hide_render=b; o.hide_set(c)
    return path,round(os.path.getsize(path)/1e6,2),round(s,3)
for sx in globals().get('SEXES','MF'): print(export(sx))
# fichier JS (base64) chargé par <script> : marche aussi en file:// où fetch/XHR des .glb est bloqué
import base64
with open(os.path.join(OUT,'humans_glb.js'),'w',encoding='ascii') as f:
    f.write('window.HUMANS_GLB={'+','.join(f'{sx}:"'+base64.b64encode(open(os.path.join(OUT,f'human_{sx}.glb'),'rb').read()).decode()+'"' for sx in 'FM')+'};'+chr(10))
print('humans_glb.js',round(os.path.getsize(os.path.join(OUT,'humans_glb.js'))/1e6,2),'Mo')
