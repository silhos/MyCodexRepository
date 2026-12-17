import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(sys.executable if FROZEN else __file__).resolve().parent
RES = Path(__file__).resolve().parent
INPUT, OUTPUT = ROOT / "input", ROOT / "output"


def run(tool, *args):
    binary = RES / (tool + ".exe") if FROZEN else shutil.which(tool)
    if not binary or not Path(binary).is_file():
        raise FileNotFoundError(tool + ".exe")
    result = subprocess.run([binary, "-v", "error", *args], stdin=subprocess.DEVNULL,
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf8", "replace").strip() or
                           f"{tool}: exit {result.returncode}")
    return result.stdout


def convert(source, report, folder=OUTPUT):
    report("check")
    if not source.is_file():
        raise FileNotFoundError(str(source))
    folder.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=folder, prefix=".vtm-") as work:
        cover = Path(work) / "cover.jpg"
        track = Path(work) / "track.mp3"
        report("cover")
        run("ffmpeg", "-ss", "1", "-i", source, "-map", "0:v:0",
            "-frames:v", "1", cover)
        if not cover.exists():
            raise RuntimeError("No video frame at 00:00:01")
        report("encode")
        run("ffmpeg", "-i", source, "-i", cover, "-map", "0:a:0", "-map", "1:v",
            "-c:a", "libmp3lame", "-b:a", "320k", "-c:v", "copy",
            "-id3v2_version", "3", "-metadata:s:v", "title=Album cover",
            "-metadata:s:v", "comment=Cover (front)", "-disposition:v", "attached_pic", track)
        report("verify")
        streams = json.loads(run("ffprobe", "-show_streams", "-of", "json", track))["streams"]
        if not (any(s["codec_name"] == "mp3" and s.get("bit_rate") == "320000" for s in streams)
                and any(s["disposition"]["attached_pic"] for s in streams)):
            raise RuntimeError("Invalid MP3 or missing cover")
        report("clean")
        cover.unlink()
        report("save")
        # Windows rename fails atomically if another worker published this name first.
        index = 0
        while True:
            suffix = f" ({index})" if index else ""
            target = folder / f"{source.stem}{suffix}.mp3"
            try:
                track.rename(target)
                return target
            except FileExistsError:
                index += 1


if __name__ == "__main__":
    INPUT.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    failed = False
    for path in INPUT.glob("*.mp4"):
        try:
            print(convert(path, lambda stage: None))
        except Exception as error:
            print(path, error)
            failed = True
    sys.exit(int(failed))
