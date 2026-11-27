# JobBoard

**Version 1.0.0** — Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

A Django job board where employers post jobs and every application is
scored against the job, so the strongest candidates rise to the top —
and candidates see the jobs that fit them best. JobBoard is the
missing half of [CVMatch](https://github.com/AwaisSabit/smart-cv-screener-job-matcher):
where CVMatch scores a CV against one job description, JobBoard is the
board itself — jobs, applications, rankings and recommendations.

## Features

- **Post jobs** — companies, job type, location, salary range, minimum
  experience and education, deadline. Required skills are pulled from
  the description automatically when a job is saved.
- **Browse jobs** — search by keyword, company or skill, filter by
  location, job type and minimum salary, sort by newest or salary,
  10 jobs per page.
- **Apply with a CV** — paste the CV text or upload a `.txt`, `.pdf`
  or `.docx` file. Scanned PDFs (pictures of text) read as empty.
- **Match scores, 0–100** — every application is scored against its
  job the moment it arrives, with a breakdown and matched/missing
  skills. Employers see applicants ranked best-first; candidates see
  recommended jobs ranked the same way.
- **Application pipeline** — applied → shortlisted → interview →
  hired / rejected. The candidate is emailed whenever the status
  changes (console backend in dev).
- **Dashboards** — an employer dashboard with ranked applicants per
  job, and a candidate dashboard with applications and recommendations.
- **Demo data** — 5 fictional companies, 8 jobs, 6 candidates and
  14 applications, all invented, plus demo accounts (see below).
- **Admin** — jobs, companies, candidates and applications with
  search, filters and actions (close jobs, re-extract skills, rescore
  applications).

## How matching works

The scorer is vendored from CVMatch (same 71-skill list, same
extraction, same TF-IDF approach) so JobBoard runs standalone and its
scores agree with CVMatch. A candidate is scored against a job in
four parts:

| Part | Points | What it measures |
| --- | --- | --- |
| Text similarity | 40 | TF-IDF cosine similarity between the CV and the job description |
| Skill match | 35 | Share of the job's required skills found in the CV |
| Experience fit | 15 | Candidate years vs the job's minimum (full marks at or above it) |
| Education fit | 10 | Candidate degree level vs the job's minimum |
| **Total** | **100** | |

CVMatch weights text similarity at 50 and has no education part;
JobBoard moves 10 points from text similarity to education, so the
degree a job asks for counts too. Scores are stored on the
application, so ranking is a plain database sort.

Bands: 80+ Excellent, 60+ Good, 40+ Fair, 20+ Weak, below 20 Poor.

## Demo scores

From `python manage.py seed_demo`, recomputed from the shipped code.
Ayesha Khan is a Python/Django developer with 5 years of experience;
Bilal Ahmed is a Python/Django developer with 3 years; Usman Tariq is
a DevOps engineer with 6 years; Omar Raza is a React developer with
4 years. The ranking is earned by real skill matches — no demo score
is perfect, and the strongest candidate wins by matching every skill
the job asks for.

**Python Django Developer** (needs Python, SQL, Django, Git, REST API):

| Candidate | Score | Matched skills | Missing skills |
| --- | --- | --- | --- |
| Ayesha Khan | 69.9 | Python, SQL, Django, Git, REST API | — |
| Bilal Ahmed | 62.7 | Python, SQL, Django, Git | REST API |
| Usman Tariq | 41.0 | Python, Git | SQL, Django, REST API |
| Omar Raza | 27.1 | — | Python, SQL, Django, Git, REST API |

Other demo results: Omar Raza tops React Frontend Developer (55.0),
Usman Tariq tops DevOps Engineer (65.1), Hina Yousuf tops Digital
Marketing Executive (70.6). For Data Analyst the order is Sara Malik
(44.8), Bilal Ahmed (42.0), Ayesha Khan (41.7) — Sara matches three of
the five required skills, the most of the three.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/ — 8 open jobs, ready to browse.

## Demo accounts

Dev only — the passwords are public by design, so never use them in
production.

| Account | Username | Password | What it can do |
| --- | --- | --- | --- |
| Employer | `demo-employer` | `DemoPass123!` | Owns Lahore Tech Solutions and Karachi Soft House; posts jobs, reviews ranked applicants |
| Candidate | `demo-candidate` | `DemoPass123!` | Ayesha Khan's profile; applications and recommended jobs |
| Admin | `admin` | `AdminPass123!` | Superuser; full Django admin at `/admin/` |

## Commands

| Command | What it does |
| --- | --- |
| `python manage.py check` | Check the project for configuration problems |
| `python manage.py makemigrations` | Create migrations after a model change |
| `python manage.py migrate` | Apply migrations to the database |
| `python manage.py test` | Run the full test suite (133 tests) |
| `python manage.py runserver` | Start the dev server at http://127.0.0.1:8000/ |
| `python manage.py seed_demo` | Reset and load the fictional demo data (5 companies, 8 jobs, 6 candidates, 14 applications) |
| `python manage.py rescore_all` | Recompute every application's match score with the current scorer |
| `python manage.py createsuperuser` | Create your own admin account |

## Project layout

```
manage.py
config/                 project settings (base / dev / prod), URLs, home view
apps/
  jobs/                 Company and Job models, list/detail/post/edit/close
  applications/         Candidate and Application models, apply flow, dashboards
  matching/             the scoring engine: skills, cleaning, extraction,
                        CV parsing (txt/PDF/Word), TF-IDF scoring, ranking
templates/              base, home, jobs, applications, 404/500
static/css/style.css    hand-written styles, no frameworks, no CDN
```

## Honest limitations

- **Matching is a first-pass signal, not a judgement.** A short CV
  scores lower on text similarity even when the skills match, and
  unusual wording can hide a skill the 71-skill list does not know.
  The README lists the 71 skills; anything outside them is ignored.
- **Skill extraction is pattern-based.** It matches spellings, not
  meaning — "Java" never matches "JavaScript", but a CV that says
  "led a team of five" does not count as Leadership unless the words
  are there.
- **Education is a rough fit.** Only the highest degree named in the
  CV counts, and a CV that never states a degree scores half marks
  on education.
- **No real email.** Status-change emails print to the console in
  dev; point `EMAIL_BACKEND` at a real backend to send them.
- **SQLite by default.** Set `DATABASE_URL` to a `postgres://` URL
  for PostgreSQL; the Postgres path has not been run against a real
  server.
- **Demo data is fictional.** Every company, job and candidate in
  `seed_demo` is invented — no real people or companies.

## Release notes — Version 1.0.0

First release. A complete Django job board with CV matching:

- Companies and job postings with salary range, minimum experience
  and education, and deadlines; required skills extracted from the
  description on save.
- Job browsing with keyword search, location, job type and salary
  filters, sorting and pagination (10 per page).
- Applications by pasted CV text or uploaded `.txt`, `.pdf` or
  `.docx` file, scored 0–100 the moment they arrive (text similarity
  40, skill match 35, experience fit 15, education fit 10).
- Ranked applicants per job on the employer dashboard; recommended
  jobs on the candidate dashboard; application pipeline
  applied → shortlisted → interview → hired / rejected, with email
  notifications on status changes.
- Vendored matching engine from CVMatch: the same 71-skill list, the
  same extraction, the same TF-IDF approach — JobBoard runs
  standalone.
- Demo data: 5 fictional companies, 8 jobs, 6 candidates,
  14 applications, and demo accounts (dev only).
- 133 tests passing.
