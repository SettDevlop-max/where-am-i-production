"""Run with smoke.sh in a fresh directory, using Blender's embedded Python."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import bpy


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
check(out == Path.cwd() and not (out / "result.json").exists(), "Bad output directory")
check(bpy.app.version == (4, 3, 2), "Wrong Blender version")
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.refresh_devices()
devices = sorted({device.type for device in prefs.devices})
check("CPU" in devices, "No Cycles CPU device")

blend, png, video = (out / name for name in ("scene.blend", "frame.png", "clip.mp4"))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.cycles.use_denoising = False
render = scene.render
render.resolution_x, render.resolution_y = 1920, 1080
render.resolution_percentage = 100
render.fps, render.fps_base = 24, 1
render.image_settings.file_format = "PNG"
render.filepath = str(png)
check(bpy.ops.wm.save_as_mainfile(filepath=str(blend)) == {"FINISHED"}, "Save failed")
check(blend.stat().st_size > 0, "Empty scene")
check(bpy.ops.wm.open_mainfile(filepath=str(blend)) == {"FINISHED"}, "Reopen failed")
scene = bpy.context.scene
check(Path(bpy.data.filepath) == blend and scene.camera is not None, "Wrong scene")
check(scene.render.engine == "CYCLES" and scene.cycles.device == "CPU", "Wrong engine")
check(scene.cycles.samples == 4 and scene.render.fps / scene.render.fps_base == 24,
      "Wrong sampling or frame rate")
check(bpy.ops.render.render(write_still=True) == {"FINISHED"}, "Render failed")
image = bpy.data.images.load(str(png), check_existing=False)
width, height = image.size
check((width, height) == (1920, 1080), "Wrong frame size")
values = [image.pixels[image.channels * (y * width + x)]
          for y in range(0, height, 60) for x in range(0, width, 60)]
check(max(values) - min(values) > 0.05, "Flat image")

# Two copies of one still exercise the codec without rendering a sequence.
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-loop", "1",
                "-framerate", "24", "-i", str(png), "-frames:v", "2",
                "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", str(video)], check=True, timeout=60)
stream = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
    "-show_entries", "stream=codec_name,width,height,avg_frame_rate,nb_read_frames",
    "-of", "json", str(video)], timeout=30))["streams"][0]
check(stream == dict(codec_name="h264", width=1920, height=1080,
                     avg_frame_rate="24/1", nb_read_frames="2"), "Bad video readback")
scripts = Path(__file__).resolve().parent
result = {
    "status": "PASS", "utc": datetime.now(timezone.utc).isoformat(),
    "blender_bpy": bpy.app.version_string, "python_embedded": sys.version.split()[0],
    "packages": subprocess.check_output(
        ["dpkg-query", "-W", "blender", "blender-data", "ffmpeg"], text=True
    ).splitlines(),
    "cycles_devices_seen": devices, "render_device": scene.cycles.device,
    "engine": scene.render.engine, "samples": scene.cycles.samples,
    "scene_reopened": True, "png_size": [width, height],
    "red_channel_sample_range": [min(values), max(values)], "ffprobe": stream,
    "sha256": {p.name: sha256(p) for p in (
        blend, png, video, scripts / "setup.sh", scripts / "smoke.sh", scripts / "smoke.py"
    )},
}
(out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
