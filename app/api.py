import io
import os
import uuid
import time
from typing import Tuple

from flask import Blueprint, current_app, jsonify, request, session, send_from_directory
from werkzeug.utils import secure_filename

from .services.image_ops import (
    load_image_from_path,
    save_image_to_path,
    remove_background_rgba,
    rotate_image_degrees,
    add_text_watermark,
    upscale_image_basic,
    convert_image_format,
    export_pdf_from_image,
    crop_center_fraction,
)


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def _ensure_dirs() -> Tuple[str, str]:
    storage_dir = os.path.join(current_app.root_path, "storage")
    session_dir = os.path.join(storage_dir, "sessions")
    shared_dir = os.path.join(storage_dir, "shared")
    os.makedirs(session_dir, exist_ok=True)
    os.makedirs(shared_dir, exist_ok=True)
    return session_dir, shared_dir


def _get_session_id() -> str:
    sid = session.get("sid")
    if not sid:
        sid = uuid.uuid4().hex
        session["sid"] = sid
    return sid


def _get_session_path() -> str:
    session_dir, _ = _ensure_dirs()
    sid = _get_session_id()
    path = os.path.join(session_dir, sid)
    os.makedirs(path, exist_ok=True)
    return path


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _history_push(rel_path: str) -> None:
    history = session.get("history", [])
    history.append(rel_path)
    session["history"] = history
    session["current"] = rel_path


def _history_current_path() -> str:
    rel = session.get("current")
    if not rel:
        return ""
    abs_path = os.path.join(current_app.root_path, rel)
    return abs_path


def _save_and_record(img, suffix: str) -> str:
    # Save processed image inside session folder with timestamp
    session_path = _get_session_path()
    ts = int(time.time() * 1000)
    filename = f"{ts}_{suffix}.png"
    abs_path = os.path.join(session_path, filename)
    save_image_to_path(img, abs_path)
    # store as relative path from app root for portability
    rel_path = os.path.relpath(abs_path, start=current_app.root_path)
    _history_push(rel_path)
    return rel_path


bp = Blueprint("api", __name__, url_prefix="/api")


@bp.post("/upload")
def upload():
    _ensure_dirs()
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400
    if not _allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400
    filename = secure_filename(file.filename)
    session_path = _get_session_path()
    abs_path = os.path.join(session_path, filename)
    file.save(abs_path)
    rel_path = os.path.relpath(abs_path, start=current_app.root_path)
    _history_push(rel_path)
    return jsonify({"url": f"/files/{rel_path}"})


@bp.post("/remove-bg")
def remove_bg():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    img = load_image_from_path(cur_abs)
    out = remove_background_rgba(img)
    rel = _save_and_record(out, "bg_removed")
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/rotate-left")
def rotate_left():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    img = load_image_from_path(cur_abs)
    out = rotate_image_degrees(img, -90)
    rel = _save_and_record(out, "rotl")
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/rotate-right")
def rotate_right():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    img = load_image_from_path(cur_abs)
    out = rotate_image_degrees(img, 90)
    rel = _save_and_record(out, "rotr")
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/watermark-add")
def watermark_add():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "© Watermark")
    opacity = float(payload.get("opacity", 0.35))
    img = load_image_from_path(cur_abs)
    out = add_text_watermark(img, text=text, opacity=opacity)
    rel = _save_and_record(out, "wm")
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/watermark-remove")
def watermark_remove():
    # For now, treat as undo
    return undo()


@bp.post("/crop")
def crop():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    payload = request.get_json(silent=True) or {}
    fraction = float(payload.get("fraction", 0.9))
    img = load_image_from_path(cur_abs)
    out = crop_center_fraction(img, fraction=fraction)
    rel = _save_and_record(out, "crop")
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/upscale")
def upscale():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    payload = request.get_json(silent=True) or {}
    factor = float(payload.get("factor", 2.0))
    img = load_image_from_path(cur_abs)
    out = upscale_image_basic(img, scale_factor=factor)
    rel = _save_and_record(out, f"up{int(factor*100)}")
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/export")
def export():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    payload = request.get_json(silent=True) or {}
    fmt = (payload.get("format") or "PNG").upper()
    img = load_image_from_path(cur_abs)

    session_path = _get_session_path()
    ts = int(time.time() * 1000)
    if fmt == "PDF":
        out_abs = os.path.join(session_path, f"export_{ts}.pdf")
        export_pdf_from_image(img, out_abs)
    else:
        out_abs = os.path.join(session_path, f"export_{ts}.{fmt.lower()}")
        convert_image_format(img, out_abs, fmt)
    rel = os.path.relpath(out_abs, start=current_app.root_path)
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/share")
def share():
    cur_abs = _history_current_path()
    if not cur_abs:
        return jsonify({"error": "No image in session"}), 400
    _, shared_dir = _ensure_dirs()
    img = load_image_from_path(cur_abs)
    share_id = uuid.uuid4().hex
    ext = os.path.splitext(cur_abs)[1].lower() or ".png"
    out_abs = os.path.join(shared_dir, f"{share_id}{ext}")
    save_image_to_path(img, out_abs)
    return jsonify({"url": f"/s/{share_id}"})


