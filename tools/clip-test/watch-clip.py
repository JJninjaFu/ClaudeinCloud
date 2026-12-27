#!/usr/bin/env python3
"""Ask NVIDIA's hosted Nemotron 3.5 Super VL what happens in a game clip.

  watch-clip.py clip.mp4 [--ask "..."] [--start S] [--seconds S] [--slow N] [--dry-run]

The model samples about 2 frames per second. --slow 4 stretches the clip 4x first, so it
sees about 8 per second of real time. The clip is uploaded to NVIDIA.
The API key comes from the environment's network secret (added by the proxy), or NVIDIA_API_KEY.
"""
import argparse, base64, json, os, subprocess, sys, tempfile, urllib.error, urllib.request

URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"
ASK = ("This is a screen recording of a video game. List every visual glitch or motion problem you see "
       "(freezes, flashes, blank screens, clipping, jumps), each with its start and end time in seconds. "
       "Report only what you see. If there are none, say so.")

def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("clip"); p.add_argument("--ask", default=ASK)
    p.add_argument("--start", type=float, default=0); p.add_argument("--seconds", type=float)
    p.add_argument("--slow", type=float, default=1); p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if a.slow <= 0: p.error("--slow must be above 0")
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "send.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a.start)]
        if a.seconds: cmd += ["-t", str(a.seconds)]
        # shrink to fit 1280x720 (either way up), drop the sound
        vf = f"setpts={a.slow}*PTS,scale='if(gt(iw,ih),min(1280,iw),-2)':'if(gt(iw,ih),-2,min(1280,ih))',fps=30"
        subprocess.run(cmd + ["-i", a.clip, "-vf", vf, "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                              "-crf", "26", "-movflags", "+faststart", out], check=True)
        secs, data = probe(out), open(out, "rb").read()
    print(f"sending {secs:.1f} s, {len(data)/1e6:.2f} MB (slowed {a.slow:g}x)", file=sys.stderr)
    if secs > 120: sys.exit("NVIDIA documents a 2 minute limit: use --start/--seconds or a smaller --slow")
    ask = a.ask
    if a.slow != 1: ask += f" The clip is slowed down {a.slow:g}x; give times as they appear in this slowed clip."
    body = {"model": MODEL, "temperature": 0.2, "max_tokens": 4096, "messages": [{"role": "user", "content": [
        {"type": "text", "text": ask},
        {"type": "video_url", "video_url": {"url": "data:video/mp4;base64," + base64.b64encode(data).decode()}}]}]}
    if a.dry_run: return print("dry run: nothing sent")
    # the proxy swaps this placeholder for the saved key
    key = os.environ.get("NVIDIA_API_KEY", "placeholder")
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Authorization": "Bearer " + key,
        "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r: res = json.load(r)
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:1500]}")
    except urllib.error.URLError as e: sys.exit(f"could not reach NVIDIA: {e.reason}")
    print(res["choices"][0]["message"]["content"])
    if a.slow != 1: print(f"(divide those times by {a.slow:g} for real time)", file=sys.stderr)
    print("usage:", res.get("usage"), file=sys.stderr)

main()
