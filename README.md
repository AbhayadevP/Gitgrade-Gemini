📘 README.md — GitGrade
# 🎯 GitGrade

**GitGrade** is an AI-powered web application that evaluates GitHub repositories **like a real tech recruiter**.  
Students paste a public GitHub repository URL and instantly receive an **honest score, recruiter-style feedback, rejection reasons, and a personalized improvement roadmap**.

Built as a **hackathon MVP**, GitGrade focuses on evaluating **real-world developer signals** instead of just code volume.

---

## 🚀 Why GitGrade?

Most students have GitHub repositories but don’t know:
- How recruiters actually evaluate them
- Why their projects get ignored
- What exactly to improve to become industry-ready

**GitGrade acts as a “Repository Mirror”** — reflecting strengths, weaknesses, and hiring readiness using AI and repository metadata.

---

## ✨ Key Features

### 📊 Repository Scorecard
- Overall score (0–100)
- Skill level: **Beginner / Intermediate / Advanced**
- Medal system: **🥉 Bronze | 🥈 Silver | 🥇 Gold**

---

### 🧠 AI Recruiter Evaluation
- Short, honest summary written from a recruiter’s perspective
- Evaluates structure, documentation, testing, CI/CD, and activity

---

### 🚫 Unique Feature — Recruiter Rejection Simulator
> **What makes GitGrade stand out**

GitGrade explicitly lists the **top reasons a recruiter might reject a repository**, such as:
- No automated tests
- Weak or missing README
- Common beginner project with no differentiation
- No CI/CD or deployment readiness

This helps students understand **why they might be rejected in real hiring scenarios**, not just what to improve.

---

### ❓ Recruiter Questions Answered
- Is this project industry-ready?
- Will recruiters be impressed?
- Why / why not?

---

### 🛠️ Personalized Improvement Roadmap
Actionable guidance tailored to what’s missing in the repository:
- Improve README documentation
- Add unit / integration tests
- Improve commit practices
- Add CI/CD pipelines
- Introduce Docker or deployment readiness
- Enhance project originality

> ⚠️ The app provides **guidance**, not auto-generated code — intentionally designed for learning and improvement.

---

## 🧩 How It Works

1. User pastes a **public GitHub repository URL**
2. GitGrade fetches **repository metadata** using GitHub REST API:
   - Languages used
   - File & folder structure
   - README presence and size
   - Commit history
   - Tests and CI/CD indicators
3. A **rule-based analyzer** evaluates technical signals
4. **Groq AI (Llama 3)** simulates a recruiter’s evaluation
5. Results are displayed as:
   - Scorecard
   - Recruiter summary
   - Rejection reasons
   - Improvement roadmap

> 🔍 No full code parsing is done — the evaluation is based on realistic recruiter signals.

---

## 🛠️ Tech Stack

- **Frontend & Backend:** Streamlit (Python)
- **AI Engine:** Groq API (Llama 3 – Free Tier)
- **GitHub Data:** GitHub REST API
- **Environment Management:** python-dotenv

---

## ▶️ How to Run Locally

### 1️⃣ Clone the repository
```bash
git clone https://github.com/AbhayadevP/gitgrade.git
cd gitgrade

2️⃣ Install dependencies
pip install -r requirements.txt

3️⃣ Set environment variables

Create a .env file:

GROQ_API_KEY=your_groq_api_key_here
GITHUB_TOKEN=your_github_token_here   # optional but recommended

4️⃣ Run the app
streamlit run app.py

⚠️ Limitations (Intentional for MVP)

Does not rewrite code or generate tests

Does not perform deep static code analysis

Designed as a feedback and guidance tool, not a code fixer

These trade-offs were made to keep the system fast, honest, and recruiter-aligned.

🏁 Hackathon Context

Built in limited time as a 2-hour MVP

Focused on clarity, impact, and real-world relevance

Prioritizes honest feedback over inflated scores

👨‍💻 Author

Abhayadev P
B.Tech Final Year Student
Built with the goal of helping students understand real hiring expectations through GitHub.