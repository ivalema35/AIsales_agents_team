"""dist/story/prev ke stills ko contact sheets me jodta hai: sheetA = scenes 1-4, sheetB = scenes 5-8 (3 columns: start / mid / end)."""
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
FF = str(HERE.parent / "tools_venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe")
PV = HERE / "dist" / "story" / "prev"
for name, scenes in (("sheetA", range(1, 5)), ("sheetB", range(5, 9))):
    files = [PV / f"s{k}{t}.png" for k in scenes for t in "abc"]
    cmd = [FF, "-y", "-loglevel", "error"]
    for f in files:
        cmd += ["-i", str(f)]
    fc = "".join(f"[{n}:v]scale=360:640[p{n}];" for n in range(len(files)))
    layout = "|".join(f"{(n % 3) * 360}_{(n // 3) * 640}" for n in range(len(files)))
    fc += "".join(f"[p{n}]" for n in range(len(files))) + f"xstack=inputs={len(files)}:layout={layout}[o]"
    cmd += ["-filter_complex", fc, "-map", "[o]", "-frames:v", "1", str(PV / f"{name}.png")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(name, r.returncode, r.stderr[-300:])
