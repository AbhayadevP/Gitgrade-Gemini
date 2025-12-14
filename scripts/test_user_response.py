import re, json
raw_text = '''{
  "summary": "This repository demonstrates a very basic understanding of version control, with significant gaps in professional development practices. The lack of a description, README, tests, and CI/CD, combined with minimal commits and a single language (HTML), indicates it's not ready for industry evaluation.",
  "rejection_reasons": [
    "Missing project description, making it impossible to understand the project's purpose.",
    "No README, which is fundamental for project discoverability and setup instructions.",
    "Absence of any tests, indicating a lack of focus on code quality and reliability.",
    "Very low commit count (2 commits) suggests minimal development effort or engagement.",
    "No CI/CD pipeline, a critical component for modern software delivery and quality assurance.",
    "Lack of Docker configuration, limiting portability and ease of deployment."
  ],
  "recruiter_questions": {
    "industry_ready": "No, the repository is missing nearly all standard professional development practices and documentation.",
    "impressive": "No, it lacks the depth, best practices, and features expected of a professional project.",
    "why": "It fails to demonstrate proficiency in core software engineering principles and collaborative development tools."
  },
  "roadmap": [
    "Add a comprehensive README.md explaining the project's purpose, how to run it, and any dependencies.",
    "Write a clear project description to help others understand its goal and value.",
    "Implement unit and/or integration tests to ensure code correctness and prevent regressions.",
    "Increase commit frequency and quality, showing an iterative development process.",
    "Configure a basic CI/CD pipeline (e.g., GitHub Actions) to automate builds and tests.",
    "Consider adding server-side logic (e.g., Python, Node.js) if applicable, moving beyond static HTML."
  ]
}'''

# Simulate the app's cleaning logic
result_text = raw_text.strip()
# step 1: find code blocks - not present
# step 2: scanning for candidates
candidates = []
for i, ch in enumerate(result_text):
    if ch not in '{[':
        continue
    if ch == '{':
        brace = 0
        for j in range(i, len(result_text)):
            if result_text[j] == '{':
                brace += 1
            elif result_text[j] == '}':
                brace -= 1
                if brace == 0:
                    candidates.append(result_text[i:j+1])
                    break
    else:
        bracket = 0
        for j in range(i, len(result_text)):
            if result_text[j] == '[':
                bracket += 1
            elif result_text[j] == ']':
                bracket -= 1
                if bracket == 0:
                    candidates.append(result_text[i:j+1])
                    break

print('candidates count:', len(candidates))
for c in candidates:
    print('candidate preview:', c[:80])

# Attempt to parse candidates and select best
required_fields = ['summary', 'rejection_reasons', 'recruiter_questions', 'roadmap']
best=None
best_score=-1
for cand in candidates:
    try:
        parsed = json.loads(cand)
    except Exception as e:
        print('parse fail', e)
        continue
    score = 0
    if isinstance(parsed, dict):
        score += sum(1 for f in required_fields if f in parsed)
        score += len(cand)/10000.0
        if score > best_score:
            best_score = score
            best = cand
    elif isinstance(parsed, list) and best is None:
        best = cand
        best_score = 0

print('\nselected best preview:', best[:200])
parsed = json.loads(best)
print('parsed keys:', list(parsed.keys()))
