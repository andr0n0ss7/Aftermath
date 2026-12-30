"""
Aftermath data build — textures, materials, surface library, firearm data and case data (UE 5.6).

Run it from the editor: Tools > Execute Python Script... and pick this file
(or type in the Output Log, Python mode:  import aftermath_build_data; aftermath_build_data.run()).

Never opens, changes or saves a level. Assets are updated in place, so hand edits to the generated materials,
firearm assets and case asset are overwritten. If only a case or surface JSON changed, use Reimport From Json instead.
Reads <Project>/AftermathData/ (case data, surface library, textures), which is part of the Git repository.
"""
import os
import unreal
from aftermath_common import CASE_NAME, ROOT, data_file, eal, log

tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary


def get_or_create(name, path, cls, factory):
    full = path + "/" + name
    if eal.does_asset_exist(full):
        return eal.load_asset(full)
    return tools.create_asset(name, path, cls, factory)


# ---------------------------------------------------------------- textures
def import_textures():
    src = data_file("Textures")
    tasks = []
    for f in sorted(os.listdir(src)):
        if not f.lower().endswith(".png"):
            continue
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", os.path.join(src, f))
        t.set_editor_property("destination_path", ROOT + "/Textures")
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", True)
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    set_up_crack_texture()
    log("Imported %d textures" % len(tasks))


def tex(name):
    return eal.load_asset(ROOT + "/Textures/" + name)


