"""Run only via Blender. Inspect every evaluated pose before writing any frames."""
from pathlib import Path
import sys, json, itertools
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tennis import build, R

def inspect(scene, hero, spec):
    samples = []
    problems = []
    for f in range(1, spec['frames']+2):
        scene.frame_set(f)
        x,y,z = hero.matrix_world.translation
        sx,sy,sz = hero.matrix_world.to_scale()
        bottom = z-R*sz
        if bottom < -0.001:
            problems.append(f"Floor penetration at {f}")
        # Support extents of a vertical, axially symmetric ellipsoid in camera space.
        center = world_to_camera_view(scene, scene.camera, Vector((x,y,z)))
        ratio = scene.render.resolution_x / scene.render.resolution_y
        w = scene.camera.data.ortho_scale * min(1.0, ratio)
        h = scene.camera.data.ortho_scale * min(1.0, 1/ratio)
        up = scene.camera.matrix_world.to_3x3().col[1]
        dx = (R+0.015)*sx/w
        dy = (R+0.015)*((1-up.z**2)*sy**2 + (up.z*sz)**2)**0.5 / h
        if center.z <= 0 or min(center.x-dx,1-center.x-dx,center.y-dy,1-center.y-dy)<0.015:
            problems.append(f"Ball outside safe frame at {f}")
        samples.append([f,round(z,5),round(bottom,5)])
        if f==1:
            start = hero.matrix_world.copy()
    if max(abs(a-b) for a,b in zip(itertools.chain(*start),itertools.chain(*hero.matrix_world)))>1e-4:
        problems.append("Loop discontinuity")
    if abs(samples[spec['frames']//2][2])>0.001:
        problems.append("Missed floor contact")
    if abs(max(v[2] for v in samples)-min(v[2] for v in samples)-spec['lift'])>0.002:
        problems.append("Wrong bounce height")
    scene.frame_set(1)
    return dict(passed=not problems, errors=problems, columns=["frame","z","clearance"], samples=samples)

def main():
    src, dest, mode, addon = sys.argv[sys.argv.index('--')+1:]
    spec = json.loads(Path(src).read_text(encoding='utf8'))
    out = Path(dest)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, spec['frames']
    scene.render.fps, scene.render.fps_base = spec['fps'], 1.0
    preset = spec['final' if mode=='final' else 'preview']
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = preset['samples']
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = preset.get('denoise', False)
    scene.cycles.seed = 42
    scene.render.resolution_x,scene.render.resolution_y = preset['width'],preset['height']
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = '//frames/'
    hero = build(scene,spec)
    report = inspect(scene,hero,spec)
    report.update(blender=bpy.app.version_string, id=spec['id'], mode=mode)
    if addon != '-':
        sys.path.insert(0,addon)
        import bx_anim
        frames = list(range(1,spec['frames']+1))
        report['scenario_motion'] = bx_anim.motion_report(bx_anim.sample_world(hero,frames),frames)
    (out/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    if not report['passed']:
        raise ValueError(report['errors'])
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'shot.blend'), compress=True)
    frames = range(1,spec['frames']+1)
    if mode == 'stills':
        frames = [1,1+spec['frames']//4,1+spec['frames']//2,1+3*spec['frames']//4,spec['frames']]
    if mode == 'check':
        return
    scene.render.use_persistent_data = True
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = str(out/'frames'/f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    main()
