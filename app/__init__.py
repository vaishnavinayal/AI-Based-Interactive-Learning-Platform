from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config
import os
import pathlib

db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    # Ensure upload directory exists
    upload_dir = pathlib.Path(app.config['UPLOAD_FOLDER'])
    upload_dir.mkdir(parents=True, exist_ok=True)

    from app.routes.auth import auth_bp
    from app.routes.learn import learn_bp
    from app.routes.quiz import quiz_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(learn_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()
        _run_migrations()

    return app


def _run_migrations():
    """Safe migrations for columns added after initial deploy."""
    from sqlalchemy import text
    from app import db

    migrations = [
        # Add is_admin column if not present (existing SQLite databases)
        "ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT 0",
        # Add study_materials table columns (create_all handles new tables,
        # this guards against partial schema states)
    ]
    for sql in migrations:
        try:
            db.session.execute(text(sql))
            db.session.commit()
        except Exception:
            db.session.rollback()   # column/table already exists — ignore

    # Promote the 'admin' username to admin role automatically
    try:
        db.session.execute(
            text("UPDATE users SET is_admin = 1 WHERE username = 'admin' AND is_admin = 0")
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
