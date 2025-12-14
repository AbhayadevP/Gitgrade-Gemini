import re,json
raw_text = 'Some preface text\n["Missing README","No tests"]\nSome trailing'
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
