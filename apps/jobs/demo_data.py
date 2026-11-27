"""Fictional demo data for JobBoard.

Every company, job and candidate here is invented — no real people,
no real companies. The CV texts are hand-written so the skills,
experience and degrees they carry are known in advance: the ranking
tests assert the order they produce, and the README quotes the real
scores the matcher computes from them.

The data is shared by the ``seed_demo`` command and the test suite,
so the numbers in the README and the numbers in the tests always
come from the same source.
"""

COMPANIES = [
    {
        "name": "Lahore Tech Solutions",
        "industry": "technology",
        "location": "Lahore",
        "website": "https://example.com/lahore-tech",
        "description": "A software house in Lahore building web apps for local and overseas clients.",
    },
    {
        "name": "Punjab Digital Agency",
        "industry": "media",
        "location": "Lahore",
        "website": "https://example.com/punjab-digital",
        "description": "A digital agency running campaigns, content and social media for brands across Punjab.",
    },
    {
        "name": "Karachi Soft House",
        "industry": "technology",
        "location": "Karachi",
        "website": "https://example.com/karachi-soft",
        "description": "A Karachi software house shipping products and platforms for startups.",
    },
    {
        "name": "Islamabad Data Labs",
        "industry": "technology",
        "location": "Islamabad",
        "website": "https://example.com/islamabad-data",
        "description": "A data consultancy in Islamabad turning messy data into decisions.",
    },
    {
        "name": "Ravi Foods",
        "industry": "retail",
        "location": "Lahore",
        "website": "https://example.com/ravi-foods",
        "description": "A food retail chain in Lahore with shops across the city.",
    },
]

JOBS = [
    {
        "company": "Lahore Tech Solutions",
        "title": "Python Django Developer",
        "description": (
            "We are looking for a Python developer to build and maintain web "
            "applications with Django. You will design REST APIs, write SQL "
            "queries, review code with Git, and ship features with the team. "
            "3 years of experience with Python and Django required."
        ),
        "location": "Lahore",
        "job_type": "full-time",
        "salary_min": 150000,
        "salary_max": 250000,
        "min_experience_years": 3,
        "min_education": "Bachelor's",
    },
    {
        "company": "Karachi Soft House",
        "title": "React Frontend Developer",
        "description": (
            "Build fast, accessible user interfaces with React and JavaScript. "
            "You will work with HTML and CSS, fetch data from REST APIs, and "
            "keep the code tidy with Git. 2 years of experience with React required."
        ),
        "location": "Karachi",
        "job_type": "full-time",
        "salary_min": 120000,
        "salary_max": 200000,
        "min_experience_years": 2,
        "min_education": "Bachelor's",
    },
    {
        "company": "Islamabad Data Labs",
        "title": "Data Analyst",
        "description": (
            "Turn raw data into reports people can act on. You will query "
            "databases with SQL, analyse data with Python, build dashboards "
            "in Excel and Power BI, and present findings clearly. 2 years of "
            "experience in data analysis required."
        ),
        "location": "Islamabad",
        "job_type": "full-time",
        "salary_min": 130000,
        "salary_max": 220000,
        "min_experience_years": 2,
        "min_education": "Bachelor's",
    },
    {
        "company": "Punjab Digital Agency",
        "title": "Digital Marketing Executive",
        "description": (
            "Run campaigns that bring customers in. You will manage social "
            "media marketing, improve search rankings with SEO, write content "
            "and report on results. 1 year of experience in digital marketing required."
        ),
        "location": "Lahore",
        "job_type": "full-time",
        "salary_min": 80000,
        "salary_max": 140000,
        "min_experience_years": 1,
        "min_education": "Bachelor's",
    },
    {
        "company": "Lahore Tech Solutions",
        "title": "Flutter Mobile Developer",
        "description": (
            "Build a mobile app with Flutter for Android and iOS. You will "
            "work with the backend team, use Git for version control, and "
            "ship releases to the app stores. 2 years of experience with "
            "Flutter required."
        ),
        "location": "Remote",
        "job_type": "contract",
        "salary_min": 140000,
        "salary_max": 220000,
        "min_experience_years": 2,
        "min_education": "Bachelor's",
    },
    {
        "company": "Karachi Soft House",
        "title": "DevOps Engineer",
        "description": (
            "Keep our systems running and our deploys boring. You will run "
            "Docker and Kubernetes on AWS, manage Linux servers, automate "
            "with Git, and watch over uptime. 4 years of experience in "
            "DevOps required."
        ),
        "location": "Karachi",
        "job_type": "full-time",
        "salary_min": 180000,
        "salary_max": 300000,
        "min_experience_years": 4,
        "min_education": "Bachelor's",
    },
    {
        "company": "Ravi Foods",
        "title": "Customer Support Representative",
        "description": (
            "Help our customers by phone and chat. You will answer questions, "
            "solve problems, and keep records tidy. Good communication and "
            "time management matter more than experience here."
        ),
        "location": "Lahore",
        "job_type": "full-time",
        "salary_min": 50000,
        "salary_max": 80000,
        "min_experience_years": 0,
        "min_education": "Intermediate",
    },
    {
        "company": "Islamabad Data Labs",
        "title": "Machine Learning Engineer",
        "description": (
            "Build machine learning models that ship. You will train models "
            "with Python and Scikit-learn, experiment with TensorFlow, and "
            "work with SQL data at scale. A Master's degree and 3 years of "
            "experience in machine learning required."
        ),
        "location": "Islamabad",
        "job_type": "full-time",
        "salary_min": 200000,
        "salary_max": 350000,
        "min_experience_years": 3,
        "min_education": "Master's",
    },
]

