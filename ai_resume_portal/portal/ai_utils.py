import re
import PyPDF2
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os

COMMON_SKILLS = [
    # IT/Software
    'python', 'java', 'javascript', 'typescript', 'react', 'angular', 'vue',
    'django', 'flask', 'fastapi', 'nodejs', 'express', 'spring', 'hibernate',
    'sql', 'postgresql', 'mysql', 'mongodb', 'redis', 'elasticsearch',
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'git',
    'html', 'css', 'bootstrap', 'tailwind', 'sass', 'webpack',
    'tensorflow', 'pytorch', 'scikit-learn', 'pandas', 'numpy',
    'rest api', 'graphql', 'microservices', 'agile', 'scrum',
    'machine learning', 'deep learning', 'nlp', 'computer vision',
    'ci/cd', 'devops', 'linux', 'bash', 'terraform', 'ansible',
    'c++', 'c#', 'php', 'ruby', 'go', 'rust', 'kotlin', 'swift',
    'android', 'ios', 'flutter', 'react native', 'unity',
    
    # Marketing & Sales
    'digital marketing', 'seo', 'sem', 'google analytics', 'facebook ads', 'content marketing', 'email marketing',
    'social media', 'salesforce', 'hubspot', 'marketo', 'sales', 'lead generation', 'customer acquisition',
    
    # Finance & Accounting
    'financial analysis', 'accounting', 'excel', 'quickbooks', 'sap', 'oracle', 'erp', 'gaap', 'ifrs', 'taxation',
    'budgeting', 'forecasting', 'risk management', 'investment analysis',
    
    # Business & Management
    'project management', 'pmp', 'agile', 'scrum', 'six sigma', 'lean', 'business analysis', 'requirements gathering',
    'stakeholder management', 'change management', 'strategy', 'leadership',
    
    # HR & Recruitment
    'recruitment', 'talent acquisition', 'onboarding', 'performance management', 'employee relations',
    'hris', 'workday', 'successfactors', 'compensation', 'benefits administration',
    
    # Design & Creative
    'photoshop', 'illustrator', 'figma', 'sketch', 'adobe xd', 'after effects', 'premiere pro',
    'graphic design', 'ui/ux', 'motion graphics', 'branding', 'typography',
    
    # Customer Service
    'customer service', 'call center', 'helpdesk', 'support', 'troubleshooting', 'ticketing', 'zendesk',
    
    # Operations
    'supply chain', 'logistics', 'inventory management', 'procurement', 'vendor management', 'operations'
]

def parse_resume(file_path):
    """Parse resume and extract text and skills"""
    text = ""
    
    if file_path.endswith('.pdf'):
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
    elif file_path.endswith('.docx'):
        doc = Document(file_path)
        text = '\n'.join([para.text for para in doc.paragraphs])
    
    text_lower = text.lower()
    detected_skills = [skill for skill in COMMON_SKILLS if skill in text_lower]
    
    return {
        'text': text,
        'skills': list(set(detected_skills))
    }

