"""NOVA VIDEO AI — CPU-only procedural 3D stickman animator.

This is a lightweight text-to-animation renderer, not a neural text-to-video model.
It maps prompt keywords to deterministic 3D stickman motion and exports MP4.
"""
from __future__ import annotations

import math
import os
import re
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter
import numpy as np
import imageio_ffmpeg
os.environ["PATH"] = str(Path(imageio_ffmpeg.get_ffmpeg_exe()).parent) + os.pathsep + os.environ.get("PATH", "")
import ipywidgets as widgets
from IPython.display import display, Video, clear_output

OUTPUT_DIR = Path("/content/drive/MyDrive/NOVA_VIDEO_AI/outputs")
DEFAULT_FPS = 30
DEFAULT_DURATION = 10
MAX_DURATION = 60

# Skeleton joint names and connections. Coordinates are in a 3D world.
BONES = [
    ("hip", "chest"), ("chest", "neck"), ("neck", "head"),
    ("chest", "left_shoulder"), ("left_shoulder", "left_elbow"), ("left_elbow", "left_hand"),
    ("chest", "right_shoulder"), ("right_shoulder", "right_elbow"), ("right_elbow", "right_hand"),
    ("hip", "left_hip"), ("left_hip", "left_knee"), ("left_knee", "left_foot"),
    ("hip", "right_hip"), ("right_hip", "right_knee"), ("right_knee", "right_foot"),
]

def detect_action(prompt: str) -> str:
    p = prompt.lower()
    if any(w in p for w in ["wave", "waving", "melambai", "dadah", "lamba"]):
        return "wave"
    if any(w in p for w in ["run", "running", "lari", "berlari"]):
        return "run"
    if any(w in p for w in ["jump", "jumping", "lompat", "melompat"]):
        return "jump"
    if any(w in p for w in ["dance", "dancing", "menari", "joget"]):
        return "dance"
    if any(w in p for w in ["sit", "sitting", "duduk"]):
        return "sit"
    if any(w in p for w in ["walk", "walking", "jalan", "berjalan"]):
        return "walk"
    return "idle"