CANDIDATES = [
    {
        "full_name": "Ayesha Khan",
        "email": "ayesha.khan@example.com",
        "phone": "0300 1111111",
        "headline": "Python Developer",
        "cv_text": (
            "Ayesha Khan\n"
            "Python Developer\n"
            "5 years of experience building web applications with Python and Django.\n"
            "Skills: Python, Django, REST API, SQL, Git, Docker.\n"
            "Work history: Senior Python Developer, Lahore Tech Solutions, 2021 - present.\n"
            "Junior Python Developer, Punjab Digital Agency, 2019 - 2021.\n"
            "Education: BS Computer Science, 2019."
        ),
    },
    {
        "full_name": "Bilal Ahmed",
        "email": "bilal.ahmed@example.com",
        "phone": "0300 2222222",
        "headline": "Python Developer",
        "cv_text": (
            "Bilal Ahmed\n"
            "Python Developer\n"
            "3 years of experience in Python and Django web development.\n"
            "Skills: Python, Django, Flask, JavaScript, SQL, Git.\n"
            "Work history: Python Developer, Karachi Soft House, 2023 - present.\n"
            "Education: BS Software Engineering, 2022."
        ),
    },
    {
        "full_name": "Sara Malik",
        "email": "sara.malik@example.com",
        "phone": "0300 3333333",
        "headline": "Junior Data Analyst",
        "cv_text": (
            "Sara Malik\n"
            "Junior Data Analyst\n"
            "1 year of experience in data entry and reporting.\n"
            "Skills: Python, SQL, Excel, Communication, Data Entry.\n"
            "Work history: Data Entry Officer, Ravi Foods, 2025 - present.\n"
            "Education: BBA, 2024."
        ),
    },
    {
        "full_name": "Omar Raza",
        "email": "omar.raza@example.com",
        "phone": "0300 4444444",
        "headline": "Frontend Developer",
        "cv_text": (
            "Omar Raza\n"
            "Frontend Developer\n"
            "4 years of experience building user interfaces with React and JavaScript.\n"
            "Skills: Java, JavaScript, React, Node.js, HTML, CSS.\n"
            "Work history: Frontend Developer, Punjab Digital Agency, 2022 - present.\n"
            "Junior Web Developer, Karachi Soft House, 2021 - 2022.\n"
            "Education: BS Computer Science, 2020."
        ),
    },
    {
        "full_name": "Hina Yousuf",
        "email": "hina.yousuf@example.com",
        "phone": "0300 5555555",
        "headline": "Digital Marketing Executive",
        "cv_text": (
            "Hina Yousuf\n"
            "Digital Marketing Executive\n"
            "2 years of experience in social media marketing and SEO.\n"
            "Skills: SEO, Social Media Marketing, Content Writing, Digital Marketing, Communication.\n"
            "Work history: Social Media Executive, Punjab Digital Agency, 2024 - present.\n"
            "Education: BBA, 2023."
        ),
    },
    {
        "full_name": "Usman Tariq",
        "email": "usman.tariq@example.com",
        "phone": "0300 6666666",
        "headline": "DevOps Engineer",
        "cv_text": (
            "Usman Tariq\n"
            "DevOps Engineer\n"
            "6 years of experience in cloud infrastructure and deployments.\n"
            "Skills: Docker, Kubernetes, AWS, Linux, Git, Python.\n"
            "Work history: DevOps Engineer, Karachi Soft House, 2022 - present.\n"
            "System Administrator, Islamabad Data Labs, 2020 - 2022.\n"
            "Education: BS Computer Science, 2019."
        ),
    },
]

# Candidate full name -> job titles they apply for in the demo.
APPLICATIONS = {
    "Ayesha Khan": ["Python Django Developer", "Data Analyst", "Machine Learning Engineer"],
    "Bilal Ahmed": ["Python Django Developer", "Data Analyst"],
    "Sara Malik": ["Data Analyst", "Customer Support Representative"],
    "Omar Raza": ["React Frontend Developer", "Python Django Developer"],
    "Hina Yousuf": ["Digital Marketing Executive", "Customer Support Representative"],
    "Usman Tariq": ["DevOps Engineer", "Python Django Developer", "Flutter Mobile Developer"],
}

DEMO_USERS = [
    {
        "username": "demo-employer",
        "email": "demo-employer@jobboard.local",
        "password": "DemoPass123!",
        "is_staff": True,
        "companies": ["Lahore Tech Solutions", "Karachi Soft House"],
    },
    {
        "username": "demo-candidate",
        "email": "demo-candidate@jobboard.local",
        "password": "DemoPass123!",
        "is_staff": False,
        "candidate": "Ayesha Khan",
    },
    {
        "username": "admin",
        "email": "admin@jobboard.local",
        "password": "AdminPass123!",
        "is_staff": True,
        "is_superuser": True,
        "companies": [],
    },
]
