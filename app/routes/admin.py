"""
admin.py — Admin-only blueprint for content management.

Routes
------
GET  /admin/                        → redirect to manage
GET  /admin/manage                  → list all topics + their materials
GET  /admin/manage/<topic_id>       → filter view for one topic
POST /admin/upload/<topic_id>       → upload a new study material
GET  /admin/delete/<material_id>    → delete a study material + file
GET  /admin/download/<material_id>  → serve raw file (admin preview)
POST /admin/promote/<user_id>       → toggle a user's admin status
"""
import os
import uuid
import pathlib
from functools import wraps

from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, send_from_directory, abort, current_app,
)
from flask_login import login_required, current_user

from app import db
from app.models import StudyMaterial, User

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# ── Decorator ────────────────────────────────────────────────────────────────

def admin_required(f):
    """Restrict a route to admin users only; 403 otherwise."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated


# ── Allowed extension helper ──────────────────────────────────────────────────

def _allowed(filename: str) -> bool:
    allowed = current_app.config.get('ALLOWED_EXTENSIONS', set())
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def _ext(filename: str) -> str:
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''


# ── Topic registry (mirrors learn.py — single source of truth) ───────────────

TOPICS = [
    {'id': 'dsa',   'name': 'Data Structures & Algorithms',   'icon': '🌳'},
    {'id': 'dbms',  'name': 'Database Management Systems',     'icon': '🗄️'},
    {'id': 'ai',    'name': 'Artificial Intelligence',         'icon': '🤖'},
    {'id': 'os',    'name': 'Operating Systems',               'icon': '⚙️'},
    {'id': 'cn',    'name': 'Computer Networks',               'icon': '🌐'},
    {'id': 'oops',  'name': 'Object-Oriented Programming',     'icon': '📦'},
]
TOPIC_MAP = {t['id']: t for t in TOPICS}


# ── Routes ────────────────────────────────────────────────────────────────────

@admin_bp.route('/')
@login_required
@admin_required
def index():
    return redirect(url_for('admin.manage'))


@admin_bp.route('/manage')
@admin_bp.route('/manage/<topic_id>')
@login_required
@admin_required
def manage(topic_id=None):
    """Dashboard showing all uploaded materials grouped by topic."""
    if topic_id and topic_id not in TOPIC_MAP:
        flash('Unknown topic.', 'error')
        return redirect(url_for('admin.manage'))

    query = StudyMaterial.query
    if topic_id:
        query = query.filter_by(topic_id=topic_id)
    materials = query.order_by(StudyMaterial.uploaded_at.desc()).all()

    # Count per topic for sidebar badges
    counts = {}
    for t in TOPICS:
        counts[t['id']] = StudyMaterial.query.filter_by(topic_id=t['id']).count()

    users = User.query.order_by(User.username).all()

    return render_template(
        'admin/manage.html',
        topics=TOPICS,
        topic_map=TOPIC_MAP,
        active_topic=topic_id,
        materials=materials,
        counts=counts,
        users=users,
    )


@admin_bp.route('/upload/<topic_id>', methods=['POST'])
@login_required
@admin_required
def upload(topic_id):
    """Handle file upload for a specific topic."""
    if topic_id not in TOPIC_MAP:
        flash('Unknown topic.', 'error')
        return redirect(url_for('admin.manage'))

    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    file = request.files.get('file')

    # Validation
    if not title:
        flash('Title is required.', 'error')
        return redirect(url_for('admin.manage', topic_id=topic_id))

    if not file or file.filename == '':
        flash('Please select a file to upload.', 'error')
        return redirect(url_for('admin.manage', topic_id=topic_id))

    if not _allowed(file.filename):
        allowed_str = ', '.join(sorted(current_app.config.get('ALLOWED_EXTENSIONS', [])))
        flash(f'File type not allowed. Allowed: {allowed_str}', 'error')
        return redirect(url_for('admin.manage', topic_id=topic_id))

    # Save file with a UUID-based name to avoid collisions
    ext = _ext(file.filename)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    topic_dir = pathlib.Path(current_app.config['UPLOAD_FOLDER']) / topic_id
    topic_dir.mkdir(parents=True, exist_ok=True)
    save_path = topic_dir / stored_name
    file.save(str(save_path))
    file_size = save_path.stat().st_size

    material = StudyMaterial(
        topic_id=topic_id,
        title=title,
        description=description or None,
        filename=stored_name,
        original_filename=file.filename,
        file_type=ext,
        file_size=file_size,
        uploaded_by=current_user.id,
    )
    db.session.add(material)
    db.session.commit()

    flash(f'✅ "{title}" uploaded successfully!', 'success')
    return redirect(url_for('admin.manage', topic_id=topic_id))


@admin_bp.route('/delete/<int:material_id>', methods=['POST'])
@login_required
@admin_required
def delete_material(material_id):
    """Delete a study material record and its file from disk."""
    mat = StudyMaterial.query.get_or_404(material_id)
    topic_id = mat.topic_id

    # Remove file from disk
    file_path = (
        pathlib.Path(current_app.config['UPLOAD_FOLDER'])
        / mat.topic_id
        / mat.filename
    )
    if file_path.exists():
        file_path.unlink()

    db.session.delete(mat)
    db.session.commit()
    flash(f'🗑️ "{mat.title}" deleted.', 'info')
    return redirect(url_for('admin.manage', topic_id=topic_id))


@admin_bp.route('/download/<int:material_id>')
@login_required
def download_material(material_id):
    """Serve a study material file.  Admins get direct access; regular users
    are served the file as an attachment (download).  Anyone logged in can
    download materials uploaded by the admin."""
    mat = StudyMaterial.query.get_or_404(material_id)
    topic_dir = str(
        pathlib.Path(current_app.config['UPLOAD_FOLDER']) / mat.topic_id
    )
    return send_from_directory(
        topic_dir,
        mat.filename,
        as_attachment=True,
        download_name=mat.original_filename,
    )


@admin_bp.route('/view/<int:material_id>')
@login_required
def view_material(material_id):
    """Inline-serve a file (useful for PDFs / images in the browser)."""
    mat = StudyMaterial.query.get_or_404(material_id)
    topic_dir = str(
        pathlib.Path(current_app.config['UPLOAD_FOLDER']) / mat.topic_id
    )
    return send_from_directory(
        topic_dir,
        mat.filename,
        as_attachment=False,
        download_name=mat.original_filename,
    )


@admin_bp.route('/promote/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def promote_user(user_id):
    """Toggle admin status of a user (cannot demote yourself)."""
    if user_id == current_user.id:
        flash('You cannot change your own admin status.', 'error')
        return redirect(url_for('admin.manage'))

    user = User.query.get_or_404(user_id)
    user.is_admin = not user.is_admin
    db.session.commit()
    action = 'promoted to admin' if user.is_admin else 'revoked admin'
    flash(f'👤 {user.username} has been {action}.', 'success')
    return redirect(url_for('admin.manage'))
