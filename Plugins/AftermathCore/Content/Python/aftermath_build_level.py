"""
Aftermath level build — builds the Kitchen 02:14 greybox level: blockout, lights, player start, case director (UE 5.6).

Run aftermath_build_data.py first; this script only uses the assets it made and does not change them.
Run it from the editor: Tools > Execute Python Script... and pick this file
(or type in the Output Log, Python mode:  import aftermath_build_level; aftermath_build_level.run()).

It refuses to run if the level already exists. To rebuild it anyway, which DELETES every actor in the "Aftermath/"
outliner folders including hand-made changes to them, pass the force flag:
    Output Log, Cmd mode:     py aftermath_build_level.py --force
    Output Log, Python mode:  import aftermath_build_level; aftermath_build_level.run(force=True)
"""
import json
import os
import sys
import unreal
from aftermath_common import CASE_NAME, ROOT, data_file, eal, log

MAP = ROOT + "/Maps/L_Kitchen0214"

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def vec(d):
    return unreal.Vector(d["X"], d["Y"], d["Z"])


# ---------------------------------------------------------------- checks
def level_exists():
    """Asks the disk as well as the asset registry, which can be incomplete while the editor is still starting."""
    content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    return eal.does_asset_exist(MAP) or os.path.exists(os.path.join(content, MAP[len("/Game/"):] + ".umap"))


def load_data_assets(level):
    """The materials and case asset the level needs. Raises before any level is touched if one is missing."""
    paths = {m: ROOT + "/Materials/MI_" + m for m in sorted({b["Material"] for b in level["Boxes"]})}
    paths["Glass"] = ROOT + "/Materials/MI_Glass_KitchenWindow"
    case_path = ROOT + "/Cases/" + CASE_NAME
    missing = [p for p in list(paths.values()) + [case_path] if not eal.does_asset_exist(p)]
    if missing:
        raise RuntimeError("Run aftermath_build_data.py first. Missing: " + ", ".join(missing))
    return {m: eal.load_asset(p) for m, p in paths.items()}, eal.load_asset(case_path)


# ---------------------------------------------------------------- level
def open_or_create_map(exists):
    # Check the results: if the map did not open, the code below would work on whatever level is open instead.
    if exists:
        if not levels.load_level(MAP):
            raise RuntimeError("Could not open " + MAP)
        for a in actors.get_all_level_actors():
            if str(a.get_folder_path()).startswith("Aftermath"):
                actors.destroy_actor(a)
        log("Rebuilding " + MAP)
    else:
        if not levels.new_level(MAP):
            raise RuntimeError("Could not create " + MAP)
        log("Created " + MAP)


def spawn(cls, loc, rot=None, label=None, folder="Aftermath/Lighting"):
    a = actors.spawn_actor_from_class(cls, loc, rot or unreal.Rotator(0, 0, 0))
    if label:
        a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def build_blockout(level, mats):
    cube = eal.load_asset("/Engine/BasicShapes/Cube")
    plane = eal.load_asset("/Engine/BasicShapes/Plane")
    for b in level["Boxes"]:
        a = spawn(unreal.StaticMeshActor, vec(b["Center"]), label=b["Name"], folder="Aftermath/Blockout")
        smc = a.static_mesh_component
        smc.set_static_mesh(cube)
        smc.set_material(0, mats[b["Material"]])
        s = b["Size"]
        a.set_actor_scale3d(unreal.Vector(s["X"] / 100.0, s["Y"] / 100.0, s["Z"] / 100.0))

    w = level["WindowPane"]
    pane = spawn(unreal.StaticMeshActor, vec(w["Center"]), unreal.Rotator(0, 90, 0), "WindowPane", "Aftermath/Blockout")
    pane.static_mesh_component.set_static_mesh(plane)
    pane.static_mesh_component.set_material(0, mats["Glass"])
    pane.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    pane.set_actor_scale3d(unreal.Vector(w["HeightCm"] / 100.0, w["WidthCm"] / 100.0, 1.0))
    log("Blockout: %d boxes" % len(level["Boxes"]))


