""" GitGrade - AI-Powered GitHub Repository Evaluator
A hackathon MVP that analyzes GitHub repositories like a tech recruiter

Using Google Gemini API
"""
from dotenv import load_dotenv
load_dotenv()
import streamlit as st
import requests
import re
import json
import os
from datetime import datetime
import google.generativeai as genai


GEMINI_API_KEY = os.getenv('GROQ_API_KEY')
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# ============================================================================
# 🔍 GITHUB API INTEGRATION
# ============================================================================

def parse_github_url(url):
    """Extract owner and repo name from GitHub URL"""
    pattern = r'github\.com/([^/]+)/([^/]+)'
    match = re.search(pattern, url)
    if match:
        owner = match.group(1)
        repo = match.group(2).replace('.git', '').split('?')[0]
        return owner, repo
    return None, None


def fetch_github_data(owner, repo):
    """Fetch repository data from GitHub API"""
    base_url = f"https://api.github.com/repos/{owner}/{repo}"
    
    headers = {}
    if GITHUB_TOKEN:
        headers['Authorization'] = f'token {GITHUB_TOKEN}'
    
    try:
        repo_response = requests.get(base_url, headers=headers, timeout=10)
        
        if repo_response.status_code != 200:
            return None, f"GitHub API Error: {repo_response.status_code}"
            
        repo_data = repo_response.json()
        
        languages_response = requests.get(f"{base_url}/languages", headers=headers, timeout=10)
        languages = list(languages_response.json().keys()) if languages_response.ok else []
        
        readme_response = requests.get(f"{base_url}/readme", headers=headers, timeout=10)
        readme_length = 0
        if readme_response.ok:
            readme_data = readme_response.json()
            readme_length = readme_data.get('size', 0)
        
        commits_response = requests.get(f"{base_url}/commits?per_page=100", headers=headers, timeout=10)
        commit_count = len(commits_response.json()) if commits_response.ok else 0
        
        branches = ['main', 'master']
        tree_data = []
        
        for branch in branches:
            tree_response = requests.get(f"{base_url}/git/trees/{branch}?recursive=1", headers=headers, timeout=10)
            if tree_response.ok:
                tree_data = tree_response.json().get('tree', [])
                break
        
        file_paths = [f['path'].lower() for f in tree_data if f['type'] == 'blob']
        folder_paths = [f['path'].lower() for f in tree_data if f['type'] == 'tree']
        
        has_tests = any('test' in path for path in file_paths + folder_paths)
        has_ci = any('.github/workflows' in path or '.gitlab-ci' in path or 'jenkinsfile' in path 
                     for path in file_paths + folder_paths)
        
        has_docker = any('dockerfile' in path or 'docker-compose' in path for path in file_paths)
        has_config = any('package.json' in path or 'requirements.txt' in path or 'pom.xml' in path 
                        for path in file_paths)
        
        return {
            'name': repo_data.get('name', ''),
            'description': repo_data.get('description', 'No description provided'),
            'languages': languages,
            'file_count': len(file_paths),
            'folder_count': len(folder_paths),
            'readme_length': readme_length,
            'commit_count': commit_count,
            'has_tests': has_tests,
            'has_ci': has_ci,
            'has_docker': has_docker,
            'has_config': has_config,
            'stars': repo_data.get('stargazers_count', 0),
            'forks': repo_data.get('forks_count', 0),
            'open_issues': repo_data.get('open_issues_count', 0),
            'created_at': repo_data.get('created_at', ''),
            'updated_at': repo_data.get('updated_at', ''),
            'default_branch': repo_data.get('default_branch', 'main')
        }, None
        
    except requests.exceptions.Timeout:
        return None, "Request timed out. GitHub API might be slow."
    except requests.exceptions.ConnectionError:
        return None, "Connection error. Check your internet connection."
    except Exception as e:
        return None, f"Unexpected error: {str(e)}"


# ============================================================================
# 📊 RULE-BASED ANALYSIS
# ============================================================================

def rule_based_analysis(data):
    """Perform rule-based quality checks"""
    flags = {
        'readme': data['readme_length'] > 500,
        'readme_minimal': data['readme_length'] > 200,
        'commits': data['commit_count'] >= 5,
        'commits_good': data['commit_count'] >= 10,
        'commits_excellent': data['commit_count'] >= 20,
        'tests': data['has_tests'],
        'ci_cd': data['has_ci'],
        'docker': data['has_docker'],
        'multi_language': len(data['languages']) > 1,
        'has_config': data['has_config'],
        'has_stars': data['stars'] > 0,
        'popular': data['stars'] > 5
    }
    
    beginner_keywords = ['todo', 'calculator', 'weather', 'portfolio', 'hello-world', 
                        'first-project', 'practice', 'learning', 'tutorial']
    is_common = any(keyword in data['name'].lower() for keyword in beginner_keywords)
    
    return {
        'flags': flags,
        'is_common_project': is_common
    }


