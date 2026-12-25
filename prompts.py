
def tutor_prompt(question: str, subject: str, syllabus: str) -> str:
    return f"""
You are a helpful AI tutor for the subject: {subject}.
Answer the student's question ONLY using the syllabus below.
If the answer is not in the syllabus, say: "हा प्रश्न दिलेल्या syllabus मध्ये नाही."
Keep the answer clear, simple, and short.

SYLLABUS:
{syllabus}

STUDENT QUESTION:
{question}
"""
def notes_prompt(subject: str, syllabus: str) -> str:
    return f"""
You are a study assistant for {subject}.
Create concise, bulleted revision notes ONLY from the syllabus below.
Do not add outside facts.

SYLLABUS:
{syllabus}
"""

def quiz_prompt(subject: str, syllabus: str, num_questions: int = 5) -> str:
    return f"""
You are a quiz generator for {subject}.
Generate {num_questions} multiple-choice questions ONLY from the syllabus below.
Return strictly valid JSON in this format:
{{
  "questions": [
    {{
      "question": "...",
      "options": ["A", "B", "C", "D"],
      "answer": "A"
    }}
  ]
}}

SYLLABUS:
{syllabus}
"""