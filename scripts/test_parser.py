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

result_text = raw_text.strip()
if not result_text.startswith('{') and not result_text.startswith('['):
    json_pattern = r'(\{.*?\}|\[.*?\])'
    json_matches = re.findall(json_pattern, result_text, re.DOTALL)
    chosen = None
    for jm in json_matches:
        jm_str = jm.strip()
        try:
            parsed = json.loads(jm_str)
            if isinstance(parsed, dict):
                chosen = jm_str
                break
            elif isinstance(parsed, list) and chosen is None:
                chosen = jm_str
        except Exception:
            continue
    if chosen:
        result_text = chosen

try:
    result = json.loads(result_text)
    if isinstance(result, list):
        msum = re.search(r'"summary"\s*:\s*"([\s\S]{10,500}?)"', raw_text)
        summary = msum.group(1).strip() if msum else "Partial analysis: see rejection reasons"
        partial_obj = {
            'summary': summary,
            'rejection_reasons': result[:6],
            'recruiter_questions': {
                'industry_ready': 'No - missing core practices',
                'impressive': 'No',
                'why': 'Reported issues indicate missing basics (docs, tests, CI)'
            },
            'roadmap': []
        }
        print('Converted array -> object:', partial_obj)
    else:
        print('Parsed object keys:', list(result.keys()))
except Exception as e:
    print('Parse error', e)
