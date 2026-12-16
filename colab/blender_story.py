# -*- coding: utf-8 -*-
"""NOVA VIDEO AI: Blender CPU story renderer prototype.

Run:
  blender -b -t 4 --python colab/blender_story.py -- --project project.json --out /path/out

Project format:
{
  "judul": "Cerita Stickman",
  "fps": 30,
  "ukuran": [1280, 720],
  "adegan": [
    {"durasi": 4, "narasi": "Stickman berjalan di taman",
     "latar": "taman", "waktu": "siang", "aksi": "berjalan",
     "teks_judul": "Petualangan di taman"}
  ]
}

This is a procedural 3D animation prototype, not neural text-to-video.
It uses one reusable rigged stickman and scene-specific procedural sets.
"""
import bpy, sys, os, json, math, argparse, subprocess
from mathutils import Vector
# Blender may not add the executed script directory to sys.path.
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from emotion_aliases import normalize_emotion, emotion_facial_profile
from lip_sync import estimate_mouth_cues

def material(name, color, roughness=0.65, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    return m

def sphere(name, loc, scale, mat, segments=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=16, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def rod(name, a, b, radius, mat):
    a, b = Vector(a), Vector(b)
    d = b-a
    mid = (a+b)/2
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=d.length, location=mid)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new("Rounded", "BEVEL")
    bevel.width = radius*.65
    bevel.segments = 3
    ob.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return ob

def make_stickman(actor_id="main"):
    before=set(bpy.context.scene.objects)
    white = material("Stickman_Head_White", (.96,.95,.91), .42)
    dark = material("Stickman_Limbs_Dark", (.025,.035,.055), .5)
    eye = material("Stickman_Eyes", (.008,.012,.02), .22)
    blush = material("Stickman_Cheeks", (.95,.28,.34), .65)
    blue = material("Stickman_Torso_Blue", (.12,.35,.78), .5)
    # Origin at feet. Parts are parented to an armature via rigid vertex groups.
    bpy.ops.object.armature_add(enter_editmode=True, location=(0,0,0))
    rig = bpy.context.object
    rig.name = "NOVA_STICKMAN_RIG_"+str(actor_id)
    bones = rig.data.edit_bones
    root = bones[0]; root.name = "root"; root.head=(0,0,.12); root.tail=(0,0,.75)
    def bone(name, head, tail, parent):
        b=bones.new(name); b.head=head; b.tail=tail; b.parent=bones[parent]; return b
    bone("spine",(0,0,.75),(0,0,1.55),"root")
    bone("head",(0,0,1.55),(0,0,2.25),"spine")
    bone("arm.L",(-.32,0,1.42),(-.82,0,.95),"spine")
    bone("arm.R",(.32,0,1.42),(.82,0,.95),"spine")
    bone("leg.L",(-.17,0,.72),(-.22,0,.12),"root")
    bone("leg.R",(.17,0,.72),(.22,0,.12),"root")
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    rig.data.display_type = "OCTAHEDRAL"

    def attach(ob, bone_name):
        vg=ob.vertex_groups.new(name=bone_name)
        vg.add(list(range(len(ob.data.vertices))),1.0,'REPLACE')
        mod=ob.modifiers.new("Stickman_Rig","ARMATURE"); mod.object=rig
        ob.parent=rig
        ob.matrix_parent_inverse=rig.matrix_world.inverted()
        return ob
    attach(sphere("Head",(0,0,2.12),(.48,.43,.48),white),"head")
    attach(sphere("Eye_L",(-.17,-.405,2.2),(.055,.035,.085),eye),"head")
    attach(sphere("Eye_R",(.17,-.405,2.2),(.055,.035,.085),eye),"head")
    attach(sphere("Cheek_L",(-.30,-.37,2.0),(.075,.025,.04),blush),"head")
    attach(sphere("Cheek_R",(.30,-.37,2.0),(.075,.025,.04),blush),"head")
    attach(sphere("Brow_L",(-.17,-.414,2.34),(.105,.025,.025),dark),"head")
    attach(sphere("Brow_R",(.17,-.414,2.34),(.105,.025,.025),dark),"head")
    attach(sphere("Mouth",(0,-.418,1.94),(.105,.025,.035),eye),"head")
    attach(sphere("Torso",(0,0,1.15),(.29,.19,.48),blue),"spine")
    # Limb meshes are separate bone-weighted rods with rounded ends.
    attach(rod("Arm_L",(-.32,0,1.42),(-.82,0,.95),.075,dark),"arm.L")
    attach(rod("Arm_R",(.32,0,1.42),(.82,0,.95),.075,dark),"arm.R")
    attach(rod("Leg_L",(-.17,0,.72),(-.22,0,.12),.085,dark),"leg.L")
    attach(rod("Leg_R",(.17,0,.72),(.22,0,.12),.085,dark),"leg.R")
    parts=[o for o in bpy.context.scene.objects if o not in before]
    return rig, parts

def clear_stage():
    for ob in list(bpy.context.scene.objects):
        if ob.name not in ("NOVA_STICKMAN_RIG",) and not ob.name.startswith(("Head","Eye_","Cheek_","Mouth","Torso","Arm_","Leg_")):
            bpy.data.objects.remove(ob, do_unlink=True)

def make_stage(kind, time_of_day, idx):
    aliases = {
        "sekolah_luar": "sekolah", "halaman_sekolah": "taman",
        "meja_belajar": "ruang_belajar", "ruang_keluarga": "ruang_tamu",
        "komplek": "jalan", "kampung": "jalan", "luar": "padang",
        "dapur": "meja_makan"
    }
    kind = aliases.get(kind, kind)
    palettes = {
      "taman": ((.38,.68,.88),(.20,.48,.22)),
      "hutan": ((.24,.48,.68),(.12,.30,.12)),
      "pantai": ((.42,.72,.92),(.82,.68,.42)),
      "sekolah": ((.62,.76,.88),(.36,.42,.52)),
      "kelas": ((.72,.78,.82),(.38,.27,.18)),
      "kamar": ((.42,.48,.62),(.34,.24,.18)),
      "rumah": ((.62,.58,.50),(.38,.28,.20)),
      "kota": ((.48,.62,.76),(.32,.34,.38)),
      "studio": ((.24,.28,.34),(.18,.20,.24)),
      "ruang_belajar": ((.72,.68,.55),(.34,.23,.14)),
      "ruang_tamu": ((.58,.72,.82),(.30,.24,.20)),
      "jalan": ((.58,.72,.86),(.30,.32,.30)),
      "kantin": ((.78,.72,.58),(.42,.30,.20)),
      "lapangan": ((.52,.76,.48),(.16,.42,.18)),
      "rumah_depan": ((.60,.78,.90),(.30,.48,.28)),
      "meja_makan": ((.76,.72,.60),(.38,.27,.18)),
      "padang": ((.56,.78,.64),(.22,.48,.20)),
      "polos": ((.86,.84,.78),(.70,.68,.62))}
    sky, floorc = palettes.get(kind, palettes["studio"])
    if time_of_day == "malam": sky=tuple(c*.25 for c in sky)
    floor_mat=material("StageFloor_"+str(idx),floorc)
    wall_mat=material("StageBackdrop_"+str(idx),sky)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0,0,-.06))
    bpy.context.object.name="Ground_"+str(idx); bpy.context.object.data.materials.append(floor_mat)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0,7,8), rotation=(math.pi/2,0,0))
    bpy.context.object.name="SkyBackdrop_"+str(idx); bpy.context.object.data.materials.append(wall_mat)
    # Distinctive props make each setting legible.
    if kind in ("taman","hutan"):
        tree=material("TreeTrunk_"+str(idx),(.25,.12,.055))
        leaves=material("TreeLeaves_"+str(idx),(.10,.34,.12))
        for x in (-5,5):
            rod("Tree_"+str(idx),(x,1,0),(x,1,2.4),.22,tree)
            sphere("Canopy_"+str(idx),(x,1,3.0),(1.25,1.0,1.25),leaves)
    elif kind == "pantai":
        sea=material("Sea_"+str(idx),(.06,.42,.68),.35)
        bpy.ops.mesh.primitive_plane_add(size=16, location=(0,5,.02))
        bpy.context.object.name="SeaPlane_"+str(idx); bpy.context.object.data.materials.append(sea)
    elif kind in ("kelas","sekolah"):
        desk=material("Desk_"+str(idx),(.42,.24,.10))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(2,0,.55))
        ob=bpy.context.object; ob.name="Desk_"+str(idx); ob.dimensions=(2.2,1.0,1.1); ob.data.materials.append(desk)
        board=material("Board_"+str(idx),(.035,.18,.12))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0,3,2.3))
        ob=bpy.context.object; ob.name="Board_"+str(idx); ob.dimensions=(4,.15,2.0); ob.data.materials.append(board)
    elif kind in ("kamar","rumah"):
        wood=material("Furniture_"+str(idx),(.38,.22,.12))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(2,0,.45))
        ob=bpy.context.object; ob.name="Furniture_"+str(idx); ob.dimensions=(2.0,1.0,.9); ob.data.materials.append(wood)
    elif kind == "kota":
        building=material("Building_"+str(idx),(.30,.36,.46))
        for x in (-5,4):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x,2,2))
            ob=bpy.context.object; ob.name="Building_"+str(idx); ob.dimensions=(2,2,4); ob.data.materials.append(building)