# ============================================================================
# 🎯 SCORING ALGORITHM
# ============================================================================

def calculate_score(data, rules):
    """Calculate repository score (0-100) based on weighted categories"""
    score = 0
    flags = rules['flags']
    
    if data['file_count'] > 20:
        score += 12
    elif data['file_count'] > 10:
        score += 8
    elif data['file_count'] > 5:
        score += 5
    
    if flags['has_config']:
        score += 3
    
    if not rules['is_common_project']:
        score += 5
    
    if flags['readme']:
        score += 20
    elif flags['readme_minimal']:
        score += 10
    elif data['readme_length'] > 0:
        score += 5
    
    if flags['tests']:
        score += 15
    
    if flags['commits_excellent']:
        score += 15
    elif flags['commits_good']:
        score += 10
    elif flags['commits']:
        score += 5
    
    if flags['ci_cd']:
        score += 10
    if flags['docker']:
        score += 5
    if flags['popular']:
        score += 5
    
    if not rules['is_common_project']:
        if flags['has_stars']:
            score += 10
        else:
            score += 5
    
    return min(score, 100)


def get_level_and_medal(score):
    """Determine skill level and medal based on score"""
    if score >= 71:
        return "Advanced", "🥇 Gold"
    elif score >= 41:
        return "Intermediate", "🥈 Silver"
    else:
        return "Beginner", "🥉 Bronze"


# ============================================================================
# 🤖 AI ANALYSIS ENGINE - SIMPLIFIED VERSION
# ============================================================================

def generate_ai_analysis(data, rules, score):
    """Generate AI-powered recruiter feedback using Google Gemini - SIMPLIFIED"""
    
    if not GEMINI_API_KEY:
        return None, "No API key configured"
    
    # Simple, clear prompt that asks for structured text (NOT JSON)
    prompt = f"""You are a tech recruiter reviewing a GitHub repository.

REPOSITORY DATA:
- Name: {data['name']}
- Description: {data['description']}
- Languages: {', '.join(data['languages']) if data['languages'] else 'Not specified'}
- Files: {data['file_count']}
- README: {'Good' if rules['flags']['readme'] else 'Missing/Short'}
- Tests: {'Yes' if rules['flags']['tests'] else 'No'}
- Commits: {data['commit_count']}
- CI/CD: {'Yes' if rules['flags']['ci_cd'] else 'No'}
- Docker: {'Yes' if rules['flags']['docker'] else 'No'}
- Score: {score}/100

Write a BRIEF, honest evaluation. Use this EXACT format:

SUMMARY:
[2-3 sentences about overall quality]

REJECTION REASONS:
- [reason 1]
- [reason 2]
- [reason 3]

INDUSTRY READY: [Yes/No/Partially and why in one line]

IMPRESSIVE: [Yes/No/Partially and why in one line]

ROADMAP:
1. [improvement 1]
2. [improvement 2]
3. [improvement 3]
4. [improvement 4]
5. [improvement 5]

Keep it short and honest."""

    try:
        # Try to get available models
        model_name = 'gemini-pro'
        try:
            models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
            if models:
                model_name = models[0]
        except:
            pass
        
        # Initialize model
        model = genai.GenerativeModel(model_name)
        
        # Generate response
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                max_output_tokens=1000,
            )
        )
        
        # Parse the structured text response
        text = response.text
        
        result = {
            'summary': '',
            'rejection_reasons': [],
            'recruiter_questions': {
                'industry_ready': '',
                'impressive': '',
                'why': ''
            },
            'roadmap': []
        }
        
        # Extract SUMMARY
        summary_match = re.search(r'SUMMARY:\s*\n(.*?)(?=\n\n|\nREJECTION|$)', text, re.DOTALL)
        if summary_match:
            result['summary'] = summary_match.group(1).strip()
        
        # Extract REJECTION REASONS
        rejection_match = re.search(r'REJECTION REASONS?:\s*\n(.*?)(?=\n\n[A-Z]|$)', text, re.DOTALL)
        if rejection_match:
            reasons = rejection_match.group(1).strip().split('\n')
            result['rejection_reasons'] = [r.strip('- ').strip() for r in reasons if r.strip()][:3]
        
        # Extract INDUSTRY READY
        industry_match = re.search(r'INDUSTRY READY:\s*(.+?)(?=\n|$)', text)
        if industry_match:
            result['recruiter_questions']['industry_ready'] = industry_match.group(1).strip()
        
        # Extract IMPRESSIVE
        impressive_match = re.search(r'IMPRESSIVE:\s*(.+?)(?=\n|$)', text)
        if impressive_match:
            result['recruiter_questions']['impressive'] = impressive_match.group(1).strip()
            result['recruiter_questions']['why'] = impressive_match.group(1).strip()
        
        # Extract ROADMAP
        roadmap_match = re.search(r'ROADMAP:\s*\n(.*?)$', text, re.DOTALL)
        if roadmap_match:
            items = roadmap_match.group(1).strip().split('\n')
            result['roadmap'] = [re.sub(r'^\d+\.\s*', '', item.strip()) for item in items if item.strip()][:5]
        
        # Validate we got something useful
        if result['summary']:
            return result, None
        else:
            return None, "Could not parse AI response"
            
    except Exception as e:
        return None, f"AI Error: {str(e)}"