@bp.post("/undo")
def undo():
    history = session.get("history", [])
    if len(history) <= 1:
        return jsonify({"error": "Nothing to undo"}), 400
    history.pop()
    session["history"] = history
    session["current"] = history[-1]
    rel = history[-1]
    return jsonify({"url": f"/files/{rel}"})


@bp.post("/preset")
def preset():
    # Very simple smart preset stub: map preset to operations suggestions
    payload = request.get_json(silent=True) or {}
    preset = (payload.get("preset") or "auto").lower()
    if preset == "social":
        return jsonify({"actions": [
            {"action": "remove-bg"},
            {"action": "crop", "fraction": 0.85},
            {"action": "upscale", "factor": 2.0}
        ]})
    if preset == "print":
        return jsonify({"actions": [
            {"action": "remove-bg"},
            {"action": "upscale", "factor": 3.0}
        ]})
    if preset == "web":
        return jsonify({"actions": [
            {"action": "remove-bg"},
            {"action": "crop", "fraction": 0.92}
        ]})
    return jsonify({"actions": [{"action": "remove-bg"}]})


@bp.get("/files/<path:relpath>")
def files(relpath: str):
    # Serve any file by its relative path from app root
    safe_rel = os.path.normpath(relpath)
    # Prevent escaping the app directory
    if safe_rel.startswith(".."):
        return jsonify({"error": "Invalid path"}), 400
    abs_path = os.path.join(current_app.root_path, safe_rel)
    directory = os.path.dirname(abs_path)
    filename = os.path.basename(abs_path)
    return send_from_directory(directory, filename, as_attachment=False)


import json

def _get_tasks_path() -> str:
    storage_dir = os.path.join(current_app.root_path, "storage")
    os.makedirs(storage_dir, exist_ok=True)
    return os.path.join(storage_dir, "tasks.json")

def _load_tasks():
    path = _get_tasks_path()
    if not os.path.exists(path):
        # Initial sample tasks from design reference
        initial_tasks = [
            {"id": 1, "title": "Review Organic Chemistry - Alkane Reactions", "duration": "45 mins", "intensity": "High", "priority": "Top Priority", "completed": False},
            {"id": 2, "title": "Practice Calculus Integrals - Section 4.2", "duration": "30 mins", "intensity": "Medium", "priority": None, "completed": False},
            {"id": 3, "title": "Read World History - Chapter 5 Notes", "duration": "20 mins", "intensity": "Low", "priority": None, "completed": False},
            {"id": 4, "title": "Complete Physics Lab Report", "duration": "Completed 2 hours ago", "intensity": None, "priority": None, "completed": True},
        ]
        with open(path, "w") as f:
            json.dump(initial_tasks, f)
        return initial_tasks
    with open(path, "r") as f:
        return json.load(f)

def _save_tasks(tasks):
    path = _get_tasks_path()
    with open(path, "w") as f:
        json.dump(tasks, f)

@bp.get("/tasks")
def get_tasks():
    return jsonify(_load_tasks())

@bp.post("/tasks")
def add_task():
    data = request.get_json()
    if not data or "title" not in data:
        return jsonify({"error": "Missing title"}), 400
    tasks = _load_tasks()
    new_id = max([t["id"] for t in tasks], default=0) + 1
    new_task = {
        "id": new_id,
        "title": data["title"],
        "duration": data.get("duration", "30 mins"),
        "intensity": data.get("intensity", "Medium"),
        "priority": data.get("priority"),
        "completed": False
    }
    tasks.append(new_task)
    _save_tasks(tasks)
    return jsonify(new_task), 201

@bp.patch("/tasks/<int:task_id>")
def toggle_task(task_id):
    tasks = _load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["completed"] = not t["completed"]
            _save_tasks(tasks)
            return jsonify(t)
    return jsonify({"error": "Task not found"}), 404