def make_story_props(scene_spec, idx, actor_rigs=None):
    """Create simple 3D props from source-format benda[] entries."""
    props = scene_spec.get("benda", [])
    if not isinstance(props, list):
        return
    for j, item in enumerate(props):
        if not isinstance(item, dict):
            continue
        kind = str(item.get("jenis", "benda")).lower()
        x = float(item.get("x", 0)) / 300.0
        y = float(item.get("y", 0)) / 300.0
        scale = max(.08, min(2.5, float(item.get("skala", 1)) * .35))
        color = item.get("warna", [0.9, 0.65, 0.2])
        if isinstance(color, str):
            color = {"merah":(.8,.08,.08), "biru":(.08,.25,.8),
                     "hijau":(.08,.55,.18), "kuning":(.95,.7,.08)}.get(color, (.8,.55,.2))
        else:
            color = tuple(max(0,min(1,float(c)/255.0)) for c in color[:3])
        mat = material("StoryProp_"+str(idx)+"_"+str(j), color)
        if kind in ("bola", "bintang", "hati", "bunga"):
            ob=sphere("StoryProp_"+kind+"_"+str(idx)+"_"+str(j),(x,-.25,1.0+y),(scale,scale,scale),mat)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x,-.25,1.0+y))
            ob=bpy.context.object; ob.name="StoryProp_"+kind+"_"+str(idx)+"_"+str(j)
            ob.dimensions=(scale*1.4,scale*.35,scale*1.8); ob.data.materials.append(mat)
        # Source layer ordering: foreground props sit closer to the camera.
        layer = str(item.get("lapis", "belakang") or "belakang").lower()
        if layer in ("depan", "foreground", "atas"):
            ob.location.y -= 0.42
        elif layer in ("belakang", "background"):
            ob.location.y += 0.18
        # Source-format ikut attaches the prop to the named actor's head bone.
        follow_id = item.get("ikut")
        if follow_id and isinstance(actor_rigs, dict):
            entry = actor_rigs.get(str(follow_id))
            rig = entry.get("rig") if isinstance(entry, dict) else None
            if rig is not None:
                world_matrix = ob.matrix_world.copy()
                ob.parent = rig
                ob.parent_type = "BONE"
                ob.parent_bone = "head"
                ob.matrix_world = world_matrix
            else:
                print("[NOVA_PROP_FOLLOW_ACTOR_NOT_FOUND]", str(follow_id), ob.name)


def animate_story_props(scene_spec, scene_start, scene_end, fps, idx):
    """Apply source-format benda timing and simple motion to generated props."""
    props = scene_spec.get("benda", [])
    if not isinstance(props, list):
        return
    for j, item in enumerate(props):
        if not isinstance(item, dict):
            continue
        kind = str(item.get("jenis", "benda")).lower()
        name = "StoryProp_" + kind + "_" + str(idx) + "_" + str(j)
        ob = bpy.data.objects.get(name)
        if ob is None:
            name = "StoryProp_" + str(idx) + "_" + str(j)
            ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        begin = scene_start + max(0, int(round(float(item.get("t", 0) or 0) * fps)))
        raw_end = item.get("sampai")
        finish = min(scene_end, scene_start + int(round(float(raw_end) * fps))) if raw_end is not None else scene_end
        begin = min(scene_end, begin)
        if finish <= begin:
            ob.hide_render = True
            ob.keyframe_insert("hide_render", frame=scene_start)
            continue
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=scene_start)
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=max(scene_start, begin - 1))
        ob.hide_render = False
        ob.keyframe_insert("hide_render", frame=begin)
        ob.hide_render = False
        ob.keyframe_insert("hide_render", frame=finish)
        if finish < scene_end:
            ob.hide_render = True
            ob.keyframe_insert("hide_render", frame=finish + 1)
        base = ob.location.copy()
        dx = float(item.get("dx", 0) or 0) / 300.0
        dy = float(item.get("dy", 0) or 0) / 300.0
        ob.location = base
        ob.keyframe_insert("location", frame=begin)
        if dx or dy:
            ob.location = (base.x + dx, base.y, base.z + dy)
            ob.keyframe_insert("location", frame=finish)
        if item.get("melayang"):
            mid = (begin + finish) // 2
            ob.location = (base.x + dx * 0.5, base.y, base.z + dy * 0.5 + 0.22)
            ob.keyframe_insert("location", frame=mid)
            ob.location = (base.x + dx, base.y, base.z + dy)
            ob.keyframe_insert("location", frame=finish)


def make_speech_balloons(scene_spec, actors, scene_start, scene_end, fps, idx, timeline=None, scene_offset=0.0):
    """Render simple readable dialogue balloons using source balon[] entries."""
    balloons = scene_spec.get("balon", [])
    if not isinstance(balloons, list):
        return
    shot_duration = max(0.0, (scene_end - scene_start) / float(fps))
    for j, item in enumerate(balloons):
        if not isinstance(item, dict) or not str(item.get("teks", "")).strip():
            continue
        speaker = str(item.get("oleh", ""))
        actor = actors.get(speaker)
        rig = actor.get("rig") if actor else None
        x = float(rig.location.x) if rig else 0.0
        z = float(rig.location.z) if rig else 0.0
        phrase = str(item.get("kata", "") or "")
        measured = next((entry for entry in (timeline or [])
                         if entry.get("scene_index") == idx
                         and entry.get("kind") == "balloon"
                         and entry.get("balloon_index") == j), None)
        if measured:
            at = max(0.0, float(measured.get("start", 0.0)) - scene_offset)
            duration = max(0.25, float(measured.get("end", at) - measured.get("start", 0.0)) + 0.35)
            begin = min(scene_end, scene_start + int(round(at * fps)))
            finish = min(scene_end, begin + int(round(duration * fps)))
        else:
            if item.get("t") is not None:
                at = max(0.0, float(item.get("t", 0) or 0))
            else:
                at = keyword_time_seconds(scene_spec.get("narasi", ""), phrase, shot_duration) if phrase else 0.0
            if at is None:
                at = 0.0
            begin = min(scene_end, scene_start + int(round(at * fps)))
            until = item.get("sampai")
            if until is not None:
                finish = min(scene_end, scene_start + int(round(float(until) * fps)))
            else:
                duration = max(0.25, float(item.get("durasi", 3.0) or 3.0))
                finish = min(scene_end, begin + int(round(duration * fps)))
        if finish <= begin:
            continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=(x, -0.65, z + 3.8))
        bubble = bpy.context.object
        bubble.name = "NOVA_Balloon_"+str(idx)+"_"+str(j)
        bubble.scale = (1.05, .08, .38)
        bubble.data.materials.append(material("NOVA_BalloonWhite_"+str(idx)+"_"+str(j), (1.0,.98,.88)))
        bpy.ops.object.text_add(location=(x, -0.82, z+3.72), rotation=(math.pi/2,0,0))
        label = bpy.context.object
        label.name = "NOVA_BalloonText_"+str(idx)+"_"+str(j)
        label.data.body = str(item.get("teks", ""))[:100]
        label.data.size = max(.12, min(.24, float(item.get("ukuran", 28))/150.0))
        label.data.align_x = "CENTER"
        label.data.materials.append(material("NOVA_BalloonInk_"+str(idx)+"_"+str(j), (.025,.025,.035)))
        # Keep the balloon above its speaker while the character moves.
        if rig is not None:
            for ob in (bubble, label):
                world_matrix = ob.matrix_world.copy()
                ob.parent = rig
                ob.parent_type = "BONE"
                ob.parent_bone = "head"
                ob.matrix_world = world_matrix
        for ob in (bubble, label):
            ob.hide_render = True
            ob.keyframe_insert("hide_render", frame=1)
            ob.hide_render = False
            ob.keyframe_insert("hide_render", frame=begin)
            ob.hide_render = False
            ob.keyframe_insert("hide_render", frame=finish)
            ob.hide_render = True
            ob.keyframe_insert("hide_render", frame=finish+1)


