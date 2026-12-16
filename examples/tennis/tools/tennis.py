"""An original, editable animation fixture. Distances are stylized scene units."""
from math import cos, sin, pi, sqrt
import bpy
from mathutils import Vector

R = 0.89

def rgb(hexcode):
    def linear(v):
        n = v / 255.0
        return n / 12.92 if n <= 0.04045 else ((n + 0.055) / 1.055) ** 2.4
    return tuple(linear(int(hexcode[i:i+2],16)) for i in (0,2,4)) + (1.0,)

def material(name, tone, grain=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgb(tone)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = m.diffuse_color
    bsdf.inputs["Roughness"].default_value = 0.82
    if grain:
        noise = nodes.new("ShaderNodeTexNoise")
        coord = nodes.new("ShaderNodeTexCoord")
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 2.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.42
        bump.inputs["Distance"].default_value = 0.012
        link(coord.outputs["Object"], noise.inputs["Vector"])
        link(noise.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs["Normal"], bsdf.inputs["Normal"])
        if name == "Felt":
            bsdf.inputs["Sheen Weight"].default_value = 0.24
            bsdf.inputs["Sheen Tint"].default_value = (0.82, 1.0, 0.34, 1.0)
    return m

def box(name, where, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=where)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    o.data.materials.append(mat)
    return o

def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def light(name, xyz, size, energy, color):
    bpy.ops.object.light_add(type='AREA',location=xyz)
    lamp = bpy.context.object
    lamp.name = name
    lamp.data.shape = "DISK"
    lamp.data.size, lamp.data.energy, lamp.data.color = size, energy, color
    aim(lamp, (0,0,1.25))

def build(scene, spec):
    # This job always runs in a fresh background process, never in an artist's session.
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run through run.py in a new, empty background session")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    world = scene.world
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    background = world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.65,0.78,1,1)
    background.inputs['Strength'].default_value = 0.5
    floor = material("Court", spec["court"], 42)
    paint = material("Line", "F9F1DD")
    wall = material("Wall", "123747")
    coral = material("Coral","EE7048")
    box('Court', (0,0,-0.08), (40,40,0.16), floor)
    box('Sideline', (-1.52,0,0.001), (0.105,30,0.002), paint)
    box('Service line', (4.5,-1.05,0.0015), (11.94,0.1,0.002), paint)
    box('Beyond line', (-6.54,0,0.0005), (9.9,30,0.001), material('Apron','144456'))
    box('Back wall', (0,4.8,4), (32,0.15,8), wall)
    box('Board', (0,4.70,0.27), (32,0.1,0.54), coral)
    box('Band', (0,4.70,0.61), (32,0.10,0.055), paint)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=R)
    hero = bpy.context.object
    hero.name = "Ball"
    hero.data.materials.append(material("Felt", spec["felt"], 73))
    bpy.ops.object.shade_smooth()
    tube = bpy.data.curves.new("Seam curve",'CURVE')
    tube.dimensions = '3D'
    tube.bevel_depth, tube.bevel_resolution = 0.042, 3
    path = tube.splines.new("POLY")
    n = 300
    path.points.add(n-1)
    for i, p in enumerate(path.points):
        a = 2*pi*i/n
        lat = 0.88 * cos(2*a)
        p.co = (*((R-0.029) * Vector((cos(a)*cos(lat),sin(a)*cos(lat),sin(lat)))),1.0)
    path.use_cyclic_u = True
    seam = bpy.data.objects.new("Seam",tube)
    scene.collection.objects.link(seam)
    seam.data.materials.append(paint)
    seam.parent = hero
    seam.rotation_euler = (0.45,0.6,0.22)
    bpy.ops.object.camera_add(location=(5.0,-12,6.35))
    cam = scene.camera = bpy.context.object
    cam.name, cam.data.type, cam.data.ortho_scale = "ShotCam", "ORTHO", 6.1
    aim(cam, (0,0,2.04))
    light("Sunbox", (-1.25,-1.9,7.8), 1.9, 1010, (1,0.93,0.78))
    light("Edge", (2.1,2.9,5.85), 2.6, 465, (1,0.91,0.78))
    light("Bounce", (4,-4,2.0), 4, 175, (0.64,0.80,1))
    # One extra key closes the loop. Do not render that duplicate frame.
    count = spec["frames"]
    for f in range(1, count+2):
        phase = (f-1) / count
        from_hit = abs(phase - 0.5)*count
        flight = max(0,from_hit-1)/(count/2-1)
        clearance = spec["lift"] * (2*flight - flight*flight)
        k = 1 - spec["squash"]*max(0,1 - (from_hit/1.5)**2)
        hero.scale = (1/sqrt(k), 1/sqrt(k), k)
        hero.location = (0,0, R*k+clearance)
        hero.rotation_euler = (0, 0, 2*pi*spec["spin_turns"]*phase)
        for key in ('location','scale','rotation_euler'):
            hero.keyframe_insert(data_path=key, frame=f)
    scene.frame_set(1)
    return hero
