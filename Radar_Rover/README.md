# R-04 radar autonomy research rover

The supplied blueprint was used for the visual proportions, radar enclosure,
gimbal, rugged tires, exposed mechanical frame and laboratory equipment finish.
The written requirement takes precedence over its six-wheel illustration:
this rover has **four independently suspended wheels**.

## Deliverables

| File | Purpose |
|---|---|
| `R04_Radar_Rover.blend` | Editable assembled model, studio, materials, cameras and controls |
| `R04_Radar_Rover_Exploded.blend` | Same model saved in the exploded presentation configuration |
| `R04_Radar_Rover_Web.glb` | Compact website model; Draco compression; studio excluded |
| `R04_Radar_Rover.glb` | Standard uncompressed GLB for viewers without a Draco decoder |
| `R04_Hero.png` | Assembled studio render, 1800 × 1440 |
| `R04_Exploded.png` | Separated radar, shell, computing trays and battery, 1600 × 1800 |
| `R04_Radar_Detail.png` | Close-up of the radar's rear mechanics, 1600 × 1280 |
| `Model_Report.json` | Measured envelope, component counts and export sizes |
| `build_rover.py` | Deterministic source for recreating the geometry |
| `render_presentation.py` | Final presentation render script |

## Scale and orientation

Blender coordinates and GLB dimensions are in **metres**; Blender's UI shows
millimetres. Front is **−X**, lateral is Y, up is Z. GLB uses the normal glTF
Y-up coordinate conversion.

- Overall nominal envelope: **600 × 400 × 450 mm** in the assembled pose.
- Wheels: **150 mm** nominal diameter, four wheels.
- Wheelbase: **380 mm**, at X = −190 and +190 mm.
- Chassis skid ground clearance: **80 mm**.
- Radar pose shown: **18° elevation** and **0° azimuth**.

## Blender controls

Select **`R04_Controls`**, then open **Object Properties → Custom Properties**.

| Property | Operation |
|---|---|
| `Explode` | 0 assembled; 1 lifts the radar, cover and antenna bank, electronic modules and battery, and spreads the wheels |
| `Radar_Azimuth_deg` | Rotates the bearing and entire upper radar assembly |
| `Radar_Elevation_deg` | Tilts the panel; the tracking linear actuator follows the moving clevis |

The radar pivot sits behind the sealed panel. Suspension, electronic modules,
fasteners, vents, optics and cable routes are individual named components.
The main chassis, AI computer, battery, radar panel, radar gimbal, suspension
system and FL/FR/RL/RR wheel assemblies use the requested names.

The Outliner uses numbered collections. `99 | Blueprint` contains the packed
reference image, hidden by default. Fonts and the material normal map are packed
into the Blender files. `START_HERE | R04 laboratory rover` is also embedded in
the Text Editor.

### Turntable

Render frames **1–240**, **24 fps**, for a **10-second** full revolution. The root
has linear Z rotation. Frame 241 is the duplicate endpoint at 360° and is excluded
from the render range for a seamless loop.

Available cameras are `Camera_Hero`, `Camera_Radar_Detail`, `Camera_Exploded`,
`Camera_Engineering_Front`, and `Camera_Engineering_Side`.
Use `Camera_Exploded` with `Explode = 1`.

## Website use

Prefer **`R04_Radar_Rover_Web.glb`** with a viewer that supports
`KHR_draco_mesh_compression`. Use the ordinary GLB when no decoder is available.
Both exports preserve named module roots, materials, the blue emissive indicators,
and the packed microfinish normal map. Small static surfaces are combined by
assembly and material to reduce draw calls. The editable Blender model retains
the separate detail objects.

The GLBs contain the **assembled static pose**. They omit the studio, lights,
cameras and Blender property drivers. Apply the website's turntable rotation to
the imported model root. The native Blender files contain the interactive
exploded and radar controls.

## Recreate

The build and render scripts target the installed **Blender 5.2.1 LTS** and use
only Blender's Python runtime, math utilities and NumPy. Run `build_rover.py` in
a fresh background Blender session; then run `render_presentation.py` with the
generated assembly file open. The initial render uses 40 samples; final portfolio
stills use 112 samples with adaptive sampling and denoising.
