from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    attempts = db.relationship('Attempt', backref='user', lazy=True)
    materials = db.relationship('StudyMaterial', backref='uploader', lazy=True,
                                foreign_keys='StudyMaterial.uploaded_by')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class Attempt(db.Model):
    __tablename__ = 'attempts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    topic = db.Column(db.String(100), nullable=False)
    subtopic = db.Column(db.String(100), nullable=False, default='General')
    question_text = db.Column(db.Text, nullable=False)
    user_answer = db.Column(db.String(10), nullable=True)
    correct_answer = db.Column(db.String(10), nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False, default=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<Attempt {self.topic}/{self.subtopic} correct={self.is_correct}>'


class StudyMaterial(db.Model):
    __tablename__ = 'study_materials'

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.String(50), nullable=False, index=True)   # e.g. 'dsa', 'dbms'
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    filename = db.Column(db.String(300), nullable=False)           # UUID-based stored name
    original_filename = db.Column(db.String(300), nullable=False)  # original upload name
    file_type = db.Column(db.String(10), nullable=False)           # 'pdf', 'txt', 'docx', …
    file_size = db.Column(db.Integer, nullable=False)              # bytes
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def size_display(self):
        """Human-readable file size."""
        kb = self.file_size / 1024
        if kb < 1024:
            return f'{kb:.1f} KB'
        return f'{kb / 1024:.1f} MB'

    @property
    def icon(self):
        """Emoji icon based on file type."""
        icons = {
            'pdf': '📄',
            'txt': '📝', 'md': '📝',
            'doc': '📃', 'docx': '📃',
            'ppt': '📊', 'pptx': '📊',
            'png': '🖼️', 'jpg': '🖼️', 'jpeg': '🖼️', 'gif': '🖼️', 'webp': '🖼️',
        }
        return icons.get(self.file_type.lower(), '📎')

    def __repr__(self):
        return f'<StudyMaterial {self.title} ({self.topic_id})>'
