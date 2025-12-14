import re, json
# Construct text where an inner array appears before the outer object closes
inner_array = '["Missing README","No tests"]'
outer_obj = '{"summary":"A","rejection_reasons":["Missing README","No tests"],"recruiter_questions":{"industry_ready":"No"},"roadmap":[]}'
raw_text = 'note: ' + inner_array + '\nmore text\n' + outer_obj
print('raw_text:', raw_text)

# Use the same extraction logic
result_text = raw_text.strip()
json_pattern = r'(\{.*?\}|\[.*?\])'
json_matches = re.findall(json_pattern, result_text, re.DOTALL)
print('matches found:', json_matches)
required_fields = ['summary', 'rejection_reasons', 'recruiter_questions', 'roadmap']
best = None
best_score = -1
for jm in json_matches:
    jm_str = jm.strip()
    try:
        parsed = json.loads(jm_str)
    except Exception:
        continue
    score = 0
    if isinstance(parsed, dict):
        score += sum(1 for f in required_fields if f in parsed)
        score += len(jm_str) / 10000.0
        if score > best_score:
            best_score = score
            best = jm_str
    elif isinstance(parsed, list) and best is None:
        best = jm_str
        best_score = 0

print('chosen:', best)
try:
    parsed = json.loads(best)
    print('parsed type:', type(parsed), 'keys' if isinstance(parsed, dict) else parsed)
except Exception as e:
    print('parse error on chosen', e)
