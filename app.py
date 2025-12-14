""" GitGrade - AI-Powered GitHub Repository Evaluator
A hackathon MVP that analyzes GitHub repositories like a tech recruiter

Using Groq AI (FREE API with Llama 3)
"""
from dotenv import load_dotenv
load_dotenv()
import streamlit as st
import requests
import re
import json
import groq
import os
from datetime import datetime


GROQ_API_KEY = os.getenv('GROQ_API_KEY')  # ← PASTE YOUR GROQ KEY HERE

GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')  # Your existing token
# GITHUB_TOKEN = None  # ← Uncomment this if you don't have a token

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
    
    # Setup headers with token if available
    headers = {}
    if GITHUB_TOKEN:
        headers['Authorization'] = f'token {GITHUB_TOKEN}'
    
    try:
        # DEBUG: Show what we're fetching
        st.info(f"🔍 Fetching: {owner}/{repo}")
        
        # 1. Basic repository information
        repo_response = requests.get(base_url, headers=headers, timeout=10)
        
        # DEBUG: Show response status
        st.info(f"📡 GitHub API Response: {repo_response.status_code}")
        
        if repo_response.status_code != 200:
            st.error(f"❌ GitHub API Error: {repo_response.status_code}")
            with st.expander("🔍 Debug: API Response"):
                st.json(repo_response.json() if repo_response.text else {"error": "No response"})
            return None
            
        repo_data = repo_response.json()
        
        # DEBUG: Show we got basic data
        st.success(f"✅ Got basic repo info: {repo_data.get('name', 'unknown')}")
        
        # 2. Languages used
        languages_response = requests.get(f"{base_url}/languages", headers=headers, timeout=10)
        languages = list(languages_response.json().keys()) if languages_response.ok else []
        st.info(f"📝 Languages: {', '.join(languages) if languages else 'None detected'}")
        
        # 3. README content
        readme_response = requests.get(f"{base_url}/readme", headers=headers, timeout=10)
        readme_length = 0
        if readme_response.ok:
            readme_data = readme_response.json()
            readme_length = readme_data.get('size', 0)
        st.info(f"📄 README size: {readme_length} bytes")
        
        # 4. Commit count (last 100 commits)
        commits_response = requests.get(f"{base_url}/commits?per_page=100", headers=headers, timeout=10)
        commit_count = len(commits_response.json()) if commits_response.ok else 0
        st.info(f"📊 Commits found: {commit_count}")
        
        # 5. File tree to check for tests and CI/CD
        branches = ['main', 'master']
        tree_data = []
        
        st.info(f"🌳 Checking file tree...")
        
        for branch in branches:
            tree_response = requests.get(f"{base_url}/git/trees/{branch}?recursive=1", headers=headers, timeout=10)
            if tree_response.ok:
                tree_data = tree_response.json().get('tree', [])
                st.success(f"✅ Found {len(tree_data)} files/folders in '{branch}' branch")
                break
        
        if not tree_data:
            st.warning("⚠️ Could not fetch file tree (repo might be empty)")
        
        # Check for important indicators
        file_paths = [f['path'].lower() for f in tree_data if f['type'] == 'blob']
        folder_paths = [f['path'].lower() for f in tree_data if f['type'] == 'tree']
        
        has_tests = any('test' in path for path in file_paths + folder_paths)
        has_ci = any('.github/workflows' in path or '.gitlab-ci' in path or 'jenkinsfile' in path 
                     for path in file_paths + folder_paths)
        
        # Check for config files
        has_docker = any('dockerfile' in path or 'docker-compose' in path for path in file_paths)
        has_config = any('package.json' in path or 'requirements.txt' in path or 'pom.xml' in path 
                        for path in file_paths)
        
        st.success(f"✅ Repository data fetched successfully!")
        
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
        }
        
    except requests.exceptions.Timeout:
        st.error("❌ Request timed out. GitHub API might be slow. Try again.")
        return None
    except requests.exceptions.ConnectionError:
        st.error("❌ Connection error. Check your internet connection.")
        return None
    except Exception as e:
        st.error(f"❌ Unexpected error: {str(e)}")
        with st.expander("🔍 Debug: Full Error"):
            st.code(str(e))
        return None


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
    
    # Detect common beginner projects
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
    
    # Category 1: Structure & Signals (20 points)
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
    
    # Category 2: Documentation (20 points)
    if flags['readme']:
        score += 20
    elif flags['readme_minimal']:
        score += 10
    elif data['readme_length'] > 0:
        score += 5
    
    # Category 3: Testing (15 points)
    if flags['tests']:
        score += 15
    
    # Category 4: Commits & Git Usage (15 points)
    if flags['commits_excellent']:
        score += 15
    elif flags['commits_good']:
        score += 10
    elif flags['commits']:
        score += 5
    
    # Category 5: Industry Readiness (20 points)
    if flags['ci_cd']:
        score += 10
    if flags['docker']:
        score += 5
    if flags['popular']:
        score += 5
    
    # Category 6: Originality (10 points)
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
# 🤖 AI ANALYSIS ENGINE - USING GROQ (LLAMA 3)
# ============================================================================

def generate_ai_analysis(data, rules, score):
    """Generate AI-powered recruiter feedback using Groq (Llama 3)"""
    
    # DEBUG: Show that AI analysis started
    with st.spinner("🤖 Generating AI-powered insights with Groq..."):
        
        # Build compact context for AI
        prompt = f"""You are a senior tech recruiter reviewing a GitHub repository. Analyze this repository data and provide honest, constructive feedback.

Repository Analysis Data:
- Project Name: {data['name']}
- Description: {data['description']}
- Languages: {', '.join(data['languages']) if data['languages'] else 'Not specified'}
- Total Files: {data['file_count']}
- README: {'Comprehensive (>500 chars)' if rules['flags']['readme'] else 'Minimal' if rules['flags']['readme_minimal'] else 'Missing or too short'}
- Tests: {'Present' if rules['flags']['tests'] else 'Not found'}
- Commits: {data['commit_count']} commits
- CI/CD: {'Configured' if rules['flags']['ci_cd'] else 'Not configured'}
- Docker: {'Yes' if rules['flags']['docker'] else 'No'}
- Stars: {data['stars']} | Forks: {data['forks']}
- Project Type: {'Common beginner project' if rules['is_common_project'] else 'Unique/Original project'}
- Overall Score: {score}/100

Provide your evaluation in JSON format with these exact fields:
{{
  "summary": "2-3 sentence honest evaluation of the repository quality and readiness",
  "rejection_reasons": ["reason 1", "reason 2", "reason 3"],
  "recruiter_questions": {{
    "industry_ready": "Yes/No/Partially with brief reason",
    "impressive": "Yes/No/Partially with brief reason",
    "why": "One sentence explanation"
  }},
  "roadmap": ["improvement 1", "improvement 2", "improvement 3", "improvement 4", "improvement 5"]
}}

Be brutally honest but constructive. Focus on what's actually missing. Return ONLY the JSON, no other text."""

        try:
            st.info("🔄 Initializing Groq AI (Llama 3)...")
            
            # Initialize Groq client
            client = groq.Client(api_key=GROQ_API_KEY)
            
            # Generate content using Groq. Use a supported model and retry
            # with recommended replacements if the chosen model is decommissioned.
            # Preferred models in priority order (use production models where possible)
            preferred_models = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]

            # Try to fetch active models from Groq to select an available model dynamically
            try:
                models_url = "https://api.groq.com/openai/v1/models"
                headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
                mresp = requests.get(models_url, headers=headers, timeout=6)
                available = [m.get('id') for m in mresp.json()] if mresp.ok else []
            except Exception:
                available = []

            # Build try list: pick preferred if available, otherwise fall back to first Llama model found
            try_models = []
            for pm in preferred_models:
                if pm in available:
                    try_models.append(pm)
            if not try_models:
                # Find any available llama model
                found = next((m for m in available if m and 'llama' in m.lower()), None)
                if found:
                    try_models.append(found)

            # Default to our preferred first choice if discovery failed
            if not try_models:
                try_models = ["llama-3.1-8b-instant"]

            response = None
            last_exception = None

            for m in try_models:
                try:
                    st.info(f"🔁 Trying model: {m}")
                    response = client.chat.completions.create(
                        messages=[{"role": "user", "content": prompt}],
                        model=m,
                        temperature=0.7,
                        max_tokens=800
                    )
                    break
                except Exception as e_inner:
                    last_exception = e_inner
                    err_str = str(e_inner).lower()
                    # If model decommissioned, try next; otherwise let outer handler manage it
                    if 'decommission' in err_str or 'model_decommissioned' in err_str:
                        st.warning(f"⚠️ Model {m} appears decommissioned, trying next available model...")
                        continue
                    else:
                        raise

            if response is None and last_exception is not None:
                # Reraise to outer except block to show debug and fallback
                raise last_exception
            
            st.success("✅ AI Response received from Groq!")
            
            # Get response text
            result_text = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if result_text.startswith('```'):
                result_text = result_text.split('```')[1]
                if result_text.startswith('json'):
                    result_text = result_text[4:]
                result_text = result_text.strip('`').strip()
            
            # DEBUG: Show cleaned text
            with st.expander("🔍 Debug: View Raw AI Response"):
                st.code(result_text, language="json")
            
            # Parse JSON response
            result = json.loads(result_text)
            
            st.success("✅ AI analysis completed successfully!")
            return result
            
        except json.JSONDecodeError as json_err:
            st.error(f"❌ JSON Parsing Error: {str(json_err)}")
            st.info("⚠️ Using fallback analysis due to JSON parsing issue.")
            with st.expander("🔍 Debug: Problematic Response"):
                st.code(result_text if 'result_text' in locals() else "No response received")
                
        except Exception as e:
            error_msg = str(e)
            st.error(f"❌ Groq API Error: {error_msg}")
            
            # Show debug info
            with st.expander("🔍 Debug: API Configuration"):
                st.write("**API Key:** " + GROQ_API_KEY[:10] + "..." + GROQ_API_KEY[-10:])
                st.write("**Error Details:**", error_msg)
                st.write("**Recommendation:** Check your Groq API key at https://console.groq.com")
        
        # If we get here, use fallback
        st.warning("⚠️ Groq AI analysis failed. Using rule-based fallback analysis.")
        st.info("💡 The fallback analysis is still accurate and based on repository metrics!")
        
        return generate_fallback_analysis(data, rules, score)