def set_up_crack_texture():
    """The crack drawing is 4096x3803. Unreal makes no mipmaps for such sizes, so thin cracks break into dots and the
    texture stays uncompressed. Stretching (not padding) to a power of two keeps the UVs on the bullet holes."""
    t = tex("T_Glass_KitchenWindow_Cracks")
    t.set_editor_property("power_of_two_mode", unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    t.set_editor_property("never_stream", False)
    t.set_editor_property("max_texture_size", 2048)
    eal.save_loaded_asset(t)


# ---------------------------------------------------------------- materials
def scalar_param(mat, name, value, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", value)
    return e


def clear_graph(mat):
    # One call can leave nodes behind, so repeat until the graph is empty.
    for _ in range(20):
        if mel.get_num_material_expressions(mat) == 0:
            return
        mel.delete_all_material_expressions(mat)
    raise RuntimeError("Could not clear the graph of " + mat.get_name())


def build_surface_material():
    """M_AM_Surface: Base Colour, Normal and ORM textures with tiling, plus a grime overlay.

    Each map has a static switch, off by default. While it is off, the plain parameters are used instead (BaseColor
    colour, Roughness, Metallic, flat normal, no occlusion) and the texture is compiled out, so it costs nothing.
    The BaseColor colour and the BaseColor texture share a name on purpose; Unreal keeps parameter types apart.
    """
    m = get_or_create("M_AM_Surface", ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    clear_graph(m)

    def node(cls, x, y, **props):
        e = mel.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(src, out, dst, pin):
        if not mel.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError("M_AM_Surface: could not connect to pin " + pin)

    def output(src, prop):
        if not mel.connect_material_property(src, "", prop):
            raise RuntimeError("M_AM_Surface: could not connect to " + str(prop))

    def scalar(name, value, x, y, group):
        return node(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=value, group=group)

    def color(name, rgb, x, y, group):
        return node(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name,
                    default_value=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1), group=group)

    def tiled_uv(tiling, x, y):
        uv = node(unreal.MaterialExpressionTextureCoordinate, x, y)
        mul = node(unreal.MaterialExpressionMultiply, x + 200, y)
        link(uv, "", mul, "A")
        link(tiling, "", mul, "B")
        return mul

    def texture(name, default, sampler, uv, x, y, group):
        # The placeholder must match the sampler type or the material does not compile once the switch is on.
        t = node(unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name,
                 texture=eal.load_asset("/Engine/EngineMaterials/" + default), sampler_type=sampler, group=group)
        link(uv, "", t, "UVs")
        return t

    def switch(name, on, on_pin, off, x, y, group):
        s = node(unreal.MaterialExpressionStaticSwitchParameter, x, y, parameter_name=name, default_value=False, group=group)
        link(on, on_pin, s, "True")
        link(off, "", s, "False")
        return s

    fallback, maps, grime = "1 Fallback values", "2 Textures", "3 Grime"
    kind = unreal.MaterialSamplerType

    uv = tiled_uv(scalar("UVTiling", 1.0, -1500, 150, maps), -1500, 0)
    base_tex = texture("BaseColor", "T_Default_BaseColor", kind.SAMPLERTYPE_COLOR, uv, -1000, -300, maps)
    normal_tex = texture("Normal", "DefaultNormal", kind.SAMPLERTYPE_NORMAL, uv, -1000, 700, maps)
    orm_tex = texture("ORM", "DefaultDiffuse_TC_Masks", kind.SAMPLERTYPE_MASKS, uv, -1000, 250, maps)

    base = switch("UseBaseColorTexture", base_tex, "RGB",
                  color("BaseColor", (0.7, 0.7, 0.7), -1000, -500, fallback), -600, -400, maps)
    # The three ORM switches share one name, so they are a single checkbox in the instance.
    roughness = switch("UseORMTexture", orm_tex, "G", scalar("Roughness", 0.8, -1000, 500, fallback), -600, 250, maps)
    metallic = switch("UseORMTexture", orm_tex, "B", scalar("Metallic", 0.0, -1000, 600, fallback), -600, 400, maps)
    occlusion = switch("UseORMTexture", orm_tex, "R", node(unreal.MaterialExpressionConstant, -800, 550, r=1.0), -600, 550, maps)
    normal = switch("UseNormalTexture", normal_tex, "RGB",
                    node(unreal.MaterialExpressionConstant3Vector, -800, 950, constant=unreal.LinearColor(0, 0, 1, 1)),
                    -600, 750, maps)

    # Grime has its own tiling so that it does not repeat in step with the surface. White in the mask = dirty.
    grime_uv = tiled_uv(scalar("GrimeTiling", 1.0, -1500, -750, grime), -1500, -900)
    grime_mask = texture("GrimeMask", "DefaultDiffuse_TC_Masks", kind.SAMPLERTYPE_MASKS, grime_uv, -1000, -900, grime)
    grime_amount = node(unreal.MaterialExpressionMultiply, -600, -800)
    link(grime_mask, "R", grime_amount, "A")
    link(scalar("GrimeAmount", 1.0, -1000, -650, grime), "", grime_amount, "B")
    dirty = node(unreal.MaterialExpressionLinearInterpolate, -300, -600)
    link(base, "", dirty, "A")
    link(color("GrimeColor", (0.05, 0.04, 0.03), -600, -650, grime), "", dirty, "B")
    link(grime_amount, "", dirty, "Alpha")

    output(switch("UseGrime", dirty, "", base, -50, -400, grime), unreal.MaterialProperty.MP_BASE_COLOR)
    output(roughness, unreal.MaterialProperty.MP_ROUGHNESS)
    output(metallic, unreal.MaterialProperty.MP_METALLIC)
    output(occlusion, unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    output(normal, unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m)
    return m


def build_decal_material():
    """M_AM_Decal: deferred decal; colour and opacity from a defect texture."""
    m = get_or_create("M_AM_Decal", ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mel.delete_all_material_expressions(m)
    t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
    t.set_editor_property("parameter_name", "Defect")
    t.set_editor_property("texture", tex("T_Defect_DrywallEntry"))
    mel.connect_material_property(t, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(t, "A", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(scalar_param(m, "Roughness", 0.85, -500, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    return m


def build_glass_material():
    """M_AM_Glass: translucent pane with the crack pattern. UV flip/swap switches line the texture up with the holes."""
    m = get_or_create("M_AM_Glass", ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    # Lit per pixel, so the flashlight catches the cracks.
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    clear_graph(m)

    uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    flip_u = scalar_param(m, "FlipU", 0.0, -900, 120)
    flip_v = scalar_param(m, "FlipV", 0.0, -900, 220)
    swap = scalar_param(m, "SwapUV", 0.0, -900, 320)
    custom = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -650, 100)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    custom.set_editor_property("code",
        "float2 t = (Swap > 0.5) ? UV.yx : UV;\n"
        "if (FlipU > 0.5) t.x = 1 - t.x;\n"
        "if (FlipV > 0.5) t.y = 1 - t.y;\n"
        "return t;")
    inputs = []
    for n in ["UV", "FlipU", "FlipV", "Swap"]:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        inputs.append(ci)
    custom.set_editor_property("inputs", inputs)
    mel.connect_material_expressions(uv, "", custom, "UV")
    mel.connect_material_expressions(flip_u, "", custom, "FlipU")
    mel.connect_material_expressions(flip_v, "", custom, "FlipV")
    mel.connect_material_expressions(swap, "", custom, "Swap")

    # Two reads of the same texture: the lines themselves, and a blurred copy (mip bias) for the frosted edge beside them.
    def cracks(bias, y):
        e = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -400, y)
        e.set_editor_property("parameter_name", "Cracks")
        e.set_editor_property("texture", tex("T_Glass_KitchenWindow_Cracks"))
        e.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_BIAS)
        e.set_editor_property("const_mip_value", bias)
        mel.connect_material_expressions(custom, "", e, "UVs")
        return e

    def combine(cls, a, a_out, b, x, y):
        e = mel.create_material_expression(m, cls, x, y)
        mel.connect_material_expressions(a, a_out, e, "A")
        mel.connect_material_expressions(b, "", e, "B")
        return e

    lines = cracks(0, 100)
    haze = cracks(3, 400)
    line_mask = combine(unreal.MaterialExpressionMultiply, lines, "A", scalar_param(m, "CrackOpacity", 1.6, -400, 300), -150, 200)
    haze_mask = combine(unreal.MaterialExpressionMultiply, haze, "A", scalar_param(m, "CrackHaze", 0.25, -400, 600), -150, 400)
    total = combine(unreal.MaterialExpressionAdd, line_mask, "", haze_mask, 0, 300)
    mask = mel.create_material_expression(m, unreal.MaterialExpressionSaturate, 120, 300)
    mel.connect_material_expressions(total, "", mask, "")

    # Broken glass only scatters the light that reaches it: pale in the torch beam, faint in the dark.
    tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, -150)
    tint.set_editor_property("parameter_name", "CrackTint")
    tint.set_editor_property("default_value", unreal.LinearColor(0.45, 0.49, 0.49, 1))
    base = combine(unreal.MaterialExpressionMultiply, lines, "RGB", tint, -150, -50)
    mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Baked bounce light barely reaches translucency. CrackAmbient stands in for it: keep it no brighter than the wall
    # around the window, or the cracks look as if they glow.
    # Opacity already fades it with the mask, so this only keeps it off the clean pane; thin, distant cracks keep theirs.
    gain = mel.create_material_expression(m, unreal.MaterialExpressionConstant, 120, 130)
    gain.set_editor_property("r", 8.0)
    on_crack = mel.create_material_expression(m, unreal.MaterialExpressionSaturate, 280, 80)
    mel.connect_material_expressions(combine(unreal.MaterialExpressionMultiply, mask, "", gain, 200, 80), "", on_crack, "")
    lift = combine(unreal.MaterialExpressionMultiply, base, "", on_crack, 360, 0)
    ambient = combine(unreal.MaterialExpressionMultiply, lift, "", scalar_param(m, "CrackAmbient", 1.0, 280, 130), 450, 0)
    mel.connect_material_property(ambient, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    opacity = combine(unreal.MaterialExpressionMax, mask, "", scalar_param(m, "PaneOpacity", 0.06, 0, 450), 280, 300)
    mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)

    # The clean pane is smooth; the fracture faces are rough.
    rough = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, 280, 550)
    mel.connect_material_expressions(scalar_param(m, "Roughness", 0.05, 0, 550), "", rough, "A")
    mel.connect_material_expressions(scalar_param(m, "CrackRoughness", 0.45, 0, 650), "", rough, "B")
    mel.connect_material_expressions(mask, "", rough, "Alpha")
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    return m


def build_backdrop_material():
    """M_AM_Backdrop: unlit HDRI for the dome outside the windows. Sampled by view direction, so it sits at infinity."""
    m = get_or_create("M_AM_Backdrop", ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    clear_graph(m)

    view = mel.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -900, 0)
    yaw = scalar_param(m, "YawDegrees", 0.0, -900, 120)
    direction = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -650, 0)
    direction.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    direction.set_editor_property("code",
        "float s, c;\n"
        "sincos(radians(Yaw), s, c);\n"
        "float3 d = -View;\n"
        "return float3(d.x * c + d.y * s, d.y * c - d.x * s, d.z);")
    inputs = []
    for n in ["View", "Yaw"]:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        inputs.append(ci)
    direction.set_editor_property("inputs", inputs)
    mel.connect_material_expressions(view, "", direction, "View")
    mel.connect_material_expressions(yaw, "", direction, "Yaw")

    t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameterCube, -400, 0)
    t.set_editor_property("parameter_name", "Sky")
    t.set_editor_property("texture", tex("T_HDRI_StreetNight"))
    t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_expressions(direction, "", t, "UVs")
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -150, 0)
    mel.connect_material_expressions(t, "RGB", mul, "A")
    mel.connect_material_expressions(scalar_param(m, "Brightness", 1.0, -400, 250), "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    return m


def instance(name, parent, vectors=None, scalars=None, textures=None):
    mi = get_or_create(name, ROOT + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for k, v in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1))
    for k, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (textures or {}).items():
        mel.set_material_instance_texture_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    return mi


def build_materials():
    surface = build_surface_material()
    decal = build_decal_material()
    glass = build_glass_material()
    mats = {
        "Wall_Kitchen": instance("MI_Wall_Kitchen", surface, {"BaseColor": (0.72, 0.70, 0.64)}, {"Roughness": 0.9}),
        "Wall_Hall": instance("MI_Wall_Hall", surface, {"BaseColor": (0.38, 0.43, 0.37)}, {"Roughness": 0.9}),
        "Floor_Tile": instance("MI_Floor_Tile", surface, {"BaseColor": (0.17, 0.16, 0.15)}, {"Roughness": 0.5}),
        "Floor_Oak": instance("MI_Floor_Oak", surface, {"BaseColor": (0.30, 0.17, 0.08)}, {"Roughness": 0.55}),
        "Ceiling": instance("MI_Ceiling", surface, {"BaseColor": (0.80, 0.80, 0.78)}, {"Roughness": 0.95}),
        "Furniture": instance("MI_Furniture", surface, {"BaseColor": (0.09, 0.12, 0.14)}, {"Roughness": 0.55}),
    }
    instance("MI_Brass", surface, {"BaseColor": (0.85, 0.62, 0.25)}, {"Roughness": 0.28, "Metallic": 1.0})
    instance("MI_Brass_Tarnished", surface, {"BaseColor": (0.33, 0.27, 0.15)}, {"Roughness": 0.7, "Metallic": 1.0})
    instance("MI_String_Red", surface, {"BaseColor": (0.75, 0.07, 0.04)}, {"Roughness": 0.6})
    instance("MI_Gunmetal", surface, {"BaseColor": (0.04, 0.04, 0.045)}, {"Roughness": 0.35, "Metallic": 0.9})
    for mi, t in [("MI_Defect_DrywallEntry", "T_Defect_DrywallEntry"), ("MI_Defect_DrywallExit", "T_Defect_DrywallExit"),
                  ("MI_Defect_PlasterCrater", "T_Defect_PlasterCrater"), ("MI_Defect_SteelHole", "T_Defect_SteelHole"),
                  ("MI_Decoy_PaintedHole", "T_Decoy_PaintedHole"), ("MI_Decoy_WallPlugs", "T_Decoy_WallPlugs"),
                  ("MI_Defect_Ricochet", "T_Defect_Ricochet")]:
        instance(mi, decal, textures={"Defect": tex(t)})
    # The pane is a plane turned upright: these two switches put the drawn holes on the evidence positions.
    mats["Glass"] = instance("MI_Glass_KitchenWindow", glass, scalars={"SwapUV": 1.0, "FlipV": 1.0},
                             textures={"Cracks": tex("T_Glass_KitchenWindow_Cracks")})
    # The HDRI is imported by hand (it is not in AftermathData), so a fresh clone may not have it.
    if eal.does_asset_exist(ROOT + "/Textures/T_HDRI_StreetNight"):
        instance("MI_Backdrop_StreetNight", build_backdrop_material(), scalars={"Brightness": 5.0, "YawDegrees": -134.0})
    log("Materials built")
    return mats


# ---------------------------------------------------------------- data assets
def build_libraries():
    """Surface library (how each material takes a bullet) and one firearm asset per gun in the case."""
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.AMSurfaceLibrary)
    lib = get_or_create("DA_SurfaceLibrary", ROOT + "/Data", unreal.AMSurfaceLibrary, f)
    if not lib.import_from_json_file(data_file("Data", "SurfaceProfiles.json")):
        raise RuntimeError("Surface library import failed - see the Output Log (LogAMSurfaces).")
    eal.save_loaded_asset(lib)

    guns = [
        ("DA_Firearm_Pistol9mm", "9 mm striker-fired pistol", "9mm", "9mm Luger", unreal.AMFirearmAction.SEMI_AUTO_PISTOL, 15, (19.0, 13.0, 3.0)),
        ("DA_Firearm_Revolver38", ".38 Special six-shot revolver", "38", ".38 Special", unreal.AMFirearmAction.REVOLVER, 6, (24.0, 14.0, 4.0)),
    ]
    for name, display, key, cal, action, cap, size in guns:
        f = unreal.DataAssetFactory()
        f.set_editor_property("data_asset_class", unreal.AMFirearmData)
        a = get_or_create(name, ROOT + "/Firearms", unreal.AMFirearmData, f)
        a.set_editor_property("display_name", unreal.Text(display))
        a.set_editor_property("weapon_key", key)
        a.set_editor_property("caliber", cal)
        a.set_editor_property("action", action)
        a.set_editor_property("capacity", cap)
        a.set_editor_property("placeholder_size_cm", unreal.Vector(*size))
        eal.save_loaded_asset(a)
    log("Surface library and firearm assets ready")


def build_case():
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.AMCaseData)
    case = get_or_create(CASE_NAME, ROOT + "/Cases", unreal.AMCaseData, factory)
    ok = case.import_from_json_file(data_file("Data", "Case_Kitchen0214.json"))
    if not ok:
        raise RuntimeError("Case JSON import failed - see the Output Log (LogAMCase).")
    eal.save_loaded_asset(case)
    log("Case asset imported")


def run():
    import_textures()
    build_materials()
    build_libraries()
    build_case()
    # Named folders, not ROOT: saving ROOT would also save an open level that has unsaved changes.
    for folder in ["Textures", "Materials", "Data", "Firearms", "Cases"]:
        eal.save_directory(ROOT + "/" + folder, only_if_is_dirty=True, recursive=True)
    log("Data assets done.")


if __name__ == "__main__":
    run()