def analyze_resume(resume):
    """Advanced analysis with ATS score, completeness, success probability, career paths, improvements"""
    text = resume.parsed_text.lower()
    
    detected_skills = [skill for skill in COMMON_SKILLS if skill in text]
    
    important_keywords = ['experience', 'project', 'developed', 'managed', 'led', 
                          'achieved', 'implemented', 'designed', 'created']
    keyword_count = sum(1 for kw in important_keywords if kw in text)
    
    ats_score = min(100, len(detected_skills) * 5 + keyword_count * 3)
    
    missing_skills = ['communication', 'teamwork', 'problem solving', 'leadership']
    grammar_suggestions = [
        'Use action verbs at the start of bullet points',
        'Quantify achievements with numbers and metrics',
        'Keep resume concise (1-2 pages)',
        'Use consistent formatting throughout'
    ]
    
    keyword_suggestions = [skill for skill in COMMON_SKILLS[:15] if skill not in detected_skills]
    
    # NEW: Completeness Score
    completeness_items = {
        'skills': bool(detected_skills),
        'experience': 'experience' in text,
        'projects': 'project' in text,
        'education': 'bachelor' in text or 'master' in text or 'degree' in text,
        'certifications': any(cert in text for cert in ['aws', 'azure', 'google', 'microsoft', 'cisco']),
    }
    completeness_score = (sum(completeness_items.values()) / len(completeness_items)) * 100
    
    # NEW: Success Probability for top jobs
    career_jobs = {
        'Data Analyst': 78,
        'Backend Developer': 72,
        'Business Analyst': 65,
        'Data Scientist': 68,
        'Frontend Developer': 70,
        'DevOps Engineer': 62
    }
    if detected_skills:
        skill_primary = detected_skills[0]
        base_prob = career_jobs.get(skill_primary.title(), 60)
        success_probs = {job: int(base_prob * 0.9 + completeness_score * 0.1) for job in career_jobs}
    else:
        success_probs = {job: 50 for job in career_jobs}
    
    # NEW: Career Path Recommendation
    skill_clusters = {
        'data': ['pandas', 'numpy', 'sql', 'tableau', 'power bi'],
        'backend': ['django', 'flask', 'nodejs', 'spring', 'fastapi'],
        'frontend': ['react', 'angular', 'vue', 'javascript', 'html'],
        'devops': ['docker', 'kubernetes', 'aws', 'jenkins', 'terraform'],
        'ml': ['tensorflow', 'pytorch', 'scikit-learn', 'machine learning']
    }
    matched_clusters = []
    for cluster, skills in skill_clusters.items():
        if any(skill in detected_skills for skill in skills):
            matched_clusters.append(cluster)
    
    career_paths = []
    if 'data' in matched_clusters:
        career_paths.extend(['Data Analyst', 'Data Scientist', 'Business Intelligence Analyst'])
    if 'backend' in matched_clusters:
        career_paths.extend(['Backend Developer', 'Full Stack Developer', 'API Developer'])
    if 'frontend' in matched_clusters:
        career_paths.extend(['Frontend Developer', 'UI/UX Engineer', 'React Developer'])
    if 'devops' in matched_clusters:
        career_paths.extend(['DevOps Engineer', 'Cloud Engineer', 'Site Reliability Engineer'])
    if 'ml' in matched_clusters:
        career_paths.extend(['Machine Learning Engineer', 'AI Engineer', 'Data Scientist'])
    
    career_paths = career_paths[:4] or ['Software Developer', 'IT Professional', 'Data Analyst', 'Project Manager']
    
    # NEW: Improvement Suggestions
    improvements = []
    if len(detected_skills) < 10:
        improvements.append('• Add more technical skills to your skills section')
    if 'project' not in text:
        improvements.append('• Include project descriptions with achievements')
    if not any(cert in text for cert in ['aws', 'azure', 'google', 'microsoft']):
        improvements.append('• Add relevant certifications')
    if keyword_count < 3:
        improvements.append('• Improve experience section with quantifiable achievements')
    if len(text) < 500:
        improvements.append('• Add more content to make your resume more comprehensive')
    
    return {
        'ats_score': ats_score,
        'completeness_score': int(completeness_score),
        'success_probs': success_probs,
        'career_paths': career_paths,
        'improvements': improvements,
        'detected_skills': detected_skills[:20],
        'missing_skills': missing_skills,
        'grammar_suggestions': grammar_suggestions,
        'keyword_suggestions': keyword_suggestions[:10]
    }


def calculate_success_probability(resume_data):
    """Calculate job success probability based on advanced metrics"""
    completeness = resume_data.get('completeness_score', 50)
    skill_match = len(resume_data.get('detected_skills', [])) * 5
    experience_score = 30  # Placeholder - extract from text
    education_score = 25   # Placeholder
    
    total = skill_match + completeness + experience_score + education_score
    return min(100, total)


def career_path_recommendation(detected_skills):
    """Recommend career paths based on skills"""
    skill_clusters = {
        'data_science': ['python', 'pandas', 'numpy', 'sql', 'scikit-learn', 'tableau'],
        'backend': ['django', 'flask', 'nodejs', 'spring', 'fastapi'],
        'frontend': ['react', 'angular', 'vue', 'javascript'],
        'devops': ['docker', 'kubernetes', 'aws', 'terraform'],
    }
    
    matched_clusters = []
    for cluster, skills in skill_clusters.items():
        if sum(1 for s in skills if s in detected_skills) >= 2:
            matched_clusters.append(cluster)
    
    career_map = {
        'data_science': ['Data Scientist', 'Data Analyst', 'Machine Learning Engineer'],
        'backend': ['Backend Developer', 'Full Stack Developer', 'Software Engineer'],
        'frontend': ['Frontend Developer', 'UI/UX Engineer', 'React Developer'],
        'devops': ['DevOps Engineer', 'Cloud Engineer', 'SRE']
    }
    
    careers = []
    for cluster in matched_clusters:
        careers.extend(career_map.get(cluster, []))
    
    return list(set(careers))[:4]

