import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Generate interactive multiple-choice quizzes powered by Groq")

env_key = os.getenv("GROQ_API_KEY", "")
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "Groq API Key",
        value=env_key,
        type="password",
        help="Get a free API key from console.groq.com",
    )
    model = st.selectbox(
        "Model",
        options=[
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
            "openai/gpt-oss-20b",
        ],
        index=0,
        help="llama-3.1-8b-instant offers high free-tier token limits and fast responses.",
    )

if not api_key:
    st.info("Enter your **GROQ_API_KEY** in the sidebar or environment variables to get started.")
    st.stop()

client = Groq(api_key=api_key)

with st.form("quiz_setup"):
    topic = st.text_input("Topic or study material", placeholder="e.g., Python decorators, World War II, Photosynthesis")
    col1, col2 = st.columns(2)
    with col1:
        num_questions = st.slider("Number of questions", min_value=3, max_value=10, value=5)
    with col2:
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    submitted = st.form_submit_button("Generate Quiz", type="primary")


def generate_quiz(quiz_topic: str, count: int, level: str, model_name: str) -> list[dict]:
    system_prompt = (
        "You are a quiz generator. Return ONLY valid JSON matching this schema: "
        '{"questions": [{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], '
        '"answer": "A) ...", "explanation": "..."}]}. '
        "Each item must have exactly 4 distinct options, and 'answer' must match one option string."
    )
    user_prompt = f"Create a {level} multiple-choice quiz with {count} questions about: {quiz_topic}."

    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )

    raw_content = completion.choices[0].message.content or "{}"
    parsed = json.loads(raw_content)
    questions = parsed.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid question list.")
    return questions


if submitted:
    if not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                st.session_state.quiz = generate_quiz(topic.strip(), num_questions, difficulty, model)
                st.session_state.quiz_topic = topic.strip()
                st.session_state.submitted_answers = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")

if "quiz" in st.session_state and st.session_state.quiz:
    st.divider()
    st.subheader(f"Quiz: {st.session_state.quiz_topic}")

    user_selections: dict[int, str] = {}
    for idx, item in enumerate(st.session_state.quiz):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        choice = st.radio(
            f"**Q{idx + 1}. {q_text}**",
            options=options,
            key=f"q_{idx}",
            index=None,
        )
        if choice is not None:
            user_selections[idx] = choice

    if st.button("Submit Answers", type="primary"):
        st.session_state.submitted_answers = True

    if st.session_state.get("submitted_answers"):
        questions = st.session_state.quiz
        score = 0
        st.divider()
        st.subheader("Results")

        for idx, item in enumerate(questions):
            correct = item.get("answer", "")
            explanation = item.get("explanation", "")
            picked = user_selections.get(idx)

            is_correct = picked == correct
            if is_correct:
                score += 1
                st.success(f"**Q{idx + 1}:** Correct! ({picked})")
            else:
                st.error(f"**Q{idx + 1}:** Your answer: {picked or 'No answer'} | Correct: **{correct}**")

            if explanation:
                st.caption(f"Explanation: {explanation}")

        st.metric("Final Score", f"{score} / {len(questions)}")

            if explanation:
                st.caption(f"Explanation: {explanation}")

        st.metric("Final Score", f"{score} / {len(questions)}")
