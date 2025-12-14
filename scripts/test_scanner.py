import json
raw_text = 'note: ["Missing README","No tests"]\nmore text\n{"summary":"A","rejection_reasons":["Missing README","No tests"],"recruiter_questions":{"industry_ready":"No"},"roadmap":[]}'
print('raw_text:', raw_text)

result_text = raw_text.strip()
# scanning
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

print('candidates:', candidates)
required_fields = ['summary', 'rejection_reasons', 'recruiter_questions', 'roadmap']
best = None
best_score = -1
for cand in candidates:
    jm_str = cand.strip()
    try:
        parsed = json.loads(jm_str)
    except Exception as e:
        print('parse fail for candidate', jm_str[:60], 'error', e)
        continue
    score = 0
    if isinstance(parsed, dict):
        score += sum(1 for f in required_fields if f in parsed)
        score += len(jm_str)/10000.0
        if score > best_score:
            best_score = score
            best = jm_str
    elif isinstance(parsed, list) and best is None:
        best = jm_str
        best_score = 0

print('best:', best)
try:
    parsed = json.loads(best)
    print('parsed type:', type(parsed), 'keys' if isinstance(parsed, dict) else parsed)
except Exception as e:
    print('parse error', e)
