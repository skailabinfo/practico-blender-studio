#!/usr/bin/env python3
"""Локальная проверка комплекта Practico Blender Studio. Установка пакетов не нужна."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/tennis/examples/shot.blend"
DEMO = ROOT / "scripts/first_render.py"
AGENTS = ("art_director", "blender_artist", "visual_reviewer")


def blender_locations():
    """Проверяем приложения, которые часто не попадают в PATH графического клиента."""
    if sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            yield from root.glob("Blender*.app/Contents/MacOS/Blender")
            yield from root.glob("Blender*/Blender*.app/Contents/MacOS/Blender")
    elif sys.platform == "win32":
        for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)", "LOCALAPPDATA"):
            if os.environ.get(var):
                root = Path(os.environ[var])
                if var == "LOCALAPPDATA":
                    root /= "Programs"
                yield from root.glob("Blender Foundation/Blender */blender.exe")
                yield root / "Steam/steamapps/common/Blender/blender.exe"
    else:
        for root in (Path("/usr/local/bin"), Path("/usr/bin"), Path("/snap/bin"),
                     Path.home() / ".local/bin"):
            yield root / "blender"
        yield from Path("/opt").glob("blender*/blender")


def find_program(name):
    override = os.getenv(name.upper() + "_BIN")
    if name == "blender":
        override = override or os.getenv("BLENDER_EXE")
    if override:
        path = Path(override.strip().strip('"')).expanduser()
        if name == "blender" and path.suffix == ".app":
            path /= "Contents/MacOS/Blender"
        return shutil.which(str(path))
    found = shutil.which(name)
    if found:
        return found
    if name == "blender":
        candidates = sorted(blender_locations(), reverse=True,
                            key=lambda p: tuple(map(int, re.findall(r"\d+", str(p)))))
    else:
        candidates = [Path(p) / name for p in ("/opt/homebrew/bin", "/usr/local/bin")]
    return next((str(path) for path in candidates
                 if path.is_file() and os.access(path, os.X_OK)), None)


def check_program(name):
    path = find_program(name)
    if path:
        try:
            flag = "--version" if name == "blender" else "-version"
            answer = subprocess.run([path, flag], capture_output=True, check=True,
                                    timeout=25, text=True, encoding="utf-8", errors="replace")
            first = next(s for s in answer.stdout.splitlines() if s.lower().startswith(name))
            match = re.search(r"\d+\.\d+(?:\.\d+)?", first)
            print(f"  {name} {match.group() if match else first[:55]}  ({path})")
            if name == "blender" and match and not match.group().startswith("5.2."):
                print("  Навыки рассчитаны на Blender 5.2 LTS. Проверьте совместимость вашей версии.")
            return path
        except (OSError, subprocess.SubprocessError, StopIteration) as error:
            print(f"  Не удалось проверить {path}. {error}")
    if name == "blender":
        print("  Blender недоступен. Укажите путь к программе в BLENDER_BIN или BLENDER_EXE.")
    else:
        print(f"  {name} недоступен. Для проверки сцены и PNG он не нужен.")
    return None


def check_bundle():
    issues = []
    skills = ROOT / ".agents/skills"
    for label, prefix, wanted in (("Scenario", "scenario-blender-", 15), ("EL4CTEO", "blender-", 28)):
        files = sorted(skills.glob(prefix + "*/SKILL.md"))
        print(f"  {label} — {len(files)} из {wanted} навыков")
        if len(files) != wanted:
            issues.append(f"Проверьте папки {label} в .agents/skills/.")
        for path in files:
            name = re.search(r"^name:\s*([\w-]+)\s*$", path.read_text(encoding="utf-8"), re.M)
            if not name or name[1] != path.parent.name:
                issues.append(f"Проверьте имя навыка в {path.relative_to(ROOT)}.")
    dirname = ROOT / ".codex/agents"
    valid = 0
    for agent in AGENTS:
        path = dirname / (agent.replace("_", "-") + ".toml")
        try:
            text = path.read_text(encoding="utf-8")
            if sys.version_info >= (3, 11):
                import tomllib
                data = tomllib.loads(text)
            else:
                # В Python 3.10 нет tomllib. Проверяем поля в формате этих трёх профилей.
                data = dict(re.findall(r'^(\w+)\s*=\s*"([^"\n]+)"', text, re.M))
                inst = re.search(r'^developer_instructions\s*=\s*"""(.+?)"""', text, re.M | re.S)
                data["developer_instructions"] = inst[1] if inst else ""
            if data.get("name") != agent or any(
                not isinstance(data.get(k), str) or not data[k].strip()
                for k in ("description", "developer_instructions")
            ):
                raise ValueError("ошибка в имени или инструкциях")
            valid += 1
        except (OSError, ValueError) as e:
            issues.append(f"Проверьте {path.relative_to(ROOT)}. {e}")
    print(f"  Профили субагентов — {valid} из {len(AGENTS)}")
    for path in (ROOT / "AGENTS.md", DEMO, SAMPLE):
        if not path.is_file() or path.stat().st_size == 0:
            issues.append(f"Нет файла {path.relative_to(ROOT)}.")
    return issues


def check_hashes():
    manifest = ROOT / "skills.lock.json"
    if not manifest.exists():
        print("  skills.lock.json отсутствует. Проверка SHA-256 пропущена.")
        return []
    data = json.loads(manifest.read_text(encoding="utf-8"))
    files = data.get("files") if isinstance(data, dict) else None
    if not isinstance(files, dict) or not files:
        return ["В skills.lock.json отсутствует список files."]
    bad = []
    for relative, expected in files.items():
        path = ROOT / relative
        if (not path.resolve().is_relative_to(ROOT) or not path.is_file()
                or not isinstance(expected, str)
                or hashlib.sha256(path.read_bytes()).hexdigest() != expected.lower()):
            bad.append(relative)
    print(f"  SHA-256 совпал для {len(files) - len(bad)} из {len(files)} файлов.")
    return [f"Отсутствует или изменён файл {p}." for p in bad]


def render_demo(blender):
    parent = ROOT / "outputs/first-run"
    if not parent.resolve().is_relative_to(ROOT):
        raise ValueError("Папка outputs/first-run должна находиться в проекте.")
    parent.mkdir(parents=True, exist_ok=True)
    version = 1
    while True:
        out = parent / f"v{version:03d}"
        try:
            out.mkdir()
            break
        except FileExistsError:
            version += 1
    log = out / "blender.log"
    print("Рендер кадра 25 в отдельном процессе Blender…", flush=True)
    cmd = [blender, "--background", "--factory-startup", "--disable-autoexec",
           "--python-exit-code", "1", str(SAMPLE), "--python", str(DEMO), "--", str(out)]
    with log.open("xb") as handle:
        proc = subprocess.run(cmd, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    image, scene = out / "preview.png", out / "shot.blend"
    if (proc.returncode or not image.is_file() or not scene.is_file()
            or scene.stat().st_size == 0 or not image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValueError(f"Blender не собрал пример. Подробности в {log}")
    print(f"Кадр 25 — {image}\nКопия сцены — {scene}")


def main():
    cli = argparse.ArgumentParser(description=__doc__, add_help=False)
    cli.add_argument("-h", "--help", action="help", help="показать справку")
    cli.add_argument("--demo", action="store_true", help="создать PNG и копию учебной сцены")
    args = cli.parse_args()
    print(f"Practico Blender Studio · Python {sys.version.split()[0]}")
    if sys.version_info < (3, 10):
        print("Установите Python 3.10 или новее.")
        return 1
    issues = check_bundle() + check_hashes()
    blender = check_program("blender")
    check_program("ffmpeg")
    check_program("ffprobe")
    print("Связь с открытым Blender проверяется отдельно в Codex через scenario-blender.")
    if issues:
        for issue in issues[:8]:
            print("  " + issue)
        if len(issues) > 8:
            print(f"  Ещё замечаний — {len(issues)-8}.")
        print("Проверьте, полностью ли распакован исходный архив.")
    if issues or not blender:
        return 1
    if args.demo:
        render_demo(blender)
    print("Проект и Blender доступны. Профили проверены по файлам.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Проверка не завершена. {exc}", file=sys.stderr)
        raise SystemExit(1)