def make_timed_text(scene_spec, scene_start, scene_end, fps, idx):
    """Render timed on-screen captions from source-format teks[] entries."""
    entries = scene_spec.get("teks", [])
    if not isinstance(entries, list): return
    shot_duration = max(0.0, (scene_end-scene_start)/float(fps))
    positions = {"atas":(-4.4,3.9), "tengah":(-4.4,1.8), "bawah":(-4.4,-0.2), "kiri":(-5.4,1.8), "kanan":(1.4,1.8)}
    colors = {"putih":(1,1,1), "hitam":(.015,.015,.02), "merah":(.85,.06,.06), "biru":(.05,.2,.9), "kuning":(1,.75,.04), "hijau":(.05,.65,.18)}
    for j, item in enumerate(entries):
        if not isinstance(item, dict) or not str(item.get("isi", "")).strip(): continue
        at = max(0.0, float(item.get("t", 0) or 0))
        begin = min(scene_end, scene_start + int(round(at*fps)))
        until = item.get("sampai")
        finish_sec = float(until) if until is not None else min(shot_duration, at+3.0)
        finish = min(scene_end, scene_start + int(round(finish_sec*fps)))
        if finish <= begin: continue
        x,z = positions.get(str(item.get("posisi", "atas")).lower(), positions["atas"])
        raw = item.get("warna", "putih")
        if isinstance(raw, str): color = colors.get(raw.lower(), (1,1,1))
        elif isinstance(raw, (list,tuple)) and len(raw)>=3: color=tuple(max(0,min(1,float(c)/255.0)) for c in raw[:3])
        else: color=(1,1,1)
        bpy.ops.object.text_add(location=(x,-1.05,z), rotation=(math.pi/2,0,0))
        label=bpy.context.object; label.name="NOVA_TimedText_"+str(idx)+"_"+str(j)
        label.data.body=str(item.get("isi", ""))[:120]
        label.data.size=max(.12,min(.65,float(item.get("ukuran",32))/100.0))
        label.data.align_x="CENTER"
        label.data.materials.append(material("NOVA_TimedTextMat_"+str(idx)+"_"+str(j),color))
        label.rotation_euler.rotate_axis("Y", math.radians(float(item.get("sudut",0) or 0)))
        label.hide_render=True; label.keyframe_insert("hide_render",frame=1)
        label.hide_render=False; label.keyframe_insert("hide_render",frame=begin)
        label.hide_render=False; label.keyframe_insert("hide_render",frame=finish)
        label.hide_render=True; label.keyframe_insert("hide_render",frame=min(scene_end+1,finish+1))



def make_actor_comic_effects(actor, rig, scene_start, scene_end, idx):
    """Add simple comic glyphs above an actor for source ZIP efek/benda icon names."""
    raw = actor.get("efek", actor.get("benda", []))
    if isinstance(raw, str):
        effects = [raw]
    elif isinstance(raw, list):
        effects = [str(v.get("jenis", "")) if isinstance(v, dict) else str(v) for v in raw]
    else:
        effects = []
    glyphs = {
        "tanda_seru": "!", "tanya": "?", "hati": "♥", "bintang": "★",
        "kilau": "✦", "zzz": "Zzz", "bohlam": "💡", "not": "♪",
        "keringat": "💧", "centang": "✓", "silang": "✕", "koin": "$",
        "debu": "…", "gerak": "〰", "awan_pikir": "☁", "awan": "☁"
    }
    colors = {
        "tanda_seru": (.95,.12,.08), "tanya": (.12,.32,.95),
        "hati": (.95,.12,.32), "bintang": (1,.72,.08),
        "kilau": (1,.78,.12), "zzz": (.25,.38,.85),
        "bohlam": (1,.72,.08), "not": (.25,.35,.9),
        "keringat": (.15,.55,.95), "centang": (.1,.65,.25),
        "silang": (.85,.12,.12), "koin": (.95,.68,.08),
        "debu": (.5,.48,.42), "gerak": (.2,.45,.85),
        "awan_pikir": (.55,.58,.65), "awan": (.55,.58,.65)
    }
    for j, kind in enumerate(effects):
        kind = kind.lower().strip()
        if kind not in glyphs:
            continue
        bpy.ops.object.text_add(location=(rig.location.x + (j-(len(effects)-1)/2)*.42, -0.82, rig.location.z+2.35), rotation=(math.pi/2,0,0))
        ob = bpy.context.object
        ob.name = "NOVA_ComicEffect_"+str(idx)+"_"+str(actor.get("id","actor"))+"_"+str(j)
        ob.data.body = glyphs[kind]
        ob.data.size = .62
        ob.data.align_x = "CENTER"
        ob.data.materials.append(material("NOVA_ComicEffectMat_"+str(idx)+"_"+str(j), colors[kind]))
        ob.hide_render = True; ob.keyframe_insert("hide_render", frame=1)
        ob.hide_render = False; ob.keyframe_insert("hide_render", frame=scene_start)
        ob.hide_render = False; ob.keyframe_insert("hide_render", frame=scene_end)
        ob.hide_render = True; ob.keyframe_insert("hide_render", frame=scene_end+1)


def make_actor_accessories(actor, rig, scene_start, scene_end, idx):
    """Create simple stickman backpack and handheld prop from ZIP actor fields."""
    made = []
    if actor.get("ransel"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=rig.location)
        bag = bpy.context.object
        bag.name = "NOVA_Backpack_"+str(idx)+"_"+str(actor.get("id","actor"))
        bag.dimensions = (.52,.24,.62)
        bag.location = rig.location + Vector((-.02,.23,1.18))
        bag.data.materials.append(material("NOVA_BackpackMat_"+str(idx),(.12,.28,.68)))
        bag.parent = rig
        bag.matrix_parent_inverse = rig.matrix_world.inverted()
        bag.parent_type = "BONE"
        bag.parent_bone = "spine"
        made.append(bag)
    carried = actor.get("bawa")
    if isinstance(carried, str) and carried.strip():
        name = carried.strip().lower()
        bpy.ops.mesh.primitive_cube_add(size=1, location=rig.location)
        prop = bpy.context.object
        prop.name = "NOVA_Carry_"+name+"_"+str(idx)
        prop.dimensions = (.22,.16,.34) if name in ("hp","pensil","stik") else (.32,.20,.32)
        prop.location = rig.location + Vector((.62,-.12,1.15))
        prop.data.materials.append(material("NOVA_CarryMat_"+str(idx),(.92,.62,.12)))
        prop.parent = rig
        prop.matrix_parent_inverse = rig.matrix_world.inverted()
        prop.parent_type = "BONE"
        prop.parent_bone = "arm.R"
        made.append(prop)
    for ob in made:
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=1)
        ob.hide_render = False
        ob.keyframe_insert("hide_render", frame=scene_start)
        ob.hide_render = False
        ob.keyframe_insert("hide_render", frame=scene_end)
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=scene_end+1)
    return made


def animate_actor(rig, action, start, end, fps, expression='netral'):
    pb=rig.pose.bones
    channels=('spine','arm.L','arm.R','leg.L','leg.R','head')
    for name in channels:
        pb[name].rotation_mode='XYZ'
        pb[name].rotation_euler=(0,0,0)
        pb[name].keyframe_insert('rotation_euler',frame=start)
    mid=(start+end)//2
    if action in ('melambai','menyapa','lambai'):
        arm=pb['arm.R']
        for frame,angle in ((start,-.9),(mid,.65),(end,-.9)):
            arm.rotation_euler[1]=angle
            arm.keyframe_insert('rotation_euler',frame=frame)
    elif action in ('berjalan','lari','berlari','menari','melompat'):
        # Keep locomotion styles visually distinct instead of mapping every
        # movement to the same alternating walk cycle.
        profiles = {
            'berjalan': (2.2, .48, .34),
            'lari': (3.8, .82, .62),
            'berlari': (3.8, .82, .62),
            'menari': (1.7, .38, .72),
            'melompat': (1.6, .22, .18),
        }
        speed, leg_amp, arm_amp = profiles.get(action, profiles['berjalan'])
        step = max(1, int(round(fps / (speed * 4))))
        frames = list(range(start, end + 1, step))
        if not frames or frames[-1] != end:
            frames.append(end)
        for frame in frames:
            phase = (frame - start) / float(fps) * speed * math.tau
            swing = math.sin(phase)
            if action == 'melompat':
                # A repeated hop: legs tuck together and arms lift at take-off.
                hop = max(0.0, math.sin(phase))
                pb['leg.L'].rotation_euler[1] = .18 + hop * .42
                pb['leg.R'].rotation_euler[1] = -.18 - hop * .42
                pb['arm.L'].rotation_euler[1] = -.25 - hop * .58
                pb['arm.R'].rotation_euler[1] = .25 + hop * .58
                pb['spine'].rotation_euler[1] = -hop * .10
            elif action == 'menari':
                # Dance uses a slower sway and asymmetrical arm accents.
                pb['leg.L'].rotation_euler[1] = swing * leg_amp
                pb['leg.R'].rotation_euler[1] = -swing * leg_amp
                pb['arm.L'].rotation_euler[1] = math.sin(phase + math.pi / 2) * arm_amp
                pb['arm.R'].rotation_euler[1] = math.sin(phase - math.pi / 2) * arm_amp
                pb['spine'].rotation_euler[1] = math.sin(phase * .5) * .12
            else:
                pb['leg.L'].rotation_euler[1] = swing * leg_amp
                pb['leg.R'].rotation_euler[1] = -swing * leg_amp
                pb['arm.L'].rotation_euler[1] = -swing * arm_amp
                pb['arm.R'].rotation_euler[1] = swing * arm_amp
            for name in ('leg.L', 'leg.R', 'arm.L', 'arm.R', 'spine'):
                pb[name].keyframe_insert('rotation_euler', frame=frame)
    else:
        poses={
            'kaget': ((.9,-.9),(0,0),0), 'terkejut': ((.9,-.9),(0,0),0),
            'tunjuk': ((-.15,-1.15),(0,0),0), 'tunjuk_kiri': ((-.15,1.15),(0,0),0),
            'tunjuk_atas': ((-.95,-.25),(0,0),0), 'jempol': ((-.2,-.75),(0,0),0),
            'sorak': ((-.9,.9),(0,0),0), 'angkat_tangan': ((-.85,.85),(0,0),0),
            'pinggang': ((.25,-.25),(0,0),0), 'silang': ((1.15,-1.15),(0,0),0),
            'ide': ((-.45,.15),(0,0),0), 'mikir': ((-.45,.15),(0,0),0),
            'hormat': ((-.9,0),(0,0),0), 'membungkuk': ((.15,-.15),(0,0),.45),
            'duduk': ((.15,-.15),(-1.0,-1.0),0), 'tidur': ((.3,.3),(-1.2,-1.2),-.9),
            'peregangan': ((-1.1,1.1),(0,0),-.1), 'garuk': ((-.75,0),(0,0),0),
            'tepuk': ((-.7,.7),(0,0),0), 'diam': ((0,0),(0,0),0),
            'santai': ((.15,-.15),(0,0),-.08), 'duduk_santai': ((.15,-.15),(-1,-1),0),
            'duduk_hp': ((-.25,.2),(-1,-1),0), 'duduk_nulis': ((-.75,.15),(-1,-1),.05),
            'duduk_game': ((-.35,.35),(-1,-1),0), 'duduk_sorak': ((-.9,.9),(-1,-1),0),
            'tidur_kanan': ((.3,.3),(-1.2,-1.2),.9), 'berjinjit': ((-.2,.2),(.25,-.25),0),
            'angkat_bahu': ((-.25,.25),(0,0),.05), 'dagu': ((-.45,.1),(0,0),0),
            'menguap': ((-.2,.2),(0,0),-.12), 'pegang_dada': ((-.35,.35),(0,0),0),
            'memeluk': ((1.0,-1.0),(0,0),0), 'bersandar': ((.1,-.1),(0,0),.25),
            'kepal': ((.65,-.65),(0,0),0), 'menyerahkan': ((-.5,-.5),(0,0),0),
            'hormat_bendera': ((-.9,0),(0,0),0), 'pegang_hp': ((-.4,.1),(0,0),0),
            'pegang_buku': ((-.5,-.3),(0,0),0), 'menulis': ((-.7,.1),(0,0),.08)
        }
        arms,legs,torso=poses.get(action,poses['diam'])
        for name,angle in (('arm.L',arms[0]),('arm.R',arms[1]),('leg.L',legs[0]),('leg.R',legs[1])):
            pb[name].rotation_euler[1]=angle
            pb[name].keyframe_insert('rotation_euler',frame=start)
            pb[name].keyframe_insert('rotation_euler',frame=end)
        pb['spine'].rotation_euler[1]=torso
        pb['spine'].keyframe_insert('rotation_euler',frame=start)
        pb['spine'].keyframe_insert('rotation_euler',frame=end)
    # Facial emotion is layered independently; it must not overwrite action/locomotion arms.
    emotion = normalize_emotion(expression)
    head_rotation, brow_offsets, mouth_scale, mouth_rotation_y = emotion_facial_profile(emotion)
    head = pb['head']
    head.rotation_euler = head_rotation
    head.keyframe_insert('rotation_euler', frame=start)
    head.keyframe_insert('rotation_euler', frame=end)

    brows = [ob for ob in rig.children if ob.name.startswith('Brow_')]
    for brow, dz in zip(brows, brow_offsets):
        if '_nova_base_z' not in brow:
            brow['_nova_base_z'] = float(brow.location.z)
        brow.location.z = float(brow.get('_nova_base_z', brow.location.z)) + dz
        brow.keyframe_insert('location', frame=start)
        brow.keyframe_insert('location', frame=end)

    mouth = next((ob for ob in rig.children if ob.name.startswith('Mouth')), None)
    if mouth:
        mouth.scale = mouth_scale
        mouth.rotation_euler = (0, mouth_rotation_y, 0)
        mouth.keyframe_insert('scale', frame=start)
        mouth.keyframe_insert('scale', frame=end)
        mouth.keyframe_insert('rotation_euler', frame=start)
        mouth.keyframe_insert('rotation_euler', frame=end)


def animate_eye_blinks(rig, scene_start, scene_end, fps):
    """Create occasional deterministic blinks without external assets or randomness."""
    eyes = [ob for ob in rig.children if ob.name.startswith("Eye_")]
    if len(eyes) != 2 or scene_end <= scene_start:
        return
    # Keep blinks sparse and slightly irregular, with a short closed interval.
    frame = scene_start + max(1, int(round(2.7 * fps)))
    index = 0
    while frame < scene_end:
        close_frame = frame
        open_frame = min(scene_end, frame + max(1, int(round(0.11 * fps))))
        for eye in eyes:
            base = eye.scale.copy()
            eye.scale = base
            eye.keyframe_insert("scale", frame=max(scene_start, close_frame - 1))
            eye.scale.z = max(0.008, base.z * 0.12)
            eye.keyframe_insert("scale", frame=close_frame)
            eye.keyframe_insert("scale", frame=open_frame)
            eye.scale = base
            eye.keyframe_insert("scale", frame=min(scene_end, open_frame + 1))
        index += 1
        frame += max(1, int(round((2.7 + (index % 3) * 0.65) * fps)))


def animate_speech_expression(rig, intervals, scene_start, scene_end, fps, emotion="netral"):
    """Add subtle eyebrow emphasis while the character is speaking."""
    if not intervals:
        return
    brows = [ob for ob in rig.children if ob.name.startswith("Brow_")]
    if len(brows) != 2:
        return
    offsets = {
        "senang": (0.035, 0.035), "gembira": (0.035, 0.035),
        "sedih": (-0.035, -0.035), "marah": (-0.025, -0.025),
        "takut": (0.055, 0.055), "terkejut": (0.075, 0.075),
        "kaget": (0.075, 0.075), "bingung": (0.055, -0.025),
        "netral": (0.0, 0.0)
    }
    delta = offsets.get(str(emotion or "netral").lower(), (0.0, 0.0))
    for brow, dz in zip(brows, delta):
        base = brow.location.copy()
        for speech_start, speech_end in intervals:
            begin = max(scene_start, scene_start + int(round(speech_start * fps)))
            finish = min(scene_end, scene_start + int(round(speech_end * fps)))
            if finish <= begin:
                continue
            brow.location = base
            brow.keyframe_insert("location", frame=max(scene_start, begin - 1))
            brow.location.z = base.z + dz
            brow.keyframe_insert("location", frame=begin)
            brow.keyframe_insert("location", frame=finish)
            brow.location = base
            brow.keyframe_insert("location", frame=min(scene_end, finish + 1))


def animate_speech_mouth(rig, intervals, scene_start, scene_end, fps):
    """Animate approximate Indonesian vowel mouth shapes from timed dialogue text."""
    mouth = next((ob for ob in rig.children if ob.name.startswith("Mouth")), None)
    if mouth is None or not intervals:
        return
    scene = bpy.context.scene
    original_frame = scene.frame_current

    def emotion_scale_at(frame):
        # Evaluate existing emotion keyframes before adding the speech overlay.
        scene.frame_set(max(scene_start, min(scene_end, int(frame))))
        return mouth.scale.copy()

    shape_factors = {
        "A": (1.0, 2.6), "I": (0.78, 1.45),
        "O": (1.25, 2.0), "U": (1.10, 1.65),
        # Bilabial consonants (M/B/P): lips meet briefly.
        "CLOSED": (0.35, 0.12),
    }
    for interval in intervals:
        if isinstance(interval, dict):
            speech_start = float(interval.get("start", 0.0))
            speech_end = float(interval.get("end", 0.0))
            spoken_text = interval.get("text", "")
        else:
            speech_start, speech_end = interval
            spoken_text = ""
        begin = max(scene_start, scene_start + int(round(speech_start * fps)))
        finish = min(scene_end, scene_start + int(round(speech_end * fps)))
        if finish <= begin:
            continue
        lead = max(scene_start, begin - 1)
        mouth.scale = emotion_scale_at(lead)
        mouth.keyframe_insert("scale", frame=lead)
        cues = interval.get("mouth_cues") or estimate_mouth_cues(spoken_text)
        if not cues:
            cues = [{"at": 0.5, "shape": "A"}]
        span = finish - begin
        for index, cue in enumerate(cues):
            cue_start = min(finish - 1, begin + int(round(cue["at"] * span)))
            next_at = cues[index + 1]["at"] if index + 1 < len(cues) else 1.0
            cue_end = min(finish, max(cue_start + 1,
                            begin + int(round(next_at * span * 0.82))))
            base = emotion_scale_at(cue_start)
            width, height = shape_factors.get(cue["shape"], shape_factors["A"])
            mouth.scale = (base.x * width, base.y, base.z * height)
            mouth.keyframe_insert("scale", frame=cue_start)
            closed = emotion_scale_at(cue_end)
            mouth.scale = closed
            mouth.keyframe_insert("scale", frame=cue_end)
        mouth.scale = emotion_scale_at(finish)
        mouth.keyframe_insert("scale", frame=finish)
    scene.frame_set(original_frame)