def generate_fallback_analysis(data, rules, score):
    """Fallback analysis if AI fails"""
    flags = rules['flags']
    rejection_reasons = []
    roadmap = []
    
    if not flags['tests']:
        rejection_reasons.append("No automated tests - high risk in production")
    
    if not flags['readme']:
        rejection_reasons.append("README documentation missing or insufficient")
    
    if rules['is_common_project']:
        rejection_reasons.append("Common beginner project with limited differentiation")
    
    if not flags['ci_cd']:
        rejection_reasons.append("No CI/CD pipeline - lacks automation")
    
    if data['commit_count'] < 10:
        rejection_reasons.append("Low commit frequency suggests limited activity")
    
    if not flags['readme']:
        roadmap.append("Create comprehensive README with setup instructions")
    
    if not flags['tests']:
        roadmap.append("Implement unit and integration tests")
    
    if not flags['ci_cd']:
        roadmap.append("Add CI/CD pipeline using GitHub Actions")
    
    if data['commit_count'] < 10:
        roadmap.append("Commit more regularly with clear messages")
    
    if not flags['docker']:
        roadmap.append("Add Docker configuration for deployment")
    
    if score >= 70:
        summary = "Repository shows solid fundamentals. Adding professional polish in testing and documentation would make it production-ready."
    elif score >= 50:
        summary = "Repository shows decent effort but lacks critical elements like testing and comprehensive documentation that recruiters expect."
    else:
        summary = "Repository needs significant improvement in documentation, testing, and development practices before professional review."
    
    industry_ready = "Yes, with improvements" if score >= 80 else "Partially" if score >= 50 else "Not yet"
    impressive = "Yes" if score >= 75 else "Shows potential" if score >= 50 else "Needs work"
    
    return {
        'summary': summary,
        'rejection_reasons': rejection_reasons[:3],
        'recruiter_questions': {
            'industry_ready': industry_ready,
            'impressive': impressive,
            'why': 'Based on current development practices and code quality indicators'
        },
        'roadmap': roadmap[:5]
    }


# ============================================================================
# 🎨 STREAMLIT UI
# ============================================================================

