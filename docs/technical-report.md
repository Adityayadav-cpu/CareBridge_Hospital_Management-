# Design and Implementation of an End-to-End DevOps Pipeline for a Hospital Management System

**Course:** DevOps & Automation Lab (ENSP461)  
**Programme:** B.Tech CSE — Semester VII  
**Student(s):** [Enter name(s)]  
**Faculty:** [Enter faculty name]  
**GitHub repository:** [Paste accessible URL]

## Abstract
This capstone develops CareBridge HMS, a responsive Hospital Management System, and an automated delivery platform integrating Git/GitHub, Jenkins, Docker/Compose, Kubernetes, Ansible, Terraform, Prometheus/Grafana, ELK, SonarQube, GitOps with Argo CD and Canary deployment with Argo Rollouts. The application demonstrates login, patient and doctor records, appointment scheduling, REST APIs and PostgreSQL persistence. All included records are synthetic.

## 1. Problem statement
Manual hospital administration and software release workflows can be inconsistent, difficult to audit and error-prone. This academic project demonstrates a web system for sample patient, doctor and appointment records, together with an automated pipeline for repeatability, quality checks, deployment safety and operational visibility.

## 2. Objectives
- GitHub repository with branches, merges, conflict resolution and commit history.
- Jenkins automatically runs after Git push.
- Automated build, testing and packaging.
- Docker and Docker Compose containerization.
- Kubernetes Deployment, Service, ConfigMap, Secret, PersistentVolumeClaim, scaling, rolling update and rollback.
- Ansible playbooks for Docker installation, Kubernetes-node preparation, app deployment and configuration management.
- Terraform variables, outputs and modules for reproducible infrastructure.
- Prometheus/Grafana CPU, memory, container health and app metrics.
- ELK centralized application/container/Kubernetes logging.
- SonarQube, secret management, secure Docker images, RBAC and Jenkins credential storage.
- Canary deployment and GitOps using Argo CD.

## 3. Application description
CareBridge HMS is a Flask/PostgreSQL application with login/registration, patient registration/list/edit/delete, doctor directory, appointment scheduling/status updates, REST APIs, health/readiness endpoints and Prometheus metrics. Passwords are hashed. It uses synthetic data only.

## 4. Architecture
Insert `docs/architecture.png`. Developer pushes to GitHub; Jenkins tests, runs SonarQube/Trivy, builds and pushes an image. A reviewed GitOps commit updates the immutable image reference. Argo CD reconciles Kubernetes and Argo Rollouts progressively shifts traffic. Terraform provisions AWS VPC/EKS/ECR; Ansible automates host setup. Prometheus/Grafana provide metrics and ELK centralizes logs.

## 5. Tools used
| Tool | Responsibility |
|---|---|
| Git/GitHub | Version control, branches, PRs and commits |
| Jenkins | Push-triggered CI pipeline |
| Docker/Compose | Containerization and local multi-service runtime |
| Kubernetes | Deployment, service, config, secret, storage and scaling |
| Ansible | Host setup and repeatable deployment |
| Terraform | AWS infrastructure as code |
| Prometheus/Grafana | Metrics, dashboards and alerts |
| ELK | Centralized logs and search |
| SonarQube | Static code analysis and quality gate |
| Argo CD/Rollouts | GitOps and Canary deployment |

## 6. Implementation
Describe the repository, Jenkins stages, Dockerfile/Compose, Terraform VPC/EKS/ECR, Ansible playbooks, Kubernetes resources, Argo CD Application and Canary analysis. Configure real credentials only in Jenkins credential storage or a secret manager; never commit them.

## 7. Testing and results
Run `docker compose up --build -d`, seed demo records, verify login and patient/doctor/appointment workflows. Run `docker compose run --rm app pytest -q` and `ruff check .`. Execute Jenkins, SonarQube, Terraform, Ansible, Kubernetes, Argo CD, monitoring and logging in your lab.

| Test | Expected result | Actual result/evidence |
|---|---|---|
| Login | User can register/login | [Fill] |
| Patient CRUD | Operations work for permitted role | [Fill] |
| Doctor/appointment | Add doctor and schedule appointment | [Fill] |
| Jenkins | Push triggers successful pipeline | [Fill] |
| SonarQube | Quality gate recorded | [Fill] |
| Docker Compose | App and database healthy | [Fill] |
| Terraform | Format/validate/plan succeeds | [Fill] |
| Ansible | No failed tasks | [Fill] |
| Kubernetes | Ready resources; scale/rollback tested | [Fill] |
| GitOps/Canary | Synced and canary demonstrated | [Fill] |
| Monitoring/ELK | Metrics and logs visible | [Fill] |

## 8. Challenges
Record actual challenges and resolutions, such as webhook reachability, Jenkins credentials, Docker networking, Kubernetes storage classes, ingress routing, metrics labels or ELK memory. Attach evidence.

## 9. Security, privacy and recovery
Use synthetic data only. Replace demo secrets, enable TLS, restrict network access, apply least-privilege IAM/RBAC, scan images and use non-root containers. A real hospital system requires privacy/security/legal review, encryption at rest/in transit, audit trails, consent, retention controls, backups and compliance with applicable health-data laws. Abort failed canaries and restore the last known-good GitOps revision. Configure PostgreSQL backup/PITR and test restoration before production.

## 10. Conclusion and future scope
CareBridge HMS integrates application development with automated CI/CD, containers, infrastructure automation, Kubernetes, monitoring, logging, security checks and GitOps progressive delivery. Future scope includes stronger authorization, CSRF protection, audit trails, encrypted backups, database migrations, image signing/SBOM, distributed tracing, load/chaos testing and high availability.

## Appendix — submission checklist
- [ ] Accessible GitHub repository with source, Jenkinsfile, Dockerfile, Compose, Terraform, Kubernetes, Ansible and documentation.
- [ ] Regular meaningful commits, branches and merge/conflict-resolution evidence.
- [ ] README with prerequisites and execution steps.
- [ ] Synthetic sample data/logs only.
- [ ] Genuine screenshots for executed stages.
- [ ] Report includes problem, objectives, architecture, tools, implementation, testing, screenshots, results, challenges and future scope.
- [ ] Report within 20-page maximum.
- [ ] GitHub link and report uploaded to ZOSIMA.