def scene_actor_specs(scene_spec):
    """Read every character instance in the source project's scene.tokoh list."""
    cast = scene_spec.get("tokoh", [])
    return [item for item in cast if isinstance(item, dict)] if isinstance(cast, list) else []

def scene_action(scene_spec, actor):
    """Translate source pose/action vocabulary into procedural rig actions."""
    candidates = [actor.get("pose", "")] if isinstance(actor, dict) else []
    candidates.extend([scene_spec.get("aksi", ""), scene_spec.get("narasi", "")])
    text = " ".join(str(x).lower() for x in candidates)
    aliases = {
        "melambai": ("lambai", "melambai", "menyapa"),
        "berjalan": ("jalan", "berjalan"),
        "lari": ("lari", "berlari"),
        "menari": ("menari", "joget"),
        "melompat": ("lompat", "melompat"),
        "kaget": ("kaget", "terkejut"),
        "tunjuk_kiri": ("tunjuk_kiri",), "tunjuk_atas": ("tunjuk_atas",),
        "tunjuk": ("tunjuk",), "jempol": ("jempol",), "sorak": ("sorak",),
        "angkat_tangan": ("angkat_tangan",), "pinggang": ("pinggang",),
        "silang": ("silang",), "ide": ("ide",), "mikir": ("mikir",),
        "hormat": ("hormat",), "membungkuk": ("membungkuk",),
        "duduk": ("duduk",), "tidur": ("tidur",), "peregangan": ("peregangan",),
        "garuk": ("garuk",), "tepuk": ("tepuk",),
        "santai": ("santai",), "duduk_santai": ("duduk_santai",),
        "duduk_hp": ("duduk_hp",), "duduk_nulis": ("duduk_nulis",),
        "duduk_game": ("duduk_game",), "duduk_sorak": ("duduk_sorak",),
        "tidur_kanan": ("tidur_kanan",), "berjinjit": ("berjinjit",),
        "angkat_bahu": ("angkat_bahu",), "dagu": ("dagu",), "menguap": ("menguap",),
        "pegang_dada": ("pegang_dada",), "memeluk": ("memeluk",), "bersandar": ("bersandar",),
        "kepal": ("kepal",), "menyerahkan": ("menyerahkan",), "hormat_bendera": ("hormat_bendera",),
        "pegang_hp": ("pegang_hp",), "pegang_buku": ("pegang_buku",), "menulis": ("menulis",)
    }
    for action, words in aliases.items():
        if any(word in text for word in words):
            return action
    return "diam"

def keyword_time_seconds(narration, phrase, duration, occurrence=1):
    """Estimate a spoken phrase position from narration text and shot duration.

    This is a proportional timing fallback, not phoneme-level speech alignment.
    """
    import re
    words = re.findall(r"\w+", str(narration).lower(), flags=re.UNICODE)
    target = re.findall(r"\w+", str(phrase).lower(), flags=re.UNICODE)
    if not words or not target:
        return None
    matches = []
    width = len(target)
    for index in range(0, len(words) - width + 1):
        if words[index:index + width] == target:
            matches.append(index)
    pick = max(1, int(occurrence or 1)) - 1
    if pick >= len(matches):
        return None
    midpoint = matches[pick] + (width / 2.0)
    return max(0.0, min(float(duration), (midpoint / len(words)) * float(duration)))


def animate_actor_sequence(rig, actor, scene_spec, scene_start, scene_end, fps):
    """Animate actor.aksi[] events; 'kata' uses estimated narration timing."""
    base_pose = scene_action(scene_spec, actor)
    base_expression = actor.get("ekspresi", actor.get("emosi", scene_spec.get("emosi", "netral")))
    events = actor.get("aksi", [])
    if not isinstance(events, list):
        events = []
    scheduled = []
    cursor_seconds = 0.0
    for order, item in enumerate(events):
        if not isinstance(item, dict):
            continue
        if "t" in item:
            at = max(0.0, float(item.get("t", 0)))
        elif "kata" in item:
            shot_duration = max(0.0, (scene_end - scene_start) / float(fps))
            estimated = keyword_time_seconds(
                scene_spec.get("narasi", ""), item.get("kata", ""),
                shot_duration, item.get("urutan", 1)
            )
            if estimated is None:
                print("[NOVA_KEYWORD_NOT_FOUND]", actor.get("id", "main"), item.get("kata"))
                continue
            at = max(0.0, min(shot_duration, estimated + float(item.get("geser", 0) or 0)))
        else:
            at = cursor_seconds
        duration = max(0.0, float(item.get("durasi", item.get("dur", 0)) or 0))
        scheduled.append((at, order, item, duration))
        cursor_seconds = at + duration
    scheduled.sort(key=lambda row: (row[0], row[1]))

    current_pose = actor.get("pose", base_pose)
    current_expression = base_expression
    current_x = float(actor.get("x", 0)) / 300.0
    current_z = float(actor.get("y", 0)) / 300.0
    # Source actor entrance/exit: slide from a screen edge without changing rig design.
    entrance = str(actor.get("masuk", "") or "").lower()
    entrance_offsets = {"kiri": -7.0, "kanan": 7.0, "atas": 4.5, "bawah": -3.0,
                        "left": -7.0, "right": 7.0, "top": 4.5, "bottom": -3.0}
    if entrance in entrance_offsets:
        rig.location = (current_x + entrance_offsets[entrance], 0, current_z)
        rig.keyframe_insert("location", frame=scene_start)
        rig.location = (current_x, 0, current_z)
        rig.keyframe_insert("location", frame=min(scene_end, scene_start + max(1, int(0.45 * fps))))
    events_with_frames = []
    for at, order, item, duration in scheduled:
        frame = min(scene_end, scene_start + int(round(at * fps)))
        events_with_frames.append((frame, item, duration))
    first_frame = events_with_frames[0][0] if events_with_frames else scene_end
    if first_frame > scene_start:
        animate_actor(rig, current_pose, scene_start, first_frame, fps, current_expression)

    for index, (frame, item, duration) in enumerate(events_with_frames):
        next_frame = events_with_frames[index + 1][0] if index + 1 < len(events_with_frames) else scene_end
        segment_end = max(frame + 1, next_frame)
        current_pose = item.get("pose", item.get("gaya", current_pose))
        movement_style = str(item.get("gaya", "")).lower()
        if "ke_x" in item or "ke_y" in item:
            if movement_style in ("jalan", "berjalan"):
                current_pose = "berjalan"
            elif movement_style in ("lari", "berlari"):
                current_pose = "lari"
            elif movement_style in ("lompat", "melompat"):
                current_pose = "melompat"
            elif movement_style in ("geser", "slide"):
                current_pose = "diam"
            move_end = min(scene_end, frame + max(1, int(round((duration or 0.8) * fps))))
            target_x = float(item.get("ke_x", current_x * 300.0)) / 300.0
            target_z = float(item.get("ke_y", current_z * 300.0)) / 300.0
            rig.location=(current_x,0,current_z)
            rig.keyframe_insert("location", frame=frame)
            # Source-format ke_x movement turns the stickman toward travel.
            if abs(target_x-current_x) > 1e-5:
                rig.rotation_euler[2] = math.pi/2 if target_x > current_x else -math.pi/2
                rig.keyframe_insert("rotation_euler", frame=frame)
            rig.location=(target_x,0,target_z)
            rig.keyframe_insert("location", frame=move_end)
            current_x, current_z = target_x, target_z
        if "hadap" in item:
            facing=str(item.get("hadap","depan") or "depan").strip().lower()
            facing_angles={"depan":0.0,"kamera":0.0,"kiri":-math.pi/2,
                           "kanan":math.pi/2,"belakang":math.pi}
            rig.rotation_euler[2]=facing_angles.get(facing,0.0)
            rig.keyframe_insert("rotation_euler", frame=frame)
        if "ekspresi" in item:
            current_expression = item["ekspresi"]
        elif "emosi" in item:
            current_expression = item["emosi"]
        animate_actor(rig, current_pose, frame, segment_end, fps, current_expression)
        # Direction of gaze is represented by a small head-bone rotation.
        if "lihat" in item:
            gaze = str(item.get("lihat", "") or "").lower()
            gaze_angles = {"kiri": -0.32, "kanan": 0.32, "atas": -0.22,
                           "bawah": 0.22, "depan": 0.0, "kamera": 0.0}
            head = rig.pose.bones.get("head")
            if head and gaze in gaze_angles:
                head.rotation_mode = "XYZ"
                head.rotation_euler[1] = gaze_angles[gaze]
                head.keyframe_insert("rotation_euler", frame=frame)
        # Talking adds a restrained head/torso beat; dialogue text/audio remain separate.
        if item.get("bicara"):
            head = rig.pose.bones.get("head")
            if head:
                head.rotation_mode = "XYZ"
                head.rotation_euler[0] = -0.08
                head.keyframe_insert("rotation_euler", frame=frame)
                head.rotation_euler[0] = 0.08
                head.keyframe_insert("rotation_euler", frame=min(segment_end, frame + max(1, int(0.18 * fps))))
                head.rotation_euler[0] = 0.0
                head.keyframe_insert("rotation_euler", frame=segment_end)
    # Exit animation uses the same screen-edge vocabulary as entrance.
    exit_direction = str(actor.get("keluar", "") or "").lower()
    if exit_direction in entrance_offsets:
        rig.location = (current_x, 0, current_z)
        rig.keyframe_insert("location", frame=max(scene_start, scene_end - max(1, int(0.45 * fps))))
        rig.location = (current_x + entrance_offsets[exit_direction], 0, current_z)
        rig.keyframe_insert("location", frame=scene_end)
    # Blender keyframes use Bezier interpolation by default; avoid legacy
    # Action.fcurves access because Blender 5 uses layered Actions.
    if not events_with_frames:
        animate_actor(rig, current_pose, scene_start, scene_end, fps, current_expression)