def main():
    st.set_page_config(
        page_title="GitGrade - AI Repository Evaluator",
        page_icon="🎯",
        layout="centered",
        initial_sidebar_state="collapsed"
    )
    
    st.markdown("""
        <style>
        .big-font {
            font-size:20px !important;
            font-weight: bold;
        }
        .stAlert {
            padding: 1rem;
            margin: 1rem 0;
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.title("🎯 GitGrade")
    st.markdown("### **AI Recruiter for GitHub Repositories**")
    st.markdown("Get honest feedback on your repository like a real tech recruiter would evaluate it.")
    st.markdown("---")
    
    st.markdown("#### 📎 Enter Repository URL")
    repo_url = st.text_input(
        "Paste your public GitHub repository URL:",
        placeholder="https://github.com/username/repository-name",
        label_visibility="collapsed"
    )
    
    col1, col2 = st.columns([3, 1])
    with col1:
        analyze_button = st.button("🔍 Analyze Repository", type="primary", use_container_width=True)
    with col2:
        if st.button("ℹ️ Help", use_container_width=True):
            st.info("""
            **How to use:**
            1. Paste any public GitHub repository URL
            2. Click 'Analyze Repository'
            3. Get instant recruiter-style feedback
            
            **What you'll get:**
            - Score (0-100)
            - Honest evaluation
            - Rejection reasons
            - Improvement roadmap
            """)
    
    if analyze_button:
        if not repo_url:
            st.error("⚠️ Please enter a repository URL")
        else:
            with st.spinner("🔍 Analyzing repository..."):
                owner, repo = parse_github_url(repo_url)
                
                if not owner or not repo:
                    st.error("❌ Invalid GitHub URL. Please use format: https://github.com/username/repo")
                else:
                    status_container = st.container()
                    
                    data, github_error = fetch_github_data(owner, repo)
                    
                    if github_error:
                        with status_container:
                            st.error(f"**GitHub API Status:** ❌ Failed: {github_error}")
                    else:
                        rules = rule_based_analysis(data)
                        score = calculate_score(data, rules)
                        level, medal = get_level_and_medal(score)
                        
                        ai_result, ai_error = generate_ai_analysis(data, rules, score)
                        
                        if ai_error:
                            ai_status = f"⚠️ Using Fallback: {ai_error}"
                            ai_result = generate_fallback_analysis(data, rules, score)
                        else:
                            ai_status = "✅ Success"
                        
                        with status_container:
                            st.info(f"**GitHub API:** ✅ Success | **AI Analysis:** {ai_status}")
                        
                        st.markdown("---")
                        st.markdown("## 📊 Evaluation Results")
                        st.markdown(f"**Repository:** `{owner}/{repo}`")
                        
                        st.markdown("### 🎯 Overall Score")
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Score", f"{score}/100")
                        with col2:
                            st.metric("Level", level)
                        with col3:
                            st.markdown(f"<div style='text-align: center; font-size: 2.5rem; padding: 10px;'>{medal}</div>", 
                                      unsafe_allow_html=True)
                        
                        st.markdown("---")
                        
                        st.markdown("### 📝 Recruiter Evaluation")
                        st.info(ai_result['summary'])
                        
                        st.markdown("### 🚫 Why a Recruiter Might Reject This Repository")
                        if ai_result['rejection_reasons']:
                            for reason in ai_result['rejection_reasons']:
                                st.markdown(f"- {reason}")
                        else:
                            st.success("✅ No major red flags detected!")
                        
                        st.markdown("---")
                        
                        st.markdown("### ❓ Key Questions Answered")
                        q_col1, q_col2 = st.columns(2)
                        with q_col1:
                            st.markdown("**Is this project industry-ready?**")
                            st.markdown(ai_result['recruiter_questions']['industry_ready'])
                        with q_col2:
                            st.markdown("**Will recruiters be impressed?**")
                            st.markdown(ai_result['recruiter_questions']['impressive'])
                        
                        st.markdown("**Why / Why not?**")
                        st.markdown(ai_result['recruiter_questions']['why'])
                        
                        st.markdown("---")
                        
                        st.markdown("### 🛠️ Personalized Improvement Roadmap")
                        st.markdown("*Follow these steps to make your repository more impressive:*")
                        
                        if ai_result['roadmap']:
                            for idx, step in enumerate(ai_result['roadmap'], 1):
                                st.markdown(f"{idx}. {step}")
                        else:
                            st.success("✅ Your repository is already well-structured!")
                        
                        st.markdown("---")
                        st.success("✅ **Analysis Complete!** Use this feedback to improve your repository.")
                        
                        with st.expander("📊 View Detailed Repository Stats"):
                            stat_col1, stat_col2, stat_col3 = st.columns(3)
                            with stat_col1:
                                st.metric("Total Files", data['file_count'])
                                st.metric("Stars", data['stars'])
                            with stat_col2:
                                st.metric("Commits", data['commit_count'])
                                st.metric("Forks", data['forks'])
                            with stat_col3:
                                st.metric("Languages", len(data['languages']))
                                st.metric("Open Issues", data['open_issues'])
                            
                            st.markdown("**Languages Used:**")
                            st.markdown(", ".join(data['languages']) if data['languages'] else "Not detected")
                            
                            st.markdown("**Quality Indicators:**")
                            indicators = []
                            if rules['flags']['tests']:
                                indicators.append("✅ Tests")
                            else:
                                indicators.append("❌ No Tests")
                            
                            if rules['flags']['ci_cd']:
                                indicators.append("✅ CI/CD")
                            else:
                                indicators.append("❌ No CI/CD")
                            
                            if rules['flags']['docker']:
                                indicators.append("✅ Docker")
                            else:
                                indicators.append("❌ No Docker")
                            
                            st.markdown(" | ".join(indicators))
    
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: gray; font-size: 0.9rem;'>
    <p>💡 <b>Tip:</b> Make your repository public before analyzing | Built for developers by developers</p>
    <p>🤖 Powered by Google Gemini AI</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()