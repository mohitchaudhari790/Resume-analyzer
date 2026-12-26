"""Transparent, local rule-based scoring for mock interview practice answers."""

import re


EVALUATOR_NAME = 'Rule-based rubric (not an LLM)'
RUBRIC_DESCRIPTION = (
    'Relevance (0–35), completeness (0–25), clarity (0–25), and examples/evidence '
    '(0–15). Technical correctness is not assessed by this rule-based evaluator.'
)
STOP_WORDS = {
    'about', 'after', 'also', 'and', 'are', 'been', 'between', 'could', 'describe',
    'difference', 'does', 'explain', 'from', 'have', 'how', 'into', 'that', 'the',
    'their', 'then', 'there', 'these', 'they', 'this', 'those', 'through', 'what',
    'when', 'where', 'which', 'while', 'with', 'would', 'your',
}
EVIDENCE_TERMS = {
    'example', 'project', 'implemented', 'built', 'designed', 'measured', 'result',
    'impact', 'metric', 'tradeoff', 'trade-off', 'because', 'tested', 'learned',
}


def _words(text):
    return re.findall(r"[a-zA-Z0-9+#.-]+", (text or '').casefold())


def evaluate_answer(question, answer, skill=''):
    """Return a structured score and actionable, non-LLM feedback."""
    answer = (answer or '').strip()
    answer_words = _words(answer)
    if not answer_words:
        return {
            'score': 0,
            'components': {
                'relevance': 0,
                'completeness': 0,
                'clarity': 0,
                'examples': 0,
                'technical_correctness': 'Not assessed',
            },
            'strengths': [],
            'missing_concepts': [],
            'improvements': ['Provide an answer before requesting rubric feedback.'],
            'example_answer': (
                'Outline the core concept, explain your reasoning, and add a concrete '
                'example with its outcome. This is a structure, not a verified answer.'
            ),
        }

    answer_terms = {word for word in answer_words if len(word) >= 3}
    question_terms = {
        word for word in _words(f'{question} {skill}')
        if len(word) >= 4 and word not in STOP_WORDS and not word.isdigit()
    }
    matched_terms = answer_terms & question_terms
    expected_terms = min(5, len(question_terms))
    relevance = min(35, round(35 * len(matched_terms) / max(1, expected_terms)))

    word_count = len(answer_words)
    completeness = 5 if word_count < 15 else 12 if word_count < 35 else 19 if word_count < 65 else 25

    sentences = [sentence.strip() for sentence in re.split(r'[.!?]+', answer) if sentence.strip()]
    if word_count < 10:
        clarity = 5
    elif len(sentences) >= 2 and word_count / len(sentences) <= 35:
        clarity = 25
    elif len(sentences) >= 2:
        clarity = 18
    else:
        clarity = 12

    evidence_hits = sum(1 for term in EVIDENCE_TERMS if term in answer.casefold())
    has_number = bool(re.search(r'\b\d+(?:\.\d+)?%?\b', answer))
    examples = min(15, evidence_hits * 4 + (3 if has_number else 0))
    score = min(100, relevance + completeness + clarity + examples)

    strengths = []
    if relevance >= 21:
        strengths.append('The response uses several terms related to the question.')
    if completeness >= 19:
        strengths.append('The response provides enough detail to develop the explanation.')
    if clarity >= 18:
        strengths.append('The response is organized into multiple readable sentences.')
    if examples >= 8:
        strengths.append('The response includes evidence or an example cue.')
    if not strengths:
        strengths.append('The response is saved and ready for further development.')

    missing_concepts = sorted(question_terms - answer_terms)[:6]
    improvements = []
    if relevance < 21:
        improvements.append('Address the key terms in the question more directly.')
    if completeness < 19:
        improvements.append('Add the steps behind your reasoning and explain why you chose them.')
    if clarity < 18:
        improvements.append('Organize the answer into short sentences: concept, approach, then outcome.')
    if examples < 8:
        improvements.append('Add a concrete project or scenario and describe its result.')
    if not improvements:
        improvements.append('Keep the explanation focused and be ready to clarify the trade-offs.')

    concepts = ', '.join(missing_concepts) if missing_concepts else 'the key concepts from the question'
    example_answer = (
        f'A stronger response could explicitly address {concepts}. For example: '
        '“I would first explain the core concept, then describe how I applied it in a '
        'specific project. I would validate the outcome with an appropriate test or '
        'metric and explain the trade-off I considered.” This is a response structure, '
        'not a technically verified answer.'
    )

    return {
        'score': score,
        'components': {
            'relevance': relevance,
            'completeness': completeness,
            'clarity': clarity,
            'examples': examples,
            'technical_correctness': 'Not assessed',
        },
        'strengths': strengths,
        'missing_concepts': missing_concepts,
        'improvements': improvements,
        'example_answer': example_answer,
    }
