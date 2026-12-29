from flask import Blueprint, render_template, redirect, url_for, flash, session, request, jsonify
from flask_login import login_required, current_user
from app.services.ai_service import get_topic_explanation, ask_general_doubt
from app.models import StudyMaterial

learn_bp = Blueprint('learn', __name__)

# Master topic registry — single source of truth across the app
TOPICS = [
    {
        'id': 'dsa',
        'name': 'Data Structures & Algorithms',
        'icon': '🌳',
        'color': '#6366f1',
        'gradient': 'linear-gradient(135deg, #6366f1, #8b5cf6)',
        'description': 'Arrays, Trees, Sorting, Graphs & more',
    },
    {
        'id': 'dbms',
        'name': 'Database Management Systems',
        'icon': '🗄️',
        'color': '#8b5cf6',
        'gradient': 'linear-gradient(135deg, #8b5cf6, #a855f7)',
        'description': 'SQL, Normalization, Transactions & ACID',
    },
    {
        'id': 'ai',
        'name': 'Artificial Intelligence',
        'icon': '🤖',
        'color': '#ec4899',
        'gradient': 'linear-gradient(135deg, #ec4899, #f43f5e)',
        'description': 'Search, ML basics, Neural Networks',
    },
    {
        'id': 'os',
        'name': 'Operating Systems',
        'icon': '⚙️',
        'color': '#f59e0b',
        'gradient': 'linear-gradient(135deg, #f59e0b, #ef4444)',
        'description': 'Processes, Memory, Scheduling & Deadlocks',
    },
    {
        'id': 'cn',
        'name': 'Computer Networks',
        'icon': '🌐',
        'color': '#10b981',
        'gradient': 'linear-gradient(135deg, #10b981, #06b6d4)',
        'description': 'TCP/IP, OSI Model, Routing & DNS',
    },
    {
        'id': 'oops',
        'name': 'Object-Oriented Programming',
        'icon': '📦',
        'color': '#3b82f6',
        'gradient': 'linear-gradient(135deg, #3b82f6, #6366f1)',
        'description': 'Classes, Inheritance, Polymorphism & Patterns',
    },
]

TOPIC_MAP = {t['id']: t for t in TOPICS}


@learn_bp.route('/')
def index():
    return render_template('learn/index.html')


@learn_bp.route('/topics')
@login_required
def topics():
    return render_template('learn/topics.html', topics=TOPICS)


@learn_bp.route('/learn/<topic_id>')
@login_required
def explanation(topic_id):
    topic = TOPIC_MAP.get(topic_id)
    if not topic:
        flash('Topic not found.', 'error')
        return redirect(url_for('learn.topics'))

    cache_key = f'explanation_{topic_id}'

    if cache_key in session:
        explanation_data = session[cache_key]
    else:
        try:
            explanation_data = get_topic_explanation(topic['name'])
            session[cache_key] = explanation_data
        except Exception as e:
            flash(f'Could not load explanation. Please try again. ({str(e)[:80]})', 'error')
            return redirect(url_for('learn.topics'))

    materials = StudyMaterial.query.filter_by(topic_id=topic_id)\
                                    .order_by(StudyMaterial.uploaded_at.desc()).all()

    return render_template(
        'learn/explanation.html',
        topic=topic,
        explanation=explanation_data,
        materials=materials,
    )


@learn_bp.route('/api/chat', methods=['POST'])
@login_required
def chat():
    data = request.get_json()
    if not data or not data.get('query'):
        return jsonify({'error': 'No query provided'}), 400
    
    query = data['query']
    try:
        reply = ask_general_doubt(query)
        return jsonify({'reply': reply})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
