from django.core.management.base import BaseCommand
from portal.models import Job
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Populate sample jobs for testing'

    def handle(self, *args, **options):
        from portal.models import JobCategory
        
        # Create job categories
        categories_data = [
            'Information Technology',
            'Data Science',
            'Digital Marketing',
            'Finance',
            'Accounting',
            'Human Resources',
            'Sales',
            'Customer Support',
            'Business Analytics',
            'Product Management',
            'Operations',
            'Healthcare',
            'Education',
            'Engineering',
            'Design',
            'Content Writing',
            'Journalism',
            'Legal',
            'Logistics',
            'Retail',
            'Hospitality',
        ]
        
        for cat_name in categories_data:
            category, created = JobCategory.objects.get_or_create(name=cat_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created category: {cat_name}'))
        
        # Get or create admin user
        admin_user = User.objects.filter(is_staff=True).first()
        if not admin_user:
            admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            self.stdout.write(self.style.SUCCESS('Created admin user: admin/admin123'))
        
        jobs_data = [
            {
                'title': 'Backend Python Developer',
                'company': 'CodeWorks Inc',
                'location': 'Remote',
                'salary_min': 85000,
                'salary_max': 120000,
                'required_skills': 'Python, Flask, SQLAlchemy, PostgreSQL, Redis, Celery',
                'experience_level': 'mid',
                'description': 'Develop REST APIs and microservices with Python Flask.',
                'deadline': timezone.now() + timedelta(days=21),
                'posted_by': admin_user,
            },
            {
                'title': 'Senior Python Django Developer',
                'company': 'TechCorp',
                'location': 'Remote',
                'salary_min': 120000,
                'salary_max': 160000,
                'required_skills': 'Python, Django, PostgreSQL, REST API, Docker',
                'experience_level': 'senior',
                'description': 'Build scalable web applications using Django and Python. Experience with PostgreSQL and Docker required.',
                'deadline': timezone.now() + timedelta(days=30),
                'posted_by': admin_user,
            },
            {
                'title': 'Frontend React Developer',
                'company': 'InnovateUI',
                'location': 'New York',
                'salary_min': 90000,
                'salary_max': 130000,
                'required_skills': 'React, JavaScript, TypeScript, Tailwind CSS, Next.js',
                'experience_level': 'mid',
                'description': 'Develop modern React applications with TypeScript and Tailwind CSS.',
                'deadline': timezone.now() + timedelta(days=15),
                'posted_by': admin_user,
            },
            {
                'title': 'AI/ML Engineer',
                'company': 'DataSci Labs',
                'location': 'San Francisco',
                'salary_min': 140000,
                'salary_max': 200000,
                'required_skills': 'Python, TensorFlow, PyTorch, scikit-learn, NLP, Computer Vision',
                'experience_level': 'senior',
                'description': 'Work on cutting-edge AI projects using deep learning frameworks.',
                'deadline': timezone.now() + timedelta(days=45),
                'posted_by': admin_user,
            },
            {
                'title': 'Full Stack Developer Intern',
                'company': 'StartupX',
                'location': 'Remote',
                'salary_min': 0,
                'salary_max': 20000,
                'required_skills': 'JavaScript, React, Node.js, MongoDB, Git',
                'experience_level': 'entry',
                'description': 'Internship opportunity for full stack development. Perfect for freshers.',
                'deadline': timezone.now() + timedelta(days=10),
                'posted_by': admin_user,
            },
            {
                'title': 'DevOps Engineer',
                'company': 'CloudScale',
                'location': 'London',
                'salary_min': 110000,
                'salary_max': 150000,
                'required_skills': 'AWS, Kubernetes, Docker, Terraform, CI/CD, Jenkins',
                'experience_level': 'mid',
                'description': 'Manage cloud infrastructure with AWS and Kubernetes.',
                'deadline': timezone.now() + timedelta(days=25),
                'posted_by': admin_user,
            },
            {
                'title': 'Data Scientist',
                'company': 'Analytics Pro',
                'location': 'Boston',
                'salary_min': 100000,
                'salary_max': 140000,
                'required_skills': 'Python, SQL, Machine Learning, Pandas, NumPy, Tableau',
                'experience_level': 'mid',
                'description': 'Analyze data and build predictive models for business insights.',
                'deadline': timezone.now() + timedelta(days=20),
                'posted_by': admin_user,
            },
        ]

        created = 0
        for data in jobs_data:
            job, created_new = Job.objects.get_or_create(
                title=data['title'],
                company=data['company'],
                defaults=data
            )
            if created_new:
                created += 1
        
        # Add additional jobs
        additional_jobs = [
            {
                'title': 'Java Spring Boot Developer',
                'company': 'Enterprise Solutions',
                'location': 'Chicago',
                'salary_min': 95000,
                'salary_max': 135000,
                'required_skills': 'Java, Spring Boot, Hibernate, Maven, PostgreSQL, Microservices',
                'experience_level': 'mid',
                'description': 'Build enterprise applications using Java Spring Boot framework.',
                'deadline': timezone.now() + timedelta(days=28),
                'posted_by': admin_user,
            },
            {
                'title': 'iOS Swift Developer',
                'company': 'Mobile Innovations',
                'location': 'Austin',
                'salary_min': 105000,
                'salary_max': 145000,
                'required_skills': 'Swift, iOS, UIKit, SwiftUI, Core Data, REST API',
                'experience_level': 'senior',
                'description': 'Develop native iOS applications using Swift and modern Apple frameworks.',
                'deadline': timezone.now() + timedelta(days=35),
                'posted_by': admin_user,
            },
            {
                'title': 'Android Kotlin Developer',
                'company': 'AppFactory',
                'location': 'Seattle',
                'salary_min': 100000,
                'salary_max': 140000,
                'required_skills': 'Kotlin, Android, Jetpack Compose, Room, Retrofit, MVVM',
                'experience_level': 'mid',
                'description': 'Build modern Android applications using Kotlin and Jetpack Compose.',
                'deadline': timezone.now() + timedelta(days=18),
                'posted_by': admin_user,
            },
            {
                'title': 'Blockchain Developer',
                'company': 'CryptoTech',
                'location': 'Remote',
                'salary_min': 130000,
                'salary_max': 180000,
                'required_skills': 'Solidity, Ethereum, Web3, Smart Contracts, Blockchain, IPFS',
                'experience_level': 'senior',
                'description': 'Develop decentralized applications and smart contracts on Ethereum blockchain.',
                'deadline': timezone.now() + timedelta(days=40),
                'posted_by': admin_user,
            },
            {
                'title': 'Digital Marketing Specialist',
                'company': 'GrowEasy Marketing',
                'location': 'Remote',
                'salary_min': 65000,
                'salary_max': 95000,
                'required_skills': 'SEO, Google Analytics, Facebook Ads, Content Marketing, Social Media, Hubspot',
                'experience_level': 'mid',
                'description': 'Execute digital marketing campaigns across multiple channels.',
                'deadline': timezone.now() + timedelta(days=25),
                'posted_by': admin_user,
            },
            {
                'title': 'Business Analyst',
                'company': 'ConsultPro',
                'location': 'New York',
                'salary_min': 75000,
                'salary_max': 110000,
                'required_skills': 'Requirements Gathering, Stakeholder Management, Process Mapping, SQL, Excel, Jira',
                'experience_level': 'mid',
                'description': 'Bridge business and IT through analysis and requirements elicitation.',
                'deadline': timezone.now() + timedelta(days=30),
                'posted_by': admin_user,
            },
            {
                'title': 'Financial Analyst',
                'company': 'FinTech Solutions',
                'location': 'Chicago',
                'salary_min': 70000,
                'salary_max': 100000,
                'required_skills': 'Financial Modeling, Excel, QuickBooks, GAAP, Forecasting, Risk Analysis',
                'experience_level': 'mid',
                'description': 'Analyze financial data and create reports for decision making.',
                'deadline': timezone.now() + timedelta(days=20),
                'posted_by': admin_user,
            },
            {
                'title': 'HR Executive',
                'company': 'TalentHub',
                'location': 'Remote',
                'salary_min': 60000,
                'salary_max': 85000,
                'required_skills': 'Recruitment, Onboarding, Performance Management, HRIS, Workday, Employee Relations',
                'experience_level': 'entry',
                'description': 'Manage HR operations including recruitment and employee engagement.',
                'deadline': timezone.now() + timedelta(days=15),
                'posted_by': admin_user,
            },
            {
                'title': 'Content Writer',
                'company': 'ContentCraft',
                'location': 'Remote',
                'salary_min': 55000,
                'salary_max': 80000,
                'required_skills': 'Copywriting, SEO, Blog Writing, Social Media Content, Grammarly, WordPress',
                'experience_level': 'entry',
                'description': 'Create engaging content for websites, blogs and social media.',
                'deadline': timezone.now() + timedelta(days=18),
                'posted_by': admin_user,
            },
            {
                'title': 'Sales Executive',
                'company': 'SalesDrive',
                'location': 'Mumbai',
                'salary_min': 50000,
                'salary_max': 90000,
                'required_skills': 'Salesforce, Lead Generation, Negotiation, CRM, Customer Relationship Management, B2B Sales',
                'experience_level': 'entry',
                'description': 'Drive sales through prospecting and relationship building.',
                'deadline': timezone.now() + timedelta(days=12),
                'posted_by': admin_user,
            },
            {
                'title': 'Customer Support Specialist',
                'company': 'SupportPro',
                'location': 'Remote',
                'salary_min': 45000,
                'salary_max': 65000,
                'required_skills': 'Zendesk, Ticketing Systems, Troubleshooting, Customer Service, Live Chat, Phone Support',
                'experience_level': 'entry',
                'description': 'Provide excellent customer support via multiple channels.',
                'deadline': timezone.now() + timedelta(days=10),
                'posted_by': admin_user,
            },
            {
                'title': 'Graphic Designer',
                'company': 'DesignStudio',
                'location': 'Remote',
                'salary_min': 55000,
                'salary_max': 85000,
                'required_skills': 'Photoshop, Illustrator, Figma, Adobe XD, Branding, Typography',
                'experience_level': 'mid',
                'description': 'Create visual designs for web, print and social media.',
                'deadline': timezone.now() + timedelta(days=28),
                'posted_by': admin_user,
            },
        ]
        
        for data in additional_jobs:
            job, created_new = Job.objects.get_or_create(
                title=data['title'],
                company=data['company'],
                defaults=data
            )
            if created_new:
                created += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created} new jobs')
        )