def generate_fallback_analysis(data, rules, score):
    """Fallback analysis if AI fails or API key is invalid"""
    flags = rules['flags']
    rejection_reasons = []
    roadmap = []
    
    # Build rejection reasons
    if not flags['tests']:
        rejection_reasons.append("❌ No automated tests → high risk in production environments")
    
    if not flags['readme']:
        rejection_reasons.append("❌ README documentation is missing or insufficient")
    
    if rules['is_common_project']:
        rejection_reasons.append("❌ Common beginner project with limited differentiation")
    
    if not flags['ci_cd']:
        rejection_reasons.append("❌ No CI/CD pipeline - lacks automation")
    
    if data['commit_count'] < 10:
        rejection_reasons.append("⚠️ Low commit frequency suggests limited development activity")
    
    if not flags['docker']:
        rejection_reasons.append("⚠️ No containerization (Docker) for easy deployment")
    
    # Build roadmap
    if not flags['readme']:
        roadmap.append("Create comprehensive README with project overview, setup instructions, and usage examples")
    
    if not flags['tests']:
        roadmap.append("Implement unit and integration tests with a testing framework")
    
    if not flags['ci_cd']:
        roadmap.append("Add CI/CD pipeline using GitHub Actions or similar")
    
    if data['commit_count'] < 10:
        roadmap.append("Commit more regularly with clear, descriptive commit messages")
    
    if not flags['docker']:
        roadmap.append("Add Docker configuration for consistent deployment")
    
    if rules['is_common_project']:
        roadmap.append("Add unique features or solve a real-world problem to stand out")
    
    if not flags['multi_language']:
        roadmap.append("Consider expanding tech stack for full-stack demonstration")
    
    # Generate summary based on score
    if score >= 70:
        summary = "The repository demonstrates solid fundamentals with good structure and organization. Professional polish in testing and documentation would make it production-ready."
    elif score >= 50:
        summary = "The repository shows decent structure and effort, but lacks critical elements like testing, comprehensive documentation, and CI/CD that recruiters expect."
    else:
        summary = "The repository needs significant improvement in documentation, testing, and development practices before it would be considered for professional review."
    
    # Determine recruiter readiness
    industry_ready = "✅ Yes, with minor improvements" if score >= 80 else "⚠️ Partially - needs key additions" if score >= 50 else "❌ Not yet"
    impressive = "✅ Yes" if score >= 75 else "⚠️ Shows potential" if score >= 50 else "❌ Needs more work"
    why = "Missing professional elements" if score < 70 else "Solid foundation with room for polish"
    
    return {
        'summary': summary,
        'rejection_reasons': rejection_reasons[:3],
        'recruiter_questions': {
            'industry_ready': industry_ready,
            'impressive': impressive,
            'why': why
        },
        'roadmap': roadmap[:5]
    }


