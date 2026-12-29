from collections import defaultdict


def _accuracy_status(accuracy: float) -> str:
    """Classify an accuracy percentage into weak / average / strong."""
    if accuracy >= 75:
        return 'strong'
    elif accuracy >= 50:
        return 'average'
    else:
        return 'weak'


def analyze_attempts(attempts) -> dict:
    """
    Analyze all Attempt records for a user and return heatmap data.

    Returns:
        {
          "Topic Name": {
            "accuracy": 72.5,
            "correct": 13,
            "total": 18,
            "status": "average",
            "subtopics": {
              "Subtopic A": {"accuracy": 90.0, "correct": 9, "total": 10, "status": "strong"},
              ...
            }
          }
        }
    """
    # topic -> {correct, total}
    topic_stats = defaultdict(lambda: {'correct': 0, 'total': 0})
    # topic -> subtopic -> {correct, total}
    sub_stats = defaultdict(lambda: defaultdict(lambda: {'correct': 0, 'total': 0}))

    for attempt in attempts:
        topic = attempt.topic
        subtopic = attempt.subtopic or 'General'

        topic_stats[topic]['total'] += 1
        sub_stats[topic][subtopic]['total'] += 1

        if attempt.is_correct:
            topic_stats[topic]['correct'] += 1
            sub_stats[topic][subtopic]['correct'] += 1

    heatmap = {}
    for topic, stats in topic_stats.items():
        total = stats['total']
        correct = stats['correct']
        accuracy = round(correct / total * 100, 1) if total > 0 else 0.0

        subtopics = {}
        for subtopic, s in sub_stats[topic].items():
            st = s['total']
            sc = s['correct']
            sub_acc = round(sc / st * 100, 1) if st > 0 else 0.0
            subtopics[subtopic] = {
                'accuracy': sub_acc,
                'correct': sc,
                'total': st,
                'status': _accuracy_status(sub_acc),
            }

        heatmap[topic] = {
            'accuracy': accuracy,
            'correct': correct,
            'total': total,
            'status': _accuracy_status(accuracy),
            'subtopics': subtopics,
        }

    return heatmap


def get_weak_areas(heatmap_data: dict) -> list:
    """Return list of weak subtopic strings like 'Recursion (DSA)'."""
    weak = []
    for topic, data in heatmap_data.items():
        for subtopic, info in data['subtopics'].items():
            if info['status'] == 'weak':
                weak.append(f"{subtopic} ({topic})")
    return weak


def get_strong_areas(heatmap_data: dict) -> list:
    """Return list of strong subtopic strings."""
    strong = []
    for topic, data in heatmap_data.items():
        for subtopic, info in data['subtopics'].items():
            if info['status'] == 'strong':
                strong.append(f"{subtopic} ({topic})")
    return strong


def get_chart_data(heatmap_data: dict) -> dict:
    """
    Flatten heatmap data into Chart.js-ready arrays.
    Returns { labels, values, colors, topics }
    """
    labels, values, colors, topics = [], [], [], []

    color_map = {
        'strong': '#10b981',
        'average': '#f59e0b',
        'weak': '#ef4444',
    }

    for topic, data in heatmap_data.items():
        for subtopic, info in data['subtopics'].items():
            labels.append(f"{subtopic}")
            values.append(info['accuracy'])
            colors.append(color_map[info['status']])
            topics.append(topic)

    return {
        'labels': labels,
        'values': values,
        'colors': colors,
        'topics': topics,
    }
