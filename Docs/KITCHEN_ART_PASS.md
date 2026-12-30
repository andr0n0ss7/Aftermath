# Kitchen 02:14: art pass plan

Agreed from the greybox screenshots of 30 Dec 2026. Work top to bottom; check `stat unit` on Medium after each
section and commit after each. Evidence positions come from the case JSON: never move a surface that carries a trace
(hall wall, fridge door, window pane, worktop, floor by the window).

Priorities: **P1** sets the look, do first. **P2** dressing. **P3** later or nice to have.

## 1. Lighting and exposure (P1)

The greybox is lit like an office at noon, so the flashlight is useless. Target: a dark flat at 3 a.m., readable but
dim, where the flashlight beam clearly matters.

| Light | Mobility | Setting |
| --- | --- | --- |
| Kitchen ceiling light | Stationary | **Off** as found (switch can be added later). Keep the fixture mesh |
| Cooker hood light | Stationary | On, 2700 K, low (about 150 lm), small attenuation radius: a warm pool on the hob and worktop |
| Hallway ceiling light | Stationary | On, 3000 K, dim (about 300 lm): the light the investigator walks in from |
| Streetlight through the window | Static spot outside | 2200 K sodium orange, about 400 lm, aimed through the window onto the island and floor, not the side wall |
| Night fill | Sky light, Static | Very low, slightly blue, so dark corners are not pure black |
| Flashlight | Movable | `BP_Investigator`: 280 lm, cones 14°/30°, Narrow1000 IES profile, inverse-square close-range dimmer (DimMinLumens floor) |

- **Exposure:** Post Process Volume (unbound) → Exposure → Metering Mode **Manual**, Apply Physical Camera Exposure
  **off**, then tune Exposure Compensation until the room reads dim and the flashlight spot is clearly brighter.
- Lightmass Importance Volume around the flat. Lightmap resolution: walls and floors 128, cabinets 64, small props 32.
- World Settings → Lightmass: Indirect Lighting Quality 2 and Smoothness 1 for final bakes; Preview quality while iterating.
- Post: SSAO on, vignette 0.3, film grain low, bloom low, motion blur off.

## 2. Room shell (P1)

| Item | Now | Target |
| --- | --- | --- |
| Walls | Flat colour boxes | Same boxes, textured: painted plaster, slightly off-white, grime near floor and switches |
| Doorways | Bare openings | Architraves (simple wood frame, painted), hallway door leaf with handle, half open |
| Skirting | Flat strip | Profiled skirting, painted, scuffed |
| Kitchen floor | Grey plane | Ceramic floor tile 30×30 or 60×60 cm, grey-beige, visible grout |
| Hall floor | Orange plane | Oak laminate |
| Ceiling | Flat white | Painted plaster, ceiling rose or simple fitting |
| Window | Frame + black void | Proper frame and sill (white PVC), see section 5 for the exterior |
| Splashback | None | Tiles between worktop and wall cabinets (white metro tile) |

## 3. Materials and textures (P1)

