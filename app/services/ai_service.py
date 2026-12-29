from google import genai
from google.genai import types
import json
import re
from flask import current_app


def _get_client():
    """Return a configured Gemini client."""
    return genai.Client(api_key=current_app.config['GEMINI_API_KEY'])


def _clean_json(text: str) -> str:
    """Strip markdown code fences from Gemini responses."""
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    return text.strip()


def _generate_with_fallback(prompt: str) -> str:
    """
    Call Gemini with automatic model fallback.

    Tries GEMINI_MODEL first, then each model in GEMINI_FALLBACK_MODELS in
    order, skipping models that return 429 (quota) or 503 (unavailable).
    Raises the last exception if every model fails.
    """
    client = _get_client()
    primary = current_app.config['GEMINI_MODEL']
    fallbacks = current_app.config.get('GEMINI_FALLBACK_MODELS', [])

    # Build a deduplicated ordered list: primary first, then others
    candidates = [primary] + [m for m in fallbacks if m != primary]

    last_exc = None
    for model in candidates:
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
            )
            return response.text
        except Exception as exc:
            err = str(exc).lower()
            # Retry with next model for quota exhaustion or unavailability
            if '429' in err or '503' in err or 'resource_exhausted' in err or 'unavailable' in err or 'quota' in err or 'rate limit' in err:
                last_exc = exc
                continue
            # Any other error (auth, bad request, etc.) — raise immediately
            raise

    # All models exhausted
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("No Gemini models available — check GEMINI_FALLBACK_MODELS in config.")


def get_topic_explanation(topic_name: str) -> dict:
    """
    Call Gemini to get a structured explanation for a CS topic.
    Returns a dict with: title, overview, key_concepts, real_world_use, analogy, subtopics.
    """
    prompt = f"""You are an expert computer science tutor. Explain the topic "{topic_name}" to a beginner CS student.

Return ONLY a valid JSON object with this exact structure (no markdown, no extra text):
{{
  "title": "{topic_name}",
  "overview": "2-3 sentence overview of what this topic is and why it matters",
  "key_concepts": [
    {{"name": "Concept Name", "explanation": "Clear 2-3 sentence explanation of this concept"}},
    {{"name": "Concept Name", "explanation": "Clear 2-3 sentence explanation"}},
    {{"name": "Concept Name", "explanation": "Clear 2-3 sentence explanation"}},
    {{"name": "Concept Name", "explanation": "Clear 2-3 sentence explanation"}},
    {{"name": "Concept Name", "explanation": "Clear 2-3 sentence explanation"}}
  ],
  "real_world_use": "2-3 sentences describing real-world applications of this topic",
  "analogy": "A simple, creative analogy that explains this topic to someone with no CS background",
  "subtopics": ["Subtopic1", "Subtopic2", "Subtopic3", "Subtopic4", "Subtopic5", "Subtopic6"]
}}

Make the subtopics specific and meaningful (e.g. for DSA use: "Arrays", "Recursion", "Sorting Algorithms", "Binary Trees", "Graph Traversal", "Dynamic Programming")."""

    text = _generate_with_fallback(prompt)
    text = _clean_json(text)
    return json.loads(text)


def generate_quiz(topic_name: str, subtopics: list, num_questions: int = 10) -> list:
    """
    Call Gemini to generate MCQ quiz questions with subtopic tags.
    Returns a list of question dicts.
    """
    subtopics_str = ', '.join(subtopics) if subtopics else topic_name

    prompt = f"""Generate exactly {num_questions} multiple-choice questions about "{topic_name}".
Cover these subtopics: {subtopics_str}

Return ONLY a valid JSON array (no markdown, no extra text):
[
  {{
    "question": "Clear, specific question text?",
    "options": {{
      "A": "Option A text",
      "B": "Option B text",
      "C": "Option C text",
      "D": "Option D text"
    }},
    "correct_answer": "A",
    "explanation": "Detailed explanation of why the correct answer is right and why the others are wrong (2-4 sentences)",
    "subtopic": "The specific subtopic from the list above that this question tests"
  }}
]

Rules:
- Each question must test a distinct, meaningful concept (no trivial or trick questions)
- Distribute questions evenly across all subtopics listed
- The subtopic field MUST be one of: {subtopics_str}
- Explanations must be educational and clear
- Exactly {num_questions} questions total"""

    text = _generate_with_fallback(prompt)
    text = _clean_json(text)

    # Robustly extract JSON array if there's surrounding text
    match = re.search(r'\[.*\]', text, re.DOTALL)
    if match:
        text = match.group(0)

    return json.loads(text)


def ask_general_doubt(query: str) -> str:
    """
    Call Gemini to answer a general, simple CS doubt.
    Returns plain text / markdown reply.
    """
    prompt = f"""You are a helpful, extremely concise computer science tutor. 
Please answer the following student doubt clearly and simply. Keep it short (2-4 sentences max). Do not use complex formatting.

Student Doubt: {query}"""

    return _generate_with_fallback(prompt).strip()
