"""Shared by aftermath_build_data.py and aftermath_build_level.py. Not an entry point: running it does nothing."""
import os
import unreal

ROOT = "/Game/Aftermath"
CASE_NAME = "DA_Case_Kitchen0214"
DATA_DIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "AftermathData")

eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log("[Aftermath] " + msg)


def data_file(*parts):
    """Path of a file or folder in <Project>/AftermathData; raises if it is missing."""
    path = os.path.join(DATA_DIR, *parts)
    if not os.path.exists(path):
        raise RuntimeError("Missing %s - AftermathData is part of the Git repository, check your clone." % path)
    return path
