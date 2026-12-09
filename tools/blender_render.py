"""Studio product shot of printed parts, rendered in Blender (Cycles) without opening its window.

    python blender_render.py part.stl --out part.png
    python blender_render.py body.stl:#c8843f icing.stl:#f4f1ea eyes.stl:#141414 --out cookie.png
    python blender_render.py part.3mf --colors "#2b6cb0,#f6ad55" --azimuth 35 --elevation 30
    python blender_render.py part.stl --preview            # fast: half size, few samples
    python blender_render.py part.stl --transparent --size 1200x1200

Run it with plain Python: it starts Blender in the background with this same file
(Blender 4.x from Program Files, or set BLENDER to blender.exe).

Each input is an STL or 3MF in mm, with an optional ":#rrggbb" colour. A 3MF gives one object
per build item; --colors assigns colours to objects in order. Parts stay where the files put
them, so per-colour STLs exported from one .scad line up as they print.

The material is matte-satin plastic with faint 0.2 mm layer lines along Z (turn off with
--layer-height 0). Camera framing is automatic from the bounding box; set the angle with
--azimuth (degrees, 0 = from the front / -Y, positive turns toward +X) and --elevation.
Good for checking how a design reads and for listing images (MakerWorld etc.).
"""
import math
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

try:
    import bpy
    import bmesh
    from mathutils import Vector
except ImportError:
    bpy = None

MM = 0.001                 # the scene is in metres; meshes are in mm
PALETTE = ['#e8b84a', '#2b6cb0', '#c53030', '#2f855a', '#f4f1ea', '#1a1a1a', '#805ad5', '#dd6b20']


# ---- outside Blender: find it and run this file in it -----------------------------------------

def find_blender():
    if os.environ.get('BLENDER'):
        return os.environ['BLENDER']
    root = Path(r'C:\Program Files\Blender Foundation')
    found = sorted(root.glob('Blender */blender.exe'),
                   key=lambda p: [int(n) for n in p.parent.name.split()[1].split('.') if n.isdigit()])
    return str(found[-1]) if found else 'blender'


def launch():
    if '-h' in sys.argv or '--help' in sys.argv or len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    cmd = [find_blender(), '--background', '--factory-startup', '--python', str(Path(__file__).resolve()),
           '--'] + sys.argv[1:]
    p = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    lines = (p.stdout + p.stderr).splitlines()
    shown = [ln for ln in lines if ln.startswith(('RENDER', 'ERROR', 'Traceback', '  File', 'Error'))
             or 'Error' in ln]
    print('\n'.join(shown) if shown else '\n'.join(lines[-15:]))
    sys.exit(p.returncode)


# ---- inside Blender ---------------------------------------------------------------------------

def parse_args():
    import argparse
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(prog='blender_render.py')
    ap.add_argument('inputs', nargs='+')
    ap.add_argument('--out', default=None)
    ap.add_argument('--colors', default='')
    ap.add_argument('--size', default='1600x1200')
    ap.add_argument('--samples', type=int, default=256)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--azimuth', type=float, default=-35.0)
    ap.add_argument('--elevation', type=float, default=28.0)
    ap.add_argument('--lens', type=float, default=70.0)
    ap.add_argument('--layer-height', type=float, default=0.2)
    ap.add_argument('--background', default='#e9e9e7')
    ap.add_argument('--transparent', action='store_true')
    ap.add_argument('--exposure', type=float, default=1.0, help='light power multiplier')
    return ap.parse_args(argv)


def hex_rgb(h):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def read_meshes(path):
    """[(name, verts Nx3 mm, faces Mx3)] for an STL or 3MF."""
    sys.path.insert(0, str(HERE))
    sys.dont_write_bytecode = True      # keep __pycache__ out of the skill folder
    import mesh_check
    p = str(path).lower()
    items = mesh_check.load_3mf(path) if p.endswith('.3mf') else [mesh_check.load_stl(path)]
    out = []
    for i, tri in enumerate(items):
        V, F = mesh_check.weld(tri)
        out.append((f'{Path(path).stem}_{i}' if len(items) > 1 else Path(path).stem, V, F))
    return out