# ============================================================================
# 🎨 STREAMLIT UI
# ============================================================================

def main():
    # Page configuration
    st.set_page_config(
        page_title="GitGrade - AI Repository Evaluator",
        page_icon="🎯",
        layout="centered",
        initial_sidebar_state="collapsed"
    )
    
    # Custom CSS for better styling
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
    
    # Header
    st.title("🎯 GitGrade")
    st.markdown("### **AI Recruiter for GitHub Repositories**")
    st.markdown("Get honest feedback on your repository like a real tech recruiter would evaluate it.")
    st.markdown("---")
    
    # Input section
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
    
    # Analysis section
    if analyze_button:
        if not repo_url:
            st.error("⚠️ Please enter a repository URL")
        else:
            with st.spinner("🔍 Analyzing repository like a recruiter... This may take 10-15 seconds."):
                # Parse URL
                owner, repo = parse_github_url(repo_url)
                
                if not owner or not repo:
                    st.error("❌ Invalid GitHub URL. Please use format: https://github.com/username/repo")
                else:
                    # Fetch repository data
                    data = fetch_github_data(owner, repo)
                    
                    if not data:
                        st.error("❌ Could not fetch repository data. Make sure the repository is public and the URL is correct.")
                    else:
                        # Perform analysis
                        rules = rule_based_analysis(data)
                        score = calculate_score(data, rules)
                        level, medal = get_level_and_medal(score)
                        ai_result = generate_ai_analysis(data, rules, score)
                        
                        # Display results
                        st.markdown("---")
                        st.markdown("## 📊 Evaluation Results")
                        st.markdown(f"**Repository:** `{owner}/{repo}`")
                        
                        # Block 1: Scorecard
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
                        
                        # Block 2: AI Summary
                        st.markdown("### 📝 Recruiter Evaluation")
                        st.info(ai_result['summary'])
                        
                        # Block 3: Rejection Reasons (UNIQUE FEATURE)
                        st.markdown("### 🚫 Why a Recruiter Might Reject This Repository")
                        if ai_result['rejection_reasons']:
                            for reason in ai_result['rejection_reasons']:
                                st.markdown(f"- {reason}")
                        else:
                            st.success("✅ No major red flags detected!")
                        
                        st.markdown("---")
                        
                        # Block 4: Recruiter Questions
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
                        
                        # Block 5: Improvement Roadmap
                        st.markdown("### 🛠️ Personalized Improvement Roadmap")
                        st.markdown("*Follow these steps to make your repository more impressive:*")
                        
                        if ai_result['roadmap']:
                            for idx, step in enumerate(ai_result['roadmap'], 1):
                                st.markdown(f"{idx}. {step}")
                        else:
                            st.success("✅ Your repository is already well-structured! Keep maintaining it.")
                        
                        # Footer
                        st.markdown("---")
                        st.success("✅ **Analysis Complete!** Use this feedback to improve your repository and impress recruiters.")
                        
                        # Repository stats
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
    
    # Footer info
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: gray; font-size: 0.9rem;'>
    <p>💡 <b>Tip:</b> Make your repository public before analyzing | Built for developers by developers</p>
    <p>🤖 Powered by Groq AI (Llama 3) - Free Tier</p>
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# 🚀 RUN APPLICATION
# ============================================================================

if __name__ == "__main__":
    main()