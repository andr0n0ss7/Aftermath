# Aftermath: notes for Claude

First-person forensic shooting reconstruction in Unreal Engine 5.6.1 (C++). The player reads bullet defects,
ricochets, glass, cartridge cases and firearms, runs strings, places shooters and files a scored report.

## Hard rules

- **Engine 5.6.1**, MSVC **14.38.33130** (pinned in `%APPDATA%\Unreal Engine\UnrealBuildTool\BuildConfiguration.xml`).
  Do not upgrade the engine or compiler.
- **Low-end target:** 4-core i5, 16 GB RAM, 4 GB GPU, 1080p 60 fps on Medium. **DirectX 11 must keep working.**
  Baked Lightmass lighting, Stationary room lights, the flashlight is the only dynamic light. Lumen, Nanite,
  Virtual Shadow Maps, ray tracing, distance fields and virtual textures stay off. See `Docs/PERFORMANCE_BUDGETS.md`.
- **No real-world procedure teaching.** Evidence handling stays simple: one Collect (bag and tag) action, the lab,
  digging a bullet out with a knife. No penalties for handling order, no strictness setting.
- Decoys are optional per case (0–3), never overdone.
- Firearms use generic names and no logos (`Docs/FIREARMS_PIPELINE.md`).
- Third-party or purchased assets must not be committed if the repository is public.

## Layout

- `Plugins/AftermathCore/Source`: all game logic (case data, ballistics, evidence actor, case subsystem and scoring,
  investigator, debug HUD, strings, firearm and surface data).
- `Plugins/AftermathCore/Content/Python/aftermath_build_data.py`: builds textures, materials, surface library, firearm and case
  data. Overwrites hand edits to those assets; never touches a level. For JSON changes use *Reimport From Json* instead.
- `Plugins/AftermathCore/Content/Python/aftermath_build_level.py`: builds the Kitchen level. Refuses if the level exists unless
  given `--force`, which rebuilds every actor in the `Aftermath/` outliner folders (Blockout, Lighting, Gameplay).
  **Do not force it on a level that has been hand-polished.**
- `AftermathData/Data`: case JSON (ground truth), level blockout JSON, `SurfaceProfiles.json`.
- `AftermathData/Textures`: defect decals and glass masks (plain git, not LFS: the cloud proxy blocks LFS uploads).
- Coordinates in the JSON are metres, y up: UE X = x*100, Y = z*100, Z = y*100 (cm).

## Working in the editor (ue-mcp)

- The user commits before each session so `git restore .` can undo editor changes. Remind them if they haven't.
- Keep evidence surfaces where the blockout put them: evidence positions come from the case JSON.
- Materials are instances of the few master materials (`M_AM_Surface`, `M_AM_Decal`, `M_AM_Glass`); textures are
  Base Colour, Normal and ORM. Texel density about 512 px/m, 1024 px/m on surfaces inspected up close.
- `M_AM_Surface`: to use a texture, set `BaseColor`, `Normal` or `ORM` on the instance **and** tick `UseBaseColorTexture`,
  `UseNormalTexture` or `UseORMTexture`. Unticked maps cost nothing and fall back to the colour, Roughness and Metallic
  parameters. `UVTiling` scales all three. `UseGrime` adds `GrimeMask` (white = dirty) with its own tiling, colour and amount.
  Import ORM and grime masks as Masks (no sRGB). Change the graph in `aftermath_build_data.py`, not in the editor.
- After visual changes check `stat unit` on Medium and keep under the budgets.
- Close the editor before committing.

## Git

- Commit author: `grgjan <andr0n0ss7@users.noreply.github.com>`.
- LFS for `.uasset`, `.umap` and images (except `AftermathData/Textures/*.png`).