def calculate_job_match(resume, job):
    """Calculate match percentage between resume and job"""
    resume_text = resume.parsed_text.lower()
    job_skills = job.required_skills.lower()
    
    resume_skills = set([skill for skill in COMMON_SKILLS if skill in resume_text])
    required_skills = set([skill.strip() for skill in job_skills.split(',')])
    
    if not required_skills:
        return 0
    
    matched_skills = resume_skills.intersection(set([s.lower() for s in required_skills]))
    skill_match = (len(matched_skills) / len(required_skills)) * 100 if required_skills else 0
    
    try:
        vectorizer = TfidfVectorizer()
        vectors = vectorizer.fit_transform([resume_text, job.description.lower()])
        similarity = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]
        text_match = similarity * 100
    except:
        text_match = 0
    
    final_score = int((skill_match * 0.7) + (text_match * 0.3))
    return min(100, final_score)

def get_job_recommendations(resume, all_jobs):
    """Get job recommendations based on resume skills with match scores and missing skills"""
    resume_text = resume.parsed_text.lower()
    resume_skills = set([skill for skill in COMMON_SKILLS if skill in resume_text])
    
    recommendations = []
    
    for job in all_jobs:
        match_score = calculate_job_match(resume, job)
        
        # Get required skills for this job
        job_required_skills = set([skill.strip().lower() for skill in job.required_skills.split(',')])
        
        # Find matched skills
        matched_skills = resume_skills.intersection(job_required_skills)
        
        # Find missing skills
        missing_skills = job_required_skills - resume_skills
        
        recommendations.append({
            'job': job,
            'match_score': match_score,
            'matched_skills': list(matched_skills),
            'missing_skills': list(missing_skills),
            'total_required': len(job_required_skills),
            'total_matched': len(matched_skills)
        })
    
    # Sort by match score (highest first)
    recommendations.sort(key=lambda x: x['match_score'], reverse=True)
    
    return recommendations

def get_missing_skills_for_job(resume, job):
    """Get skills missing from resume for a specific job"""
    resume_text = resume.parsed_text.lower()
    resume_skills = set([skill for skill in COMMON_SKILLS if skill in resume_text])
    
    job_required_skills = set([skill.strip().lower() for skill in job.required_skills.split(',')])
    missing_skills = job_required_skills - resume_skills
    
    return list(missing_skills)

def skill_gap_analyzer(resume, job):
    """Comprehensive skill gap analysis between resume and job"""
    resume_skills = set([skill for skill in COMMON_SKILLS if skill in resume.parsed_text.lower()])
    job_skills = set([s.strip().lower() for s in job.required_skills.split(',')])
    
    matched_skills = list(resume_skills.intersection(job_skills))
    missing_skills = list(job_skills - resume_skills)
    
    return {
        'job_skills': sorted(list(job_skills)),
        'resume_skills': sorted(list(resume_skills)),
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'match_percentage': int((len(matched_skills) / len(job_skills) * 100) if job_skills else 0)
    }

def interview_questions_generator(detected_skills):
    """Generate interview questions based on resume skills"""
    questions_map = {
        'python': ['What Python libraries have you used?', 'Explain a Python project you worked on', 'Difference between list and tuple?'],
        'django': ['What is Django ORM?', 'How do Django migrations work?', 'Explain Django class-based views'],
        'sql': ['What is a SQL join?', 'Difference between WHERE and HAVING?', 'What is an index?'],
        'react': ['What is React Virtual DOM?', 'Explain React Hooks', 'Difference between state and props?'],
        'aws': ['What is EC2?', 'Difference between S3 and EBS?', 'What is Lambda?'],
        'docker': ['What is Docker?', 'Difference between Docker image and container?', 'How to create Dockerfile?'],
        'machine learning': ['What is overfitting?', 'Explain supervised vs unsupervised learning', 'What is gradient descent?']
    }
    
    questions = []
    for skill in detected_skills[:5]:  # Top 5 skills
        if skill in questions_map:
            questions.extend(questions_map[skill][:2])  # 2 questions per skill
    
    return questions[:8]  # Max 8 questions

def trending_skills(jobs):
    """Analyze trending skills from job listings"""
    all_skills = []
    for job in jobs:
        skills = [s.strip().lower() for s in job.required_skills.split(',')]
        all_skills.extend(skills)
    
    skill_counts = {}
    for skill in all_skills:
        skill_counts[skill] = skill_counts.get(skill, 0) + 1
    
    # Sort by frequency
    trending = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:12]
    
    return [skill for skill, count in trending]

def keyword_optimizer(resume_text):
    """Suggest ATS friendly keywords for resume"""
    resume_lower = resume_text.lower()
    high_value_keywords = [
        'data analysis', 'business intelligence', 'machine learning', 'deep learning',
        'sql', 'python', 'r', 'tableau', 'power bi', 'excel', 'aws', 'azure',
        'agile', 'scrum', 'project management', 'stakeholder management'
    ]
    suggested_keywords = [kw for kw in high_value_keywords if kw not in resume_lower]
    return suggested_keywords[:10]