All are instances of `M_AM_Surface` (Base Colour, Normal, ORM, UV tiling, grime). Free CC0 sources:
[Poly Haven](https://polyhaven.com/textures) and [ambientCG](https://ambientcg.com). Download the 1K or 2K set,
import Normal as Normal map, ORM/AO-Rough-Metal as Masks (no sRGB).

| Material instance | Search terms | Size | Texel target |
| --- | --- | --- | --- |
| MI_Wall_Plaster | "painted plaster", "white plaster" | 1K | 512 px/m |
| MI_Ceiling | same as walls, lighter tint | 1K | 512 px/m |
| MI_Floor_Tile | "floor tiles", "ceramic tiles" | 1K | 512 px/m |
| MI_Floor_Oak | "laminate floor", "wood floor" | 1K | 512 px/m |
| MI_Splashback | "white tiles", "subway tiles" | 1K | 1024 px/m |
| MI_Worktop_Stone | "granite", "marble", dark speckled stone | 2K | 1024 px/m (inspected up close, carries the ricochet) |
| MI_Cabinet_Fronts | painted MDF, matte, one colour (sage green or off-white) | 512 or plain colour + roughness | |
| MI_Steel_Brushed | "brushed metal" (fridge door, hood) | 1K | 1024 px/m (fridge carries a trace) |
| MI_Wood_Painted | frames, skirting, door | 512 | |

## 4. Props (P1 = evidence and big furniture, P2 = dressing)

Prefer **one coherent kitchen pack** from Fab (search "kitchen", "apartment interior", "modern kitchen"; check the
licence and that it is not Nanite-only) over many mismatched single items. Import into a scratch project, then
Migrate only what is used into `Content/Aftermath/Environment/`.

**Kitchen**

| Prop | Priority | Note |
| --- | --- | --- |
| Fridge-freezer, tall, steel | P1 | Evidence E06: door face must stay where the blockout fridge face is |
| Wall clock | P1 | Evidence: the grey disc on the floor. Face texture generated (section 6) |
| Base and wall cabinets with handles, plinth | P1 | Replace the blue-grey boxes in place |
| Induction hob, cooker hood with light | P1 | The hob outline already exists on the worktop |
| Sink with tap, draining board | P1 | Under or beside the window |
| Island with overhang, two bar stools (one knocked over) | P1 | Story prop |
| Ceiling light fitting, switches, sockets | P2 | |
| Kettle, toaster, microwave | P2 | |
| Dish rack with plates, tea towel, cutting board, knife block | P2 | |
| Broken mug on the floor, phone on the floor | P2 | Story props, no score |
| Bin, radiator under the window, blind or curtain | P2 | |
| Plant, fruit bowl, fridge magnets and notes | P3 | |

**Hallway**

| Prop | Priority | Note |
| --- | --- | --- |
| Front door with frame, door mat | P1 | Police tape across it (section 6) |
| Ceiling lamp | P1 | The hallway light source |
| Coat hooks with jackets, shoes | P2 | |
| Shoe cabinet, mirror, framed pictures | P2 | |

**Crime-scene layer**

| Prop | Priority | Note |
| --- | --- | --- |
| Numbered evidence marker tents | P1 | Replace the current marker placeholder; numbers generated |
| L-shaped scale ruler beside marked items | P2 | Texture generated |
| Investigator kit case on the hall floor | P2 | |
| Police tape across the front door | P1 | Texture generated, flutter in the material |

## 5. Window exterior (P1)

No more black void. Agreed approach (30 Dec): a **night street HDRI** (CC0, Poly Haven, taken from street level or a
low first floor, no readable real signage) at **2K**, used twice:

- **Backdrop:** shown on a large unlit dome or sphere around the flat (the HDRI Backdrop plugin or a simple inverted
  sphere with an unlit material). Costs one mesh and one texture; seen only through the window.
- **Lighting:** the same HDRI as the Static sky light's Specified Cubemap, at low intensity, so the fill through the
  window matches what the player sees. Baked, so no runtime cost.

Optionally one street lamp mesh just outside the window for parallax, its head emissive and aligned with the
streetlight spot. The window glass (`M_AM_Glass`) must stay see-through with the crack decals visible.

## 6. Generated in code (Claude here or Claude Code)

- Clock face (hands stopped at the time the case needs), evidence marker numbers 1–30, police tape
  ("POLICE LINE – DO NOT CROSS", no force name), scale ruler, evidence bag label.
- Grime masks: floor-edge dirt, switch-plate smudges, water stain under the sink.
- Fingerprint and smudge decals for the fridge door and the window.
- Defect decals for any new surface a trace lands on (entry, exit, ricochet).

## 7. Sound (P2)

Fridge hum (loop, attenuated), clock tick (only if the clock still runs), distant traffic outside the window,
footsteps per surface (tile, laminate, mat), flashlight click, camera shutter on mark, evidence bag rustle.
Sources: Sonniss GDC bundles (royalty-free), Freesound (CC0 or CC-BY only; credit CC-BY authors).

## Order of work in Claude Code

1. Lighting and exposure (section 1), build lighting, screenshot.
2. Shell materials (sections 2–3), build lighting, screenshot.
3. Evidence props and furniture (P1 props), checking every trace still sits on its surface while playing.
4. Window exterior.
5. Crime-scene layer and generated textures.
6. P2 dressing and sound.
