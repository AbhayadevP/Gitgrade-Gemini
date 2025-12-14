import os
from bs4 import BeautifulSoup


def test_index_exists():
    assert os.path.exists('index.html'), "index.html not found in repo root"


def test_index_has_title_and_description():
    with open('index.html', 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')
    assert soup.title and soup.title.string.strip(), "No <title> found or it's empty"
    desc = soup.find('meta', attrs={'name': 'description'})
    assert desc and desc.get('content') and desc['content'].strip(), "No meta description found"


def test_no_broken_local_links():
    with open('index.html', 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')
    links = [a.get('href') for a in soup.find_all('a', href=True)]
    local_links = [l for l in links if l and not l.startswith(('http://', 'https://', '#'))]
    for l in local_links:
        path = l.split('#')[0]
        if path == '':
            continue
        assert os.path.exists(path), f"Local link points to missing file: {path}"
