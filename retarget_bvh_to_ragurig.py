import bpy
import sys
from pathlib import Path

def parse_args(argv):
    args = {"bvh": None, "delete_source": False}
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--bvh" and i + 1 < len(argv):
            args["bvh"] = argv[i + 1]
            i += 2
            continue
        if a == "--delete-source":
            args["delete_source"] = True
            i += 1
            continue
        i += 1
    return args

def find_target_armature():
    preferred = bpy.data.objects.get("R-G MC Rig v1.0")
    if preferred and preferred.type == "ARMATURE":
        return preferred
    candidates = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if not candidates:
        return None
    candidates.sort(key=lambda o: len(o.data.bones), reverse=True)
    return candidates[0]

def import_bvh(filepath: str):
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_anim.bvh(filepath=str(filepath), axis_forward="-Z", axis_up="Y")
    after = [o for o in bpy.data.objects if o.name not in before and o.type == "ARMATURE"]
    if after:
        return after[0]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    for o in arms:
        if o.name not in before:
            return o
    return None

def ensure_pose(obj):
    bpy.context.view_layer.objects.active=obj
    if obj.mode!='POSE':
        bpy.ops.object.mode_set(mode='POSE')

def add_copy_rot(target_obj, target_bone, source_obj, source_bone, use_offset=True):
    pb=target_obj.pose.bones.get(target_bone)
    c=pb.constraints.new(type='COPY_ROTATION')
    c.target=source_obj
    c.subtarget=source_bone
    c.owner_space='WORLD'
    c.target_space='WORLD'
    c.mix_mode='ADD' if use_offset else 'REPLACE'
    c.influence=1.0
    return c

def add_copy_loc(target_obj, target_bone, source_obj, source_bone):
    pb=target_obj.pose.bones.get(target_bone)
    c=pb.constraints.new(type='COPY_LOCATION')
    c.target=source_obj
    c.subtarget=source_bone
    c.owner_space='WORLD'
    c.target_space='WORLD'
    c.influence=1.0
    return c

def bake(target_obj, frame_start, frame_end):
    bpy.ops.nla.bake(frame_start=frame_start, frame_end=frame_end, only_selected=False, visual_keying=True, clear_constraints=True, use_current_action=True, bake_types={'POSE'})

def retarget(bvh_path: str, delete_source: bool):
    tgt = find_target_armature()
    if not tgt:
        return "target_not_found"

    src = import_bvh(bvh_path)
    if not src:
        return "source_not_found"

    ensure_pose(src)
    ensure_pose(tgt)

    mapping = {
        "Hips": "Hip",
        "Spine": "Chest",
        "Head": "head",
        "LeftArm": "L_Arm",
        "LeftForeArm": "L_Arm_Bottom",
        "RightArm": "R_Arm",
        "RightForeArm": "R_Arm_Bottom",
        "LeftUpLeg": "L_Leg",
        "LeftLeg": "L_Leg_Bottom",
        "RightUpLeg": "R_Leg",
        "RightLeg": "R_Leg_Bottom",
    }

    applied = 0
    for sb, tb in mapping.items():
        if src.pose.bones.get(sb) and tgt.pose.bones.get(tb):
            add_copy_rot(tgt, tb, src, sb, use_offset=True)
            if sb == "Hips":
                add_copy_loc(tgt, tb, src, sb)
            applied += 1

    scene = bpy.context.scene
    if src.animation_data and src.animation_data.action:
        fr = src.animation_data.action.frame_range
        scene.frame_start = int(fr[0])
        scene.frame_end = int(fr[1])

    bake(tgt, scene.frame_start, scene.frame_end)

    if delete_source:
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.data.objects.remove(src, do_unlink=True)

    return f"ok applied:{applied} frames:{scene.frame_start}-{scene.frame_end}"

if __name__=='__main__':
    args = parse_args(sys.argv)
    if not args["bvh"]:
        print("missing_bvh")
        raise SystemExit(2)
    bvh_path = Path(args["bvh"])
    if not bvh_path.is_absolute():
        bvh_path = Path(bpy.path.abspath("//")) / bvh_path
    print(retarget(str(bvh_path), bool(args["delete_source"])))