def plastic(name, rgb, layer_h):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = 0.42
    b.inputs['Specular IOR Level'].default_value = 0.45
    b.inputs['Subsurface Weight'].default_value = 0.08
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.9, 0.75)
    b.inputs['Subsurface Scale'].default_value = 0.5 * MM
    if layer_h > 0:
        coord = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(coord.outputs['Object'], sep.inputs[0])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = 2 * math.pi / (layer_h * MM)
        nt.links.new(sep.outputs['Z'], mul.inputs[0])
        sin = nt.nodes.new('ShaderNodeMath'); sin.operation = 'SINE'
        nt.links.new(mul.outputs[0], sin.inputs[0])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.10
        bump.inputs['Distance'].default_value = 0.02 * MM
        nt.links.new(sin.outputs[0], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def add_mesh(name, V, F, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata((V * MM).tolist(), [], F.tolist())
    me.validate()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    # shade smooth where faces meet at under 30 deg, flat elsewhere (keeps edges crisp)
    bm = bmesh.new(); bm.from_mesh(me)
    # zero-area slivers (CSG leftovers, e.g. where roof() surfaces meet at a corner) have no
    # proper normal: with smooth shading they spoil the vertex normal and render a dark speck
    bmesh.ops.dissolve_degenerate(bm, dist=0.0005 * MM, edges=bm.edges[:])
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(30))
    bm.to_mesh(me); bm.free()
    return ob


def area_light(name, loc, target, power, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy, ld.size, ld.color = power, size, color
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def setup_cycles(sc, samples):
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = 'GPU'
            break
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False


def main():
    a = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    colors = [c.strip() for c in a.colors.split(',') if c.strip()]
    objs, k = [], 0
    for spec in a.inputs:
        path, col = spec.rsplit(':#', 1) if ':#' in spec else (spec, '')   # C:/x.stl:#fff is fine
        for name, V, F in read_meshes(path):
            c = ('#' + col) if col else (colors[k] if k < len(colors) else PALETTE[k % len(PALETTE)])
            objs.append(add_mesh(name, V, F, plastic(f'plastic_{k}', hex_rgb(c), a.layer_height)))
            k += 1

    lo = Vector((min(v[i] for o in objs for v in o.bound_box) for i in range(3)))
    hi = Vector((max(v[i] for o in objs for v in o.bound_box) for i in range(3)))
    centre, size = (lo + hi) / 2, hi - lo
    radius = max(size.length / 2, 1 * MM)

    # floor: a large matte plane just under the parts (shadows ground them)
    bg = hex_rgb(a.background)
    bpy.ops.mesh.primitive_plane_add(size=radius * 40, location=(centre.x, centre.y, lo.z - 0.0001))
    floor = bpy.context.active_object
    fm = bpy.data.materials.new('floor'); fm.use_nodes = True
    fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*bg, 1)
    fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    floor.data.materials.append(fm)
    if a.transparent:
        floor.is_shadow_catcher = True

    world = bpy.data.worlds.new('studio'); world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (*bg, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.03 * a.exposure
    sc.world = world

    # camera
    az, el = math.radians(a.azimuth), math.radians(a.elevation)
    cam_d = bpy.data.cameras.new('cam')
    cam_d.lens, cam_d.sensor_width = a.lens, 36
    w, h = (int(x) for x in a.size.lower().split('x'))
    fov = 2 * math.atan(18 / a.lens) if w >= h else 2 * math.atan(18 * w / h / a.lens)
    dist = radius / math.sin(fov / 2) * 1.0
    cam_d.clip_start, cam_d.clip_end = dist / 100, dist * 10
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    dirv = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = centre + dirv * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam

    # three-point lighting; distances scale with the part, so power scales with distance squared
    # (key light about 20 W at 1 m: calibrated so mid colours render true under AgX)
    r = radius
    area_light('key', centre + Vector((-3 * r, -3 * r, 4 * r)), centre, 600 * r * r * a.exposure, 2.5 * r)
    area_light('fill', centre + Vector((4 * r, -2 * r, 1.5 * r)), centre, 170 * r * r * a.exposure, 4 * r)
    area_light('rim', centre + Vector((1 * r, 4 * r, 3 * r)), centre, 400 * r * r * a.exposure, 2 * r)

    setup_cycles(sc, 48 if a.preview else a.samples)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 50 if a.preview else 100
    sc.render.film_transparent = a.transparent
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA' if a.transparent else 'RGB'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'

    out = Path(a.out).resolve() if a.out else Path(a.inputs[0].split(':#')[0]).with_suffix('.png').resolve()
    sc.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print(f'RENDER {out}  ({sc.render.resolution_x * sc.render.resolution_percentage // 100}x'
          f'{sc.render.resolution_y * sc.render.resolution_percentage // 100}, '
          f'{sc.cycles.samples} samples, {sc.cycles.device})')


if __name__ == '__main__':
    if bpy is None:
        launch()
    else:
        main()