def pose(t: float, action: str):
    """Return a deterministic 3D stickman pose at elapsed time t (seconds)."""
    w = 2 * math.pi * t
    stride = math.sin(w)
    bounce = 0.0
    turn = 0.0
    arm_l = (0.0, 0.0)
    arm_r = (0.0, 0.0)
    leg_l = 0.0
    leg_r = 0.0
    torso_lean = 0.0

    if action in ("walk", "run"):
        speed = 1.0 if action == "walk" else 1.7
        s = math.sin(w * speed)
        c = math.cos(w * speed)
        leg_l, leg_r = 0.48 * s, -0.48 * s
        arm_l, arm_r = (0.0, -0.42 * s), (0.0, 0.42 * s)
        bounce = (0.04 if action == "walk" else 0.12) * abs(c)
        torso_lean = 0.08 if action == "run" else 0.0
    elif action == "wave":
        arm_r = (0.0, -0.3 + 0.48 * math.sin(w * 2.0))
        arm_l = (0.0, 0.08)
        turn = 0.12
    elif action == "jump":
        bounce = max(0.0, math.sin(math.pi * (t % 1.2) / 1.2)) * 0.75
        arm_l = (0.0, -0.75)
        arm_r = (0.0, 0.75)
        leg_l, leg_r = -0.22, 0.22
    elif action == "dance":
        bounce = 0.12 * abs(math.sin(w * 2))
        torso_lean = 0.16 * math.sin(w)
        arm_l = (0.0, -0.6 * math.sin(w))
        arm_r = (0.0, 0.6 * math.cos(w))
        leg_l, leg_r = 0.3 * math.sin(w), -0.3 * math.sin(w)
        turn = 0.15 * math.sin(w)
    elif action == "sit":
        leg_l, leg_r = -0.9, -0.9
        bounce = -0.28
        arm_l, arm_r = (0.0, 0.1), (0.0, 0.1)

    hip = np.array([0.0, 1.05 + bounce, 0.0])
    chest = hip + np.array([torso_lean, 0.72, 0.0])
    neck = chest + np.array([0.0, 0.16, 0.0])
    head = neck + np.array([0.0, 0.27, 0.0])
    ls = chest + np.array([-0.27, -0.02, 0.0])
    rs = chest + np.array([0.27, -0.02, 0.0])

    def arm(sh, swing, side):
        elbow = sh + np.array([side * 0.20, -0.28 + swing[1] * 0.35, 0.04 * math.sin(w)])
        hand = elbow + np.array([side * 0.18, -0.27 + swing[1] * 0.55, 0.06 * math.cos(w)])
        if action == "wave" and side == 1:
            elbow = sh + np.array([0.20, 0.28, 0.0])
            hand = elbow + np.array([0.06 * math.sin(w * 2), 0.28, 0.0])
        return elbow, hand

    le, lh = arm(ls, arm_l, -1)
    re, rh = arm(rs, arm_r, 1)
    lhip = hip + np.array([-0.14, -0.02, 0.0])
    rhip = hip + np.array([0.14, -0.02, 0.0])
    lknee = lhip + np.array([0.0, -0.38 * math.cos(leg_l), 0.20 * math.sin(leg_l)])
    rknee = rhip + np.array([0.0, -0.38 * math.cos(leg_r), 0.20 * math.sin(leg_r)])
    lfoot = lknee + np.array([0.0, -0.38 * math.cos(leg_l), 0.24 * math.sin(leg_l)])
    rfoot = rknee + np.array([0.0, -0.38 * math.cos(leg_r), 0.24 * math.sin(leg_r)])
    if action == "sit":
        lknee = lhip + np.array([-0.05, -0.05, 0.32])
        rknee = rhip + np.array([0.05, -0.05, 0.32])
        lfoot = lknee + np.array([0.0, -0.30, -0.10])
        rfoot = rknee + np.array([0.0, -0.30, -0.10])

    points = {
        "hip": hip, "chest": chest, "neck": neck, "head": head,
        "left_shoulder": ls, "left_elbow": le, "left_hand": lh,
        "right_shoulder": rs, "right_elbow": re, "right_hand": rh,
        "left_hip": lhip, "left_knee": lknee, "left_foot": lfoot,
        "right_hip": rhip, "right_knee": rknee, "right_foot": rfoot,
    }
    # Gentle yaw gives a 3D impression without changing the skeleton topology.
    ca, sa = math.cos(turn), math.sin(turn)
    for key, p in points.items():
        x, y, z = p
        points[key] = np.array([ca*x - sa*z, y, sa*x + ca*z])
    return points

