from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user
from app import db
from app.models import Attempt
from app.services.ai_service import generate_quiz
from app.services.quiz_engine import score_quiz

quiz_bp = Blueprint('quiz', __name__, url_prefix='/quiz')

TOPIC_NAMES = {
    'dsa': 'Data Structures & Algorithms',
    'dbms': 'Database Management Systems',
    'ai': 'Artificial Intelligence',
    'os': 'Operating Systems',
    'cn': 'Computer Networks',
    'oops': 'Object-Oriented Programming',
}

@quiz_bp.route('/')
@login_required
def quiz_index():
    # Keep it simple: direct users to the topics page to pick a quiz.
    flash('Select a topic below to explore it and start a quiz.', 'info')
    return redirect(url_for('learn.topics'))



# Simple in-memory cache to bypass 4KB Flask cookie session limits
# Key format: user_id_topic_id
QUIZ_STORE = {}
RESULT_STORE = {}

@quiz_bp.route('/start/<topic_id>')
@login_required
def start_quiz(topic_id):
    if topic_id not in TOPIC_NAMES:
        flash('Invalid topic.', 'error')
        return redirect(url_for('learn.topics'))

    topic_name = TOPIC_NAMES[topic_id]

    # Pull subtopics cached from explanation page
    subtopics = []
    expl_key = f'explanation_{topic_id}'
    if expl_key in session and 'subtopics' in session[expl_key]:
        subtopics = session[expl_key]['subtopics']

    try:
        questions = generate_quiz(topic_name, subtopics, num_questions=10)
    except Exception as e:
        flash(f'Failed to generate quiz. Please try again. ({str(e)[:80]})', 'error')
        return redirect(url_for('learn.explanation', topic_id=topic_id))

    # Store quiz data in memory (avoids 4KB cookie limit drop)
    store_key = f"{current_user.id}_{topic_id}"
    QUIZ_STORE[store_key] = {
        'topic_id': topic_id,
        'topic_name': topic_name,
        'questions': questions,
    }

    return render_template(
        'quiz/quiz.html',
        topic_id=topic_id,
        topic_name=topic_name,
        questions=questions,
        total=len(questions),
    )


@quiz_bp.route('/submit/<topic_id>', methods=['POST'])
@login_required
def submit_quiz(topic_id):
    store_key = f"{current_user.id}_{topic_id}"
    if store_key not in QUIZ_STORE:
        flash('Quiz session expired or too large. Please start again.', 'error')
        return redirect(url_for('learn.topics'))

    quiz_data = QUIZ_STORE[store_key]
    questions = quiz_data['questions']
    topic_name = quiz_data['topic_name']

    # Collect user answers from form
    user_answers = {}
    for i in range(len(questions)):
        ans = request.form.get(f'answer_{i}', '').strip().upper()
        user_answers[str(i)] = ans

    # Score the quiz
    results, score = score_quiz(questions, user_answers)

    # Persist each attempt to the database
    for result in results:
        attempt = Attempt(
            user_id=current_user.id,
            topic=topic_name,
            subtopic=result['subtopic'],
            question_text=result['question'][:500],
            user_answer=result['user_answer'],
            correct_answer=result['correct_answer'],
            is_correct=result['is_correct'],
        )
        db.session.add(attempt)
    db.session.commit()

    # Cache results in memory for the result page
    RESULT_STORE[store_key] = {
        'results': results,
        'score': score,
        'total': len(questions),
        'topic_name': topic_name,
        'topic_id': topic_id,
    }

    # Clean up quiz session data
    QUIZ_STORE.pop(store_key, None)

    return redirect(url_for('quiz.quiz_result', topic_id=topic_id))


@quiz_bp.route('/result/<topic_id>')
@login_required
def quiz_result(topic_id):
    store_key = f"{current_user.id}_{topic_id}"
    if store_key not in RESULT_STORE:
        flash('Result not found. Please take the quiz first.', 'error')
        return redirect(url_for('learn.topics'))

    data = RESULT_STORE[store_key]
    percentage = round(data['score'] / data['total'] * 100) if data['total'] > 0 else 0

    return render_template(
        'quiz/result.html',
        results=data['results'],
        score=data['score'],
        total=data['total'],
        percentage=percentage,
        topic_name=data['topic_name'],
        topic_id=topic_id,
    )
