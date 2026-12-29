from flask import Blueprint, render_template, jsonify, abort
from flask_login import login_required, current_user
from app import db
from app.models import Attempt, User
from sqlalchemy import func, cast, Integer, text
from app.services.heatmap_engine import (
    analyze_attempts, get_weak_areas, get_strong_areas, get_chart_data
)

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/')
@login_required
def dashboard():
    attempts = Attempt.query.filter_by(user_id=current_user.id).all()

    total_questions = len(attempts)
    total_correct = sum(1 for a in attempts if a.is_correct)
    overall_accuracy = round(total_correct / total_questions * 100, 1) if total_questions > 0 else 0.0

    heatmap_data = analyze_attempts(attempts)
    chart_data = get_chart_data(heatmap_data)
    weak_areas = get_weak_areas(heatmap_data)
    strong_areas = get_strong_areas(heatmap_data)

    topics_attempted = list(set(a.topic for a in attempts))
    quizzes_taken = len(topics_attempted)

    recent_attempts = (
        Attempt.query
        .filter_by(user_id=current_user.id)
        .order_by(Attempt.timestamp.desc())
        .limit(10)
        .all()
    )

    return render_template(
        'dashboard/dashboard.html',
        total_questions=total_questions,
        total_correct=total_correct,
        overall_accuracy=overall_accuracy,
        quizzes_taken=quizzes_taken,
        topics_attempted=topics_attempted,
        heatmap_data=heatmap_data,
        chart_data=chart_data,
        weak_areas=weak_areas,
        strong_areas=strong_areas,
        recent_attempts=recent_attempts,
    )


@dashboard_bp.route('/api/heatmap')
@login_required
def heatmap_api():
    """JSON endpoint for heatmap data (can be used by JS for dynamic refresh)."""
    attempts = Attempt.query.filter_by(user_id=current_user.id).all()
    heatmap_data = analyze_attempts(attempts)
    chart_data = get_chart_data(heatmap_data)
    return jsonify({'heatmap': heatmap_data, 'chart': chart_data})


@dashboard_bp.route('/profile')
@login_required
def profile():
    attempts = Attempt.query.filter_by(user_id=current_user.id).all()
    total_questions = len(attempts)
    total_correct = sum(1 for a in attempts if a.is_correct)
    accuracy = round(total_correct / total_questions * 100, 1) if total_questions > 0 else 0.0
    
    return render_template(
        'dashboard/profile.html',
        total_questions=total_questions,
        accuracy=accuracy
    )


@dashboard_bp.route('/leaderboard')
@login_required
def leaderboard():
    # SQLAlchemy Aggregation to rank users
    stats = (
        db.session.query(
            User.username,
            func.count(Attempt.id).label('total'),
            func.sum(cast(Attempt.is_correct, Integer)).label('correct')
        )
        .join(Attempt)
        .group_by(User.id)
        .order_by(text('correct DESC'))
        .limit(10)
        .all()
    )
    
    leaderboard_data = []
    for rank, stat in enumerate(stats, 1):
        total = stat.total or 0
        correct = stat.correct or 0
        accuracy = round(correct / total * 100, 1) if total > 0 else 0.0
        leaderboard_data.append({
            'rank': rank,
            'username': stat.username,
            'total': total,
            'correct': correct,
            'accuracy': accuracy
        })
        
    return render_template('dashboard/leaderboard.html', leaderboard=leaderboard_data)


@dashboard_bp.route('/history')
@login_required
def history():
    attempts = (
        Attempt.query
        .filter_by(user_id=current_user.id)
        .order_by(Attempt.timestamp.desc())
        .all()
    )
    return render_template('dashboard/history.html', attempts=attempts)


@dashboard_bp.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        abort(403)
        
    users = User.query.all()
    attempts = Attempt.query.order_by(Attempt.timestamp.desc()).limit(100).all()
    total_attempts_all = Attempt.query.count()
    
    total_users = len(users)
    total_correct = db.session.query(func.sum(cast(Attempt.is_correct, Integer))).scalar() or 0
    avg_accuracy = round(total_correct / total_attempts_all * 100, 1) if total_attempts_all > 0 else 0.0
    
    return render_template('dashboard/admin.html', 
                           users=users, 
                           attempts=attempts, 
                           total_users=total_users, 
                           total_attempts=total_attempts_all, 
                           avg_accuracy=avg_accuracy)
