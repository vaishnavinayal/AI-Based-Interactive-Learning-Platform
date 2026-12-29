def score_quiz(questions: list, user_answers: dict) -> tuple:
    """
    Score a quiz submission.

    Args:
        questions: list of question dicts from ai_service
        user_answers: dict mapping str(index) -> chosen option letter

    Returns:
        (results, score) where results is a list of enriched dicts
        and score is the count of correct answers.
    """
    results = []
    score = 0

    for i, question in enumerate(questions):
        user_ans = user_answers.get(str(i), '').strip().upper()
        correct_ans = question['correct_answer'].strip().upper()
        is_correct = (user_ans == correct_ans)

        if is_correct:
            score += 1

        results.append({
            'index': i,
            'question': question['question'],
            'options': question['options'],
            'user_answer': user_ans,
            'correct_answer': correct_ans,
            'is_correct': is_correct,
            'explanation': question.get('explanation', 'No explanation available.'),
            'subtopic': question.get('subtopic', 'General'),
        })

    return results, score