def render_video(prompt: str, background: str = "Studio putih", seconds: int = 10, fps: int = 30, quality: str = "Standar"):
    prompt = (prompt or "").strip()
    if len(prompt) < 3:
        raise ValueError("Prompt harus berisi minimal 3 karakter.")
    action = detect_action(prompt)
    seconds = int(seconds)
    fps = int(fps)\n    if fps not in (30, 60):\n        raise ValueError("FPS hanya tersedia 30 atau 60.")\n    if not 2 <= seconds <= MAX_DURATION:\n        raise ValueError("Durasi harus antara 2 sampai 60 detik.")\n    frames = fps * seconds
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    target = OUTPUT_DIR / f"NOVA_CPU_3D_{stamp}.mp4"
    dpi = 72 if quality == "Standar" else 90

    fig = plt.figure(figsize=(8, 6), dpi=dpi)
    ax = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor("#f4f7fb")
    ax.set_facecolor("#f4f7fb")
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(0, 2.65)
    ax.set_zlim(-1.0, 1.0)
    ax.view_init(elev=12, azim=-62)
    ax.set_box_aspect((1.3, 1.5, 1.0))
    ax.set_title("NOVA VIDEO AI • 3D STICKMAN", fontsize=13, pad=14, weight="bold")
    ax.set_xlabel("X"); ax.set_ylabel("Height"); ax.set_zlabel("Depth")
    ax.grid(True, alpha=0.18)
    # Ground plane guide.
    gx, gz = np.meshgrid(np.linspace(-1.2, 1.2, 7), np.linspace(-0.8, 0.8, 6))
    gy = np.zeros_like(gx)
    ax.plot_wireframe(gx, gy, gz, color="#b8c4d4", linewidth=0.45, alpha=0.45)

    lines = [ax.plot([], [], [], color="#152b48", linewidth=5.2, solid_capstyle="round")[0] for _ in BONES]
    joints = ax.scatter([], [], [], s=42, c="#2387d8", depthshade=True)
    head_artist = ax.scatter([], [], [], s=520, c="#f2b84b", edgecolors="#152b48", linewidths=1.8, depthshade=True)
    caption = ax.text2D(0.04, 0.92, f"Aksi: {action.upper()}", transform=ax.transAxes, fontsize=10)

    def update(i):
        p = pose(i / fps, action)
        for line, (a, b) in zip(lines, BONES):
            seg = np.vstack([p[a], p[b]])
            line.set_data(seg[:, 0], seg[:, 1])
            line.set_3d_properties(seg[:, 2])
        body_keys = [k for k in p if k != "head"]
        xyz = np.vstack([p[k] for k in body_keys])
        joints._offsets3d = (xyz[:, 0], xyz[:, 1], xyz[:, 2])
        h = p["head"]
        head_artist._offsets3d = ([h[0]], [h[1]], [h[2]])
        return lines + [joints, head_artist, caption]

    anim = FuncAnimation(fig, update, frames=frames, interval=1000/fps, blit=False)
    anim.save(str(target), writer=FFMpegWriter(fps=fps, bitrate=1800 if quality == "Standar" else 2600))
    plt.close(fig)
    return target, action

def build_ui():
    prompt = widgets.Textarea(
        value="A 3D stickman berjalan lalu melambaikan tangan",
        description="Prompt:",
        placeholder="Contoh: stickman berlari, melompat, menari, atau duduk",
        layout=widgets.Layout(width="100%", height="100px"),
    )
    background = widgets.Dropdown(
        options=["Studio putih"], value="Studio putih",
        description="Latar:",
    )
    seconds = widgets.IntSlider(value=10, min=2, max=60, step=1, description="Durasi (dtk):")\n    fps = widgets.Dropdown(options=[30, 60], value=30, description="FPS:")
    quality = widgets.Dropdown(options=["Standar", "Tinggi"], value="Standar", description="Kualitas:")
    button = widgets.Button(description="🎬 Buat Animasi 3D", button_style="success", icon="video")
    status = widgets.HTML(value="<i>Siap. Pilih aksi dalam prompt lalu tekan Buat Animasi 3D.</i>")
    output = widgets.Output()

    def on_click(_):
        button.disabled = True
        status.value = "<b>Sedang merender animasi 3D di CPU…</b>"
        with output:
            clear_output(wait=True)
        try:
            path, action = render_video(prompt.value, background.value, seconds.value, fps.value, quality.value)
            status.value = f"<b>Selesai!</b> Aksi terdeteksi: {action}. Video tersimpan di Google Drive."
            with output:
                display(Video(str(path), embed=True, width=640))
                print(f"File: {path}")
        except Exception as exc:
            status.value = f"<b>Gagal:</b> {exc}"
        finally:
            button.disabled = False

    button.on_click(on_click)
    display(widgets.VBox([
        widgets.HTML("<h2>✨ NOVA VIDEO AI — CPU EDITION</h2><p>Animasi procedural 3D stickman • CPU • Durasi hingga 60 detik • 30/60 FPS</p>"),
        prompt, widgets.HBox([background, seconds, fps, quality]), button, status, output,
    ]))

print("NOVA CPU 3D Stickman siap. Target: durasi 2–60 detik, 30/60 FPS. Render 60 FPS/60 detik dapat memerlukan waktu CPU yang sangat lama. Jalankan build_ui() untuk membuka panel.")
