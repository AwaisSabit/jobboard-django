# JobBoard — Progress

## v1.0.0

- 20 commits, built from scratch in one sitting.
- Django job board with CV matching: companies and jobs, apply flow
  with pasted or uploaded CVs, ranked applicants, recommended jobs,
  application pipeline with email notifications, demo seed and admin.
- Vendored matching engine from CVMatch: the same 71-skill list, the
  same extraction, the same TF-IDF approach — JobBoard runs standalone.
  Scoring is 40 text similarity, 35 skill match, 15 experience fit,
  10 education fit.
- 133 tests passing.
- Audit: fixed BBA degree extraction (BBA CVs used to score no degree
  at all, losing 5 education points on every job) and corrected the
  demo scores in the README — Sara Malik now tops Data Analyst
  (44.8), Hina Yousuf tops Digital Marketing Executive (70.6).