def light_component(actor, cls):
    return actor.get_component_by_class(cls)


def build_lighting(level):
    for L in level["Lights"]:
        loc = vec(L["Location"])
        rot = unreal.MathLibrary.find_look_at_rotation(loc, vec(L["Target"])) if "Target" in L else unreal.Rotator(0, 0, 0)
        cls, ccls = {"Rect": (unreal.RectLight, unreal.RectLightComponent),
                     "Point": (unreal.PointLight, unreal.PointLightComponent),
                     "Spot": (unreal.SpotLight, unreal.SpotLightComponent)}[L["Type"]]
        a = spawn(cls, loc, rot, L["Name"])
        c = light_component(a, ccls)
        # Stationary: baked bounce light on DirectX 11, live under Lumen on DirectX 12.
        c.set_mobility(unreal.ComponentMobility.STATIONARY)
        c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
        c.set_editor_property("intensity", float(L["Intensity"]))
        col = L["Color"]
        c.set_light_color(unreal.LinearColor(col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, 1))
        c.set_editor_property("attenuation_radius", 900.0)
        if L["Type"] == "Rect":
            c.set_editor_property("source_width", float(L["Width"]))
            c.set_editor_property("source_height", float(L["Height"]))
        if L["Type"] == "Spot":
            c.set_editor_property("inner_cone_angle", 10.0)
            c.set_editor_property("outer_cone_angle", 24.0)

    # Reflection captures: DirectX 11 has no Lumen reflections, so each room needs one.
    for name, loc, radius in [("Reflections_Kitchen", unreal.Vector(250, 200, 140), 420.0),
                              ("Reflections_Hall", unreal.Vector(-100, 200, 140), 300.0)]:
        rc = spawn(unreal.SphereReflectionCapture, loc, label=name)
        light_component(rc, unreal.SphereReflectionCaptureComponent).set_editor_property("influence_radius", radius)

    ppv = spawn(unreal.PostProcessVolume, unreal.Vector(150, 200, 130), label="PPV_Kitchen")
    ppv.set_editor_property("unbound", True)
    s = ppv.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_method", True)
    s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
    s.set_editor_property("override_auto_exposure_min_brightness", True)
    s.set_editor_property("auto_exposure_min_brightness", 1.0)
    s.set_editor_property("override_auto_exposure_max_brightness", True)
    s.set_editor_property("auto_exposure_max_brightness", 5.0)
    s.set_editor_property("override_vignette_intensity", True)
    s.set_editor_property("vignette_intensity", 0.35)
    ppv.set_editor_property("settings", s)

    ps = level["PlayerStart"]
    spawn(unreal.PlayerStart, vec(ps["Location"]), unreal.Rotator(0, 0, ps["YawDeg"]), "PlayerStart", "Aftermath/Gameplay")
    log("Lighting and player start placed")


def place_case(case):
    director = spawn(unreal.AMCaseDirector, unreal.Vector(150, 200, 240), label="CaseDirector", folder="Aftermath/Gameplay")
    director.set_editor_property("case", case)

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.AMGameMode.static_class())
    log("Case director placed")


def run(force=False):
    exists = level_exists()
    if exists and not force:
        raise RuntimeError(MAP + " already exists; nothing was changed. Rebuilding deletes every actor in its Aftermath/ "
                           "folders, hand-made changes included. To do it anyway: py aftermath_build_level.py --force")
    with open(data_file("Data", "Level_Kitchen0214_Blockout.json")) as f:
        level = json.load(f)
    mats, case = load_data_assets(level)
    open_or_create_map(exists)
    build_blockout(level, mats)
    build_lighting(level)
    place_case(case)
    levels.save_current_level()
    log("Level done. Build > Build Lighting Only, then press Play.")


if __name__ == "__main__":
    run(force="--force" in sys.argv[1:])
