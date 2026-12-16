"""Rebuild one shot in a clean Blender process. Standard Python, no pip dependencies."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def find_program(env, name, mac=None):
    diagnostics = ROOT.parent.parent / "scripts"
    if (diagnostics / "doctor.py").is_file() and (ROOT.parent.parent / "skills.lock.json").is_file():
        sys.path.insert(0, str(diagnostics))
        from doctor import find_program as project_program
        value = project_program(name)
    else:
        value = os.getenv(env) or shutil.which(name)
    if not value and mac and Path(mac).is_file():
        value = mac
    if not value:
        raise SystemExit(f"Cannot find {name}. Set {env} to the full executable path.")
    return value

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check","stills","preview","final"], nargs="?", default="preview")
    parser.add_argument("--shot",default="SH010",help="identifier in shots/")
    parser.add_argument("--scenario",action="store_true",help="use the included Scenario animation checks")
    a = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,54}",a.shot):
        parser.error("Invalid shot ID")
    src = ROOT / "shots" / (a.shot + ".json")
    spec = json.loads(src.read_text(encoding="utf-8"))
    n = spec["frames"]
    if spec["id"] != a.shot or type(n) is not int or n < 8 or n%4 or type(spec["fps"]) is not int or not (1 <= spec["fps"] <= 120):
        parser.error("ID must match filename, frames >= 8 and a multiple of four, fps 1..120")
    if not (0 <= spec["squash"] < 0.45 and spec["lift"] > 0 and type(spec["spin_turns"]) is int):
        parser.error("Invalid squash, lift or spin_turns")
    settings = spec["final" if a.mode == "final" else "preview"]
    if any(type(settings[k]) is not int or settings[k] <= 0 for k in ("width","height","samples")) or any(settings[k]%2 for k in ("width","height")):
        parser.error("Positive integer settings and even dimensions required")
    blender = find_program("BLENDER_BIN","blender","/Applications/Blender.app/Contents/MacOS/Blender")
    video = a.mode in ("preview","final")
    if a.mode != "check":
        ff = find_program("FFMPEG_BIN","ffmpeg")
    if video:
        probe = find_program("FFPROBE_BIN","ffprobe")
    addon = ROOT.parent.parent/".agents/skills/scenario-blender-animation/scripts"
    if a.scenario and not (addon/"bx_anim.py").is_file():
        parser.error("Missing scenario-blender-animation. Check the full project with scripts/doctor.py.")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    out = ROOT/"out"/a.shot/(stamp+"_"+a.mode)
    frames = out/"frames"
    frames.mkdir(parents=True)
    print(f"Output: {out}",flush=True)
    shutil.copyfile(src,out/"shot.json")
    files = [src, ROOT/"run.py",ROOT/"tools/build.py",ROOT/"tools/tennis.py"]
    if a.scenario:
        files.append(addon/"bx_anim.py")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (out/"inputs.json").write_text(json.dumps(hashes,indent=2),encoding="utf8")
    cmd = [blender,"--background","--factory-startup","--disable-autoexec","--python-exit-code","1",
           "--python",str(ROOT/"tools/build.py"),"--",str(out/"shot.json"),str(out),a.mode,str(addon) if a.scenario else "-"]
    log = out/"blender.log"
    with log.open("w",encoding="utf8") as stream:
        result = subprocess.run(cmd,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
    if result.returncode:
        print(log.read_text(errors='replace',encoding='utf8')[-1800:],file=sys.stderr)
        raise SystemExit(f"Build failed. See {log}")
    checks = json.loads((out/"checks.json").read_text(encoding='utf8'))
    if checks.get('passed') is not True or not (out/'shot.blend').is_file():
        raise SystemExit("Missing scene or failed structural checks")
    picked = [1,1+n//4,1+n//2,1+3*n//4,n]
    if a.mode != 'check':
        expected = list(range(1,n+1)) if video else picked
        actual = sorted(int(f.stem) for f in frames.glob("*.png") if f.stat().st_size > 0)
        if actual != expected:
            raise SystemExit(f"Frame list mismatch: {actual}")
        ffbase = [ff,"-nostdin","-hide_banner","-loglevel","error","-xerror"]
        inputs = [arg for i in picked for arg in ('-i',str(frames/f"{i:04d}.png"))]
        subprocess.run(ffbase+inputs+["-filter_complex","hstack=inputs=5,scale=1500:-2","-frames:v","1",
                                    "-q:v","2",str(out/"review.jpg")],check=True)
    if video:
        mp4 = out/"clip.mp4"
        subprocess.run(ffbase+["-framerate",str(spec["fps"]),"-start_number","1","-i",str(frames/"%04d.png"),
                         "-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",str(mp4)],check=True)
        info = json.loads(subprocess.check_output([probe,"-v","error","-select_streams","v:0","-count_frames",
                   "-show_entries","stream=width,height,nb_read_frames,avg_frame_rate,duration","-of","json",str(mp4)]))["streams"][0]
        if (int(info['nb_read_frames']),info['width'],info['height']) != (n,settings['width'],settings['height']) or abs(float(info['duration']) - n/spec['fps']) > .001:
            raise SystemExit("Video length or size mismatch")
        checks['video'] = info
    checks['visual_review'] = "pending"
    (out/"result.json").write_text(json.dumps(checks,indent=2),encoding="utf8")
    print("Technical checks passed. Inspect the actual images and motion separately.")

if __name__=="__main__":
    main()