def scene_duration(scene_spec):
    value = scene_spec.get("durasi", scene_spec.get("dur"))
    if value is not None:
        return float(value)
    words = len(str(scene_spec.get("narasi", "")).split())
    return max(4.0, min(9.0, words * 0.42))

def camera_settings(scene_spec):
    camera = scene_spec.get("kamera", {})
    start = camera.get("awal", {}) if isinstance(camera, dict) else {}
    if not isinstance(start, dict):
        start = {}
    x = float(start.get("x", 0)) / 300.0
    zooms = {"sangat_lebar": .56, "lebar": .86, "penuh": 1.25,
             "sedang": 1.9, "dekat": 3.0, "sangat_dekat": 5.2}
    zoom = zooms.get(str(start.get("ukuran", "")).lower(), float(start.get("z", 1.0)))
    return x, max(2.6, 4.2 / max(.55, zoom))


def animate_camera_motion(cam, scene_spec, scene_start, scene_end, fps, base_target_x=0.0):
    """Apply a safe subset of source kamera.gerak[] motion events."""
    camera_spec = scene_spec.get("kamera", {})
    motions = camera_spec.get("gerak", []) if isinstance(camera_spec, dict) else []
    if not isinstance(motions, list):
        return
    base_location = cam.location.copy()
    base_rotation = cam.rotation_euler.copy()
    base_lens = float(cam.data.lens)
    shot_frames = max(1, scene_end - scene_start)
    # Camera motion events share one animated camera. Overlapping intervals
    # would otherwise overwrite each other's location/rotation/lens keyframes.
    # Keep the first declared event and report later conflicts explicitly.
    scheduled_ranges = []
    for index, motion in enumerate(motions):
        if not isinstance(motion, dict):
            continue
        kind = str(motion.get("jenis", motion.get("tipe", motion.get("gerak", "")))).lower()
        at_seconds = max(0.0, float(motion.get("t", 0) or 0))
        duration = max(0.1, float(motion.get("dur", motion.get("durasi", 1.0)) or 1.0))
        start = min(scene_end, scene_start + int(round(at_seconds * fps)))
        finish = min(scene_end, start + max(1, int(round(duration * fps))))
        if finish <= start:
            continue
        conflict = next((entry for entry in scheduled_ranges
                         if start <= entry["finish"] and finish >= entry["start"]), None)
        if conflict is not None:
            print("[NOVA_CAMERA_MOTION_OVERLAP] skipping event", index,
                  "overlaps event", conflict["index"],
                  "frames", start, "-", finish)
            continue
        scheduled_ranges.append({"index": index, "start": start, "finish": finish})
        direction = str(motion.get("arah", "kanan")).lower()
        distance = float(motion.get("jarak", 120) or 120) / 300.0
        cam.location = base_location
        cam.rotation_euler = base_rotation
        cam.data.lens = base_lens
        cam.keyframe_insert("location", frame=start)
        cam.keyframe_insert("rotation_euler", frame=start)
        cam.data.keyframe_insert("lens", frame=start)
        target_spec = motion.get("ke", {}) if isinstance(motion.get("ke"), dict) else {}
        if kind in ("pan", "ikut", "ayun", "whip"):
            sign = -1.0 if direction in ("kiri", "left") else 1.0
            target_x = float(target_spec.get("x", base_target_x + sign * distance * 300)) / 300.0
            end_location = base_location.copy()
            end_location.x += (target_x - base_target_x) * 0.45
            cam.location = end_location
            target = Vector((target_x, 0, 1.25))
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        elif kind in ("potong", "pindah"):
            # Hard cut to an explicitly supplied camera pose.
            cam.location.x = float(target_spec.get("x", base_location.x * 300)) / 300.0
            cam.location.z = float(target_spec.get("y", base_location.z * 300)) / 300.0
            zoom = float(target_spec.get("z", 0) or 0)
            if zoom > 0:
                cam.data.lens = min(120.0, max(20.0, base_lens * zoom / 3.0))
            cam.keyframe_insert("location", frame=start)
            cam.keyframe_insert("rotation_euler", frame=start)
            cam.data.keyframe_insert("lens", frame=start)
            cam.keyframe_insert("location", frame=finish)
            cam.keyframe_insert("rotation_euler", frame=finish)
            cam.data.keyframe_insert("lens", frame=finish)
            continue
        elif kind == "terbang":
            # Fly-to: briefly widen, then arrive at the requested target pose.
            dip = min(0.5, max(0.12, float(motion.get("dip", 0.25) or 0.25)))
            peak = min(finish, start + max(1, int(round((finish-start) * dip))))
            cam.data.lens = max(20.0, base_lens * 0.68)
            cam.data.keyframe_insert("lens", frame=peak)
            cam.location.x = float(target_spec.get("x", base_location.x * 300)) / 300.0
            cam.location.z = float(target_spec.get("y", base_location.z * 300)) / 300.0
            zoom = float(target_spec.get("z", 0) or 0)
            cam.data.lens = min(120.0, max(20.0, base_lens * (zoom / 3.0 if zoom > 0 else 1.0)))
            cam.keyframe_insert("location", frame=finish)
            cam.keyframe_insert("rotation_euler", frame=finish)
            cam.data.keyframe_insert("lens", frame=finish)
            continue
        elif kind in ("push", "zoom_cepat"):
            cam.location = base_location + Vector((0, 1.25 if kind == "push" else 0.65, 0))
            cam.data.lens = base_lens * (1.35 if kind == "push" else 1.7)
        elif kind == "pull":
            cam.location = base_location + Vector((0, -1.6, 0))
            cam.data.lens = base_lens * 0.82
        elif kind == "crane":
            # Vertical camera lift/drop; source format targets may override height.
            sign = -1.0 if direction in ("bawah", "turun", "down") else 1.0
            target_spec = motion.get("ke", {}) if isinstance(motion.get("ke"), dict) else {}
            lift = min(2.5, max(0.15, abs(float(target_spec.get("y", motion.get("tinggi", motion.get("jarak", 120))) or 120)) / 300.0))
            cam.location = base_location + Vector((0, 0, sign * lift))
            target = Vector((base_target_x, 0, 1.25))
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        elif kind in ("tilt", "miring"):
            # Tilt changes camera aim; dutch angle is reserved for explicit roll.
            if kind == "miring":
                roll = float(motion.get("r", motion.get("derajat", 4)) or 4)
                cam.rotation_euler = base_rotation.copy()
                cam.rotation_euler.rotate_axis("Z", math.radians(roll))
            else:
                vertical = float((motion.get("ke", {}) or {}).get("y", motion.get("dy", motion.get("jarak", 90))) or 90)
                target = Vector((base_target_x, 0, 1.25 + vertical / 300.0))
                cam.rotation_euler = (target - base_location).to_track_quat("-Z", "Y").to_euler()
        elif kind == "punch":
            # Short impact zoom; intensity follows source kuat (0.08–0.25).
            strength = min(0.25, max(0.08, float(motion.get("kuat", 0.16) or 0.16)))
            peak = min(finish, start + max(1, int(round((finish-start) * 0.35))))
            cam.location = base_location + Vector((0, 0.18 + strength, 0))
            cam.data.lens = min(110.0, base_lens * (1.0 + strength * 3.4))
            cam.keyframe_insert("location", frame=peak)
            cam.keyframe_insert("rotation_euler", frame=peak)
            cam.data.keyframe_insert("lens", frame=peak)
            cam.location = base_location + Vector((0, 0.04, 0))
            cam.data.lens = base_lens * (1.0 + strength * 0.35)
        elif kind == "goyang":
            # A restrained two-beat camera shake, returning to the base pose.
            amplitude = min(0.35, max(0.04, distance * 0.35))
            mid = (start + finish) // 2
            cam.location.x = base_location.x + amplitude
            cam.keyframe_insert("location", frame=mid)
            cam.location.x = base_location.x - amplitude
            cam.keyframe_insert("location", frame=min(finish, mid + max(1, (finish-start)//4)))
            cam.location = base_location
            cam.rotation_euler = base_rotation
            cam.data.lens = base_lens
        else:
            print("[NOVA_CAMERA_MOTION_UNSUPPORTED]", kind)
            continue
        cam.keyframe_insert("location", frame=finish)
        cam.keyframe_insert("rotation_euler", frame=finish)
        cam.data.keyframe_insert("lens", frame=finish)
        # Restore baseline at the next frame so one-shot camera effects do not leak.
        restore = min(scene_end, finish + 1)
        cam.location = base_location
        cam.rotation_euler = base_rotation
        cam.data.lens = base_lens
        cam.keyframe_insert("location", frame=restore)
        cam.keyframe_insert("rotation_euler", frame=restore)
        cam.data.keyframe_insert("lens", frame=restore)



def animate_incoming_transition(cam, scene_spec, scene_start, scene_end, fps, idx):
    """Implement the supported source-format incoming transitions."""
    spec = scene_spec.get("transisi")
    if not spec:
        return
    if isinstance(spec, str):
        kind = spec.lower()
        options = {}
    elif isinstance(spec, dict):
        kind = str(spec.get("jenis", "")).lower()
        options = spec
    else:
        return
    duration = max(0.1, min(2.0, float(options.get("dur", 0.6) or 0.6)))
    finish = min(scene_end, scene_start + max(1, int(round(duration * fps))))
    if kind == "potong":
        # Deliberate hard cut: hold the incoming camera pose from frame one.
        cam.keyframe_insert("location", frame=scene_start)
        cam.keyframe_insert("rotation_euler", frame=scene_start)
        cam.data.keyframe_insert("lens", frame=scene_start)
    elif kind in ("geser", "whip", "wipe"):
        direction = str(options.get("arah", "kanan")).lower()
        sign = -1.0 if direction in ("kiri", "atas", "left", "up") else 1.0
        distance = float(options.get("jarak", 700) or 700) / 300.0
        final_location = cam.location.copy()
        final_rotation = cam.rotation_euler.copy()
        if kind == "wipe":
            # Fast directional camera sweep; a practical CPU-safe wipe approximation.
            distance *= 1.35
        cam.location.x = final_location.x + sign * distance
        cam.keyframe_insert("location", frame=scene_start)
        cam.rotation_euler = final_rotation
        cam.location = final_location
        cam.keyframe_insert("location", frame=finish)
        cam.keyframe_insert("rotation_euler", frame=scene_start)
        cam.keyframe_insert("rotation_euler", frame=finish)
    elif kind == "zoom":
        base_location = cam.location.copy()
        base_lens = float(cam.data.lens)
        multiplier = min(3.0, max(0.5, float(options.get("kali", options.get("z", 1.6)) or 1.6)))
        cam.data.lens = base_lens / multiplier
        cam.data.keyframe_insert("lens", frame=scene_start)
        cam.data.lens = base_lens
        cam.data.keyframe_insert("lens", frame=finish)
    elif kind == "kedip":
        # Two quick lens closures imitate an eyelid blink without adding geometry.
        base_lens = float(cam.data.lens)
        peak = min(finish, scene_start + max(1, int(round((finish-scene_start) * 0.5))))
        cam.data.lens = max(18.0, base_lens * 0.22)
        cam.data.keyframe_insert("lens", frame=peak)
        cam.data.lens = base_lens
        cam.data.keyframe_insert("lens", frame=finish)
    elif kind == "iris":
        # CPU-safe iris approximation: quick zoom toward the supplied screen focus.
        base_lens = float(cam.data.lens)
        base_location = cam.location.copy()
        focus_x = float(options.get("x", 0.5) or 0.5)
        focus_y = float(options.get("y", 0.5) or 0.5)
        cam.location.x += (focus_x - 0.5) * 1.2
        cam.location.z += (0.5 - focus_y) * 0.8
        cam.data.lens = min(110.0, base_lens * 1.8)
        cam.keyframe_insert("location", frame=scene_start)
        cam.data.keyframe_insert("lens", frame=scene_start)
        cam.location = base_location
        cam.data.lens = base_lens
        cam.keyframe_insert("location", frame=finish)
        cam.data.keyframe_insert("lens", frame=finish)
    elif kind == "flash":
        # Brief white flash at the incoming cut; Workbench renders this reliably.
        bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
        flash = bpy.context.object
        flash.name = "NOVA_TransitionFlash_" + str(idx)
        flash.parent = cam
        flash.location = (0, 0, -1.0)
        flash.scale = (12, 12, 12)
        mat = bpy.data.materials.new("NOVA_FlashWhite_" + str(idx))
        mat.diffuse_color = (1, 1, 1, 1)
        flash.data.materials.append(mat)
        flash.hide_render = False
        flash.keyframe_insert("hide_render", frame=scene_start)
        flash.hide_render = False
        flash.keyframe_insert("hide_render", frame=min(finish, scene_start + max(1, int(round(0.12 * fps)))))
        flash.hide_render = True
        flash.keyframe_insert("hide_render", frame=min(scene_end, finish + 1))
    elif kind == "fade":
        # A true image fade, applied after Workbench rendering by Blender's compositor.
        scene = bpy.context.scene
        scene.use_nodes = True
        tree = scene.node_tree
        mix = tree.nodes.get("NOVA_Fade_Mix")
        if mix is None:
            tree.nodes.clear()
            render_layers = tree.nodes.new("CompositorNodeRLayers")
            render_layers.name = "NOVA_Fade_Render"
            render_layers.location = (0, 100)
            black = tree.nodes.new("CompositorNodeRGB")
            black.name = "NOVA_Fade_Black"
            black.outputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
            black.location = (0, -120)
            mix = tree.nodes.new("CompositorNodeMixRGB")
            mix.name = "NOVA_Fade_Mix"
            mix.blend_type = "MIX"
            mix.inputs[0].default_value = 1.0
            mix.location = (240, 80)
            composite = tree.nodes.new("CompositorNodeComposite")
            composite.location = (480, 80)
            tree.links.new(black.outputs[0], mix.inputs[1])
            tree.links.new(render_layers.outputs["Image"], mix.inputs[2])
            tree.links.new(mix.outputs[0], composite.inputs["Image"])
        # Factor 0 = black; factor 1 = fully rendered image.
        mix.inputs[0].default_value = 0.0
        mix.inputs[0].keyframe_insert("default_value", frame=scene_start)
        mix.inputs[0].default_value = 1.0
        mix.inputs[0].keyframe_insert("default_value", frame=finish)
    else:
        print("[NOVA_TRANSITION_UNSUPPORTED]", kind)


def main():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    ap=argparse.ArgumentParser()
    ap.add_argument("--project",required=True); ap.add_argument("--out",required=True)
    args=ap.parse_args(argv)
    with open(args.project,encoding="utf-8") as f: project=json.load(f)
    scenes=project.get("adegan",[])
    if not scenes: raise ValueError("proyek.json harus memiliki daftar 'adegan'.")
    os.makedirs(args.out,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    actor_ids=[]
    for shot in scenes:
        for actor in scene_actor_specs(shot):
            actor_id=str(actor.get("id","main"))
            if actor_id not in actor_ids:
                actor_ids.append(actor_id)
    if not actor_ids:
        actor_ids=["main"]
    actors={}
    for actor_id in actor_ids:
        rig,parts=make_stickman(actor_id)
        actors[actor_id]={"rig":rig,"parts":parts}
    fps=int(project.get("fps",30))
    if fps not in (30,60): raise ValueError("fps harus 30 atau 60.")
    width,height=project.get("ukuran",[1280,720])
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.shading.light="STUDIO"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.background_type="WORLD"
    scene.render.resolution_x=int(width); scene.render.resolution_y=int(height)
    scene.render.resolution_percentage=100; scene.render.fps=fps
    scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=os.path.join(args.out,"frame_")
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.file_format="PNG"
    scene.world.color=(.22,.22,.22)
    bpy.ops.object.camera_add(location=(0,-10,4.2))
    cam=bpy.context.object; cam.name="NOVA_Camera"; scene.camera=cam; cam.data.lens=48
    target=Vector((0,0,1.3))
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    # Lighting remains fixed for continuity across scene changes.
    for loc,power,size in [((-4,-5,8),1300,6),((5,-2,5),850,5),((0,4,7),1000,5)]:
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object; light.data.energy=power; light.data.shape="DISK"; light.data.size=size
        light.rotation_euler=(Vector((0,0,1.4))-light.location).to_track_quat("-Z","Y").to_euler()
    cursor=0
    dialogue_timeline=project.get("_nova_dialog_timeline", [])
    supplied_durations=project.get("_nova_scene_durations", [])
    durations=[float(supplied_durations[i]) if i < len(supplied_durations) else scene_duration(sc)
               for i,sc in enumerate(scenes)]
    if any(d <= 0 for d in durations):
        raise ValueError("Durasi adegan harus lebih dari 0.")
    if sum(durations) > 60:
        raise ValueError("Total durasi proyek melebihi batas NOVA 60 detik.")
    for i,(sc,duration) in enumerate(zip(scenes,durations)):
        shot_actors=scene_actor_specs(sc)
        start=cursor*fps+1; end=int((cursor+duration)*fps)
        # Keep prior set objects but hide them outside their shot.
        before=set(scene.objects)
        make_stage(str(sc.get("latar","studio")).lower(),str(sc.get("waktu","siang")).lower(),i)
        make_story_props(sc,i,actors)
        created=[o for o in scene.objects if o not in before]
        for ob in created:
            ob.hide_render=True; ob.keyframe_insert("hide_render",frame=1)
            ob.hide_render=False; ob.keyframe_insert("hide_render",frame=start)
            ob.hide_render=False; ob.keyframe_insert("hide_render",frame=end)
            ob.hide_render=True; ob.keyframe_insert("hide_render",frame=end+1)
        animate_story_props(sc,start,end,fps,i)
        active_ids={str(a.get("id","main")) for a in shot_actors}
        for actor_id,entry in actors.items():
            is_active=actor_id in active_ids
            for part in entry["parts"]:
                part.hide_render=not is_active
                part.keyframe_insert("hide_render",frame=start)
                part.keyframe_insert("hide_render",frame=end)
            if not is_active:
                continue
            actor=next(a for a in shot_actors if str(a.get("id","main"))==actor_id)
            rig=entry["rig"]
            actor_x=float(actor.get("x",0))/300.0
            actor_y=float(actor.get("y",0))/300.0
            actor_scale=float(actor.get("skala",1.0) or 1.0)
            rig.location=(actor_x,0,actor_y)
            rig.scale=(actor_scale,actor_scale,actor_scale)
            facing=str(actor.get("hadap","depan") or "depan").strip().lower()
            facing_angles={"depan":0.0,"kamera":0.0,"kiri":-math.pi/2,
                           "kanan":math.pi/2,"belakang":math.pi}
            rig.rotation_euler[2]=facing_angles.get(facing,0.0)
            rig.keyframe_insert("location",frame=start)
            rig.keyframe_insert("scale",frame=start)
            rig.keyframe_insert("rotation_euler",frame=start)

            # Source ZIP actor entrance: animate from an off-screen side or pop.
            entrance=actor.get("masuk")
            if isinstance(entrance,dict):
                enter_at=start+max(0,int(round(float(entrance.get("t",0) or 0)*fps)))
                enter_end=min(end,enter_at+max(1,int(round(float(entrance.get("dur",1.0) or 1.0)*fps))))
                distance=float(entrance.get("jarak",1300) or 1300)/300.0
                side=str(entrance.get("dari","kiri")).lower()
                if side=="kanan":
                    origin_x=actor_x+distance
                elif side=="atas":
                    origin_x=actor_x
                else:
                    origin_x=actor_x-distance
                rig.location=(origin_x,0,actor_y+(distance if side=="atas" else 0))
                rig.keyframe_insert("location",frame=enter_at)
                if str(entrance.get("gaya","")).lower()=="pop" or side=="pop":
                    rig.scale=(0.01,0.01,0.01)
                    rig.keyframe_insert("scale",frame=enter_at)
                rig.location=(actor_x,0,actor_y)
                rig.keyframe_insert("location",frame=enter_end)
                rig.scale=(actor_scale,actor_scale,actor_scale)
                rig.keyframe_insert("scale",frame=enter_end)

            animate_actor_sequence(rig,actor,sc,start,end,fps)
            speech_intervals = [
                {"start": float(entry.get("start", 0.0)) - cursor,
                 "end": float(entry.get("end", 0.0)) - cursor,
                 "text": entry.get("text", ""),
                 "mouth_cues": entry.get("mouth_cues", [])}
                for entry in dialogue_timeline
                if entry.get("scene_index") == i and entry.get("speaker") == actor_id
                and entry.get("kind") in ("balloon", "actor_dialogue")
            ]
            animate_speech_mouth(rig, speech_intervals, start, end, fps)
            animate_eye_blinks(rig, start, end, fps)
            make_actor_accessories(actor, rig, start, end, i)
            make_actor_comic_effects(actor, rig, start, end, i)

            # Source ZIP actor exit: move the rig out of frame after its exit time.
            exit_spec=actor.get("keluar")
            if isinstance(exit_spec,dict):
                exit_at=start+max(0,int(round(float(exit_spec.get("t",0) or 0)*fps)))
                exit_end=min(end,exit_at+max(1,int(round(float(exit_spec.get("dur",1.0) or 1.0)*fps))))
                direction=str(exit_spec.get("ke","kanan")).lower()
                distance=float(exit_spec.get("jarak",1300) or 1300)/300.0
                target_x=actor_x+distance if direction=="kanan" else actor_x-distance
                rig.location=(actor_x,0,actor_y)
                rig.keyframe_insert("location",frame=exit_at)
                rig.location=(target_x,0,actor_y)
                rig.keyframe_insert("location",frame=exit_end)
        camera_x,camera_z=camera_settings(sc)
        cam.location=(camera_x,-10,camera_z)
        cam.rotation_euler=(Vector((float(sc.get("kamera_x",0)),0,1.25))-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.keyframe_insert("location",frame=start); cam.keyframe_insert("rotation_euler",frame=start)
        cam.location.y=-8.8; cam.keyframe_insert("location",frame=end)
        # Incoming transitions own the opening frames. Start authored camera
        # motion after that interval so both systems do not write competing
        # transform/lens keyframes on the same camera channels.
        transition_spec = sc.get("transisi")
        transition_kind = (str(transition_spec.get("jenis", "")).lower()
                           if isinstance(transition_spec, dict)
                           else str(transition_spec).lower() if isinstance(transition_spec, str) else "")
        transition_frames = 0
        if transition_kind in ("potong", "geser", "whip", "wipe", "zoom", "kedip", "iris", "flash", "fade"):
            transition_options = transition_spec if isinstance(transition_spec, dict) else {}
            transition_duration = max(0.1, min(2.0, float(transition_options.get("dur", 0.6) or 0.6)))
            transition_frames = max(1, int(round(transition_duration * fps)))
        animate_incoming_transition(cam, sc, start, end, fps, i)
        camera_motion_start = min(end, start + transition_frames + (1 if transition_frames else 0))
        if camera_motion_start < end:
            animate_camera_motion(cam, sc, camera_motion_start, end, fps, float(sc.get("kamera_x", 0)) / 300.0)
        title=sc.get("teks_judul","")
        if title:
            bpy.ops.object.text_add(location=(-5,-1,4.7),rotation=(math.pi/2,0,0))
            txt=bpy.context.object; txt.name="ShotTitle_"+str(i+1); txt.data.body=str(title)[:90]
            txt.data.size=.32; txt.data.materials.append(material("TitleMat_"+str(i),(.98,.97,.9)))
            txt.hide_render=True; txt.keyframe_insert("hide_render",frame=1)
            txt.hide_render=False; txt.keyframe_insert("hide_render",frame=start)
            txt.hide_render=False; txt.keyframe_insert("hide_render",frame=end)
            txt.hide_render=True; txt.keyframe_insert("hide_render",frame=end+1)
        make_timed_text(sc, start, end, fps, i)
        make_speech_balloons(sc, actors, start, end, fps, i, dialogue_timeline, cursor)
        cursor += duration
    total_frames=max(1,int(math.ceil(cursor*fps)))
    scene.frame_start=1; scene.frame_end=total_frames
    # Workbench renders image sequences; FFmpeg assembles them into MP4 afterward.
    frame_dir=os.path.join(args.out,"frames")
    os.makedirs(frame_dir,exist_ok=True)
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=os.path.join(frame_dir,"frame_")
    output_mp4=os.path.join(args.out,(project.get("judul","NOVA_Stickman").replace(" ","_")+".mp4"))
    scene.render.threads_mode="FIXED"; scene.render.threads=max(1,min(4,os.cpu_count() or 2))
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.shading.light="STUDIO"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.background_type="WORLD"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out,"NOVA_Stickman.blend"))
    bpy.ops.render.render(animation=True)
    ffmpeg=os.environ.get("FFMPEG_BINARY","ffmpeg")
    command=[ffmpeg,"-y","-framerate",str(fps),"-i",os.path.join(frame_dir,"frame_%04d.png"),"-frames:v",str(total_frames),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",output_mp4]
    subprocess.run(command,check=True)
    if not os.path.isfile(output_mp4) or os.path.getsize(output_mp4)==0:
        raise RuntimeError("FFmpeg tidak menghasilkan file MP4 yang valid.")
    print("NOVA_RENDER_COMPLETE",output_mp4,"duration",cursor,"fps",fps)

if __name__ == "__main__":
    main()
