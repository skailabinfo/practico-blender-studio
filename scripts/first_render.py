"""Первый локальный кадр. Этот файл запускает doctor.py в отдельном Blender."""
from pathlib import Path
import re
import sys


def main():
    import bpy

    if not bpy.app.background:
        raise RuntimeError("Запускайте пример через scripts/doctor.py --demo.")
    root = Path(__file__).resolve().parents[1]
    sample = root / "examples/tennis/examples/shot.blend"
    if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != sample.resolve():
        raise RuntimeError("Ожидалась учебная сцена с мячом.")
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    if (out.parent != root / "outputs/first-run" or not re.fullmatch(r"v[0-9]{3,}", out.name)
            or not out.is_dir() or any(p.name != "blender.log" for p in out.iterdir())):
        raise RuntimeError("Требуется новая папка в outputs/first-run/.")
    scene = bpy.context.scene
    if not scene.camera or "Ball" not in scene.objects or not scene.frame_start <= 25 <= scene.frame_end:
        raise RuntimeError("Проверьте камеру, объект Ball и кадр 25 в учебной сцене.")
    scene.frame_set(25)
    scene.render.filepath = "//frames/"
    result = bpy.ops.wm.save_as_mainfile(filepath=str(out / "shot.blend"), copy=True)
    if "FINISHED" not in result:
        raise RuntimeError("Не удалось сохранить копию сцены.")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 352, 440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(out / "preview.png")
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError("Не удалось отрендерить первый кадр.")


if __name__ == "__main__":
    main()
