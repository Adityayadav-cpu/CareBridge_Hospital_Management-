# CareBridge HMS — ENSP461 DevOps Capstone

Hospital Management System with an end-to-end DevOps toolchain required by the ENSP461 assignment: Git/GitHub, Jenkins, Docker/Compose, Kubernetes, Ansible, Terraform, Prometheus/Grafana, ELK, SonarQube, security/RBAC, Argo CD and Canary deployment.

## App modules
- Home page with three sign-in options (Admin / Doctor / Patient), hashed passwords and role-based access control.
- **Admin / staff portal:** patient records (create, list, update, admin-only delete), doctor directory, appointment scheduling, and creating logins for doctors and patients.
- **Doctor portal** (`/doctor`): today's schedule, own appointments with status updates, own patients, contact details.
- **Patient portal** (`/patient`): book and cancel own appointments, appointment history, own contact details. Patients can self-register; doctor and admin accounts are created by an administrator.
- Patient records: create, list, update and admin-only delete.
- Doctor directory and doctor creation.
- Appointment scheduling and status updates.
- PostgreSQL persistence, REST APIs, health/readiness endpoints and Prometheus metrics.
- Responsive web UI and synthetic sample records.

**Safety:** Academic demonstration only. Use synthetic data. Never use real patient information. This is not a clinical product; real deployment requires formal privacy, security, legal and regulatory review.

## Start locally
Requires Docker Engine and Docker Compose.
```bash
cp .env.example .env
# For a local classroom demo, the sample admin accounts are jaideep and aditya.
# Both use password 2026. Change these values and all other sample secrets
# before sharing the app, exposing it to a network, or using real information.
docker compose up --build -d
docker compose exec app flask --app wsgi seed-demo
```
Open http://localhost:5000, choose **Admin**, **Doctor** or **Patient**, then sign in. The portal you pick must match the account's role.

| Portal | Usernames | Password |
|---|---|---|
| Admin | `jaideep`, `aditya` | `2026` |
| Doctor | `drmehta`, `drrao` | `2026` (`DEMO_USER_PASSWORD`) |
| Patient | `patient1`, `patient2` | `2026` (`DEMO_USER_PASSWORD`) |

Demo administrator logins:
- Username: `jaideep` — Password: `2026`
- Username: `aditya` — Password: `2026`

Both accounts have the `admin` role. The seed command creates them (or updates their role/password if they already exist) and inserts synthetic sample records. Password `2026` is intentionally weak and is only for a private local academic demonstration. Do not use it on a public server or with real patient data.
```bash
docker compose run --rm app pytest -q
docker compose down
```
Prometheus http://localhost:9090; Grafana http://localhost:3000; optional Kibana http://localhost:5601; optional SonarQube http://localhost:9000; optional Jenkins http://localhost:8080.

Optional profiles (ELK/SonarQube/Jenkins are resource intensive):
```bash
docker compose --profile logging up -d
docker compose --profile quality up -d sonarqube
docker compose --profile ci up -d jenkins
```

## Jenkins setup
Install Pipeline, Git, Credentials Binding, SonarQube Scanner, JUnit and Docker Pipeline plugins. Configure `sonar-token` (secret text), `registry-credentials` (username/password), registry host/repository and SonarQube server in Jenkins. Add GitHub webhook `https://<jenkins-host>/github-webhook/` and create Pipeline-from-SCM. Protect `main`. Do not commit credentials. The pipeline tests, analyzes, builds, scans and pushes; deployment is handed off through a reviewed GitOps commit.

## Terraform
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
```
Review AWS cost, IAM, CIDRs, public API endpoint, module versions and region before applying. The sample is a lab foundation, not a hardened production landing zone.

## Ansible
Replace `ansible/inventory.ini` with your lab VM and SSH identity:
```bash
cd ansible
ansible-playbook playbooks/install-docker.yml --syntax-check
ansible-playbook playbooks/install-docker.yml
ansible-playbook playbooks/prepare-kubernetes-node.yml --syntax-check
ansible-playbook playbooks/configure-hospital-app.yml
ansible-playbook playbooks/deploy-kubernetes.yml --syntax-check
```
The node playbook prepares Ubuntu for a kubeadm teaching lab; it is not an EKS control-plane installer.

## Kubernetes / GitOps
Provision cluster, configure kubectl, install Argo CD, Argo Rollouts, ingress controller, Prometheus/Grafana and ELK/Fluent Bit using reviewed pinned chart versions. Replace image/host placeholders and create real secrets through a secret manager (never commit real secret values). Apply `k8s/base/` for standard Deployment rolling updates. For Canary, install Argo Rollouts and use `k8s/argo-rollouts/` instead of the base Deployment. Do not run both workload controllers for the same selector. Point Argo CD to the GitOps repo/path; update image tag through reviewed Git commit.

## Submission
Capture genuine screenshots of Git history, Jenkins stages, SonarQube quality gate, Docker containers, Terraform plan/apply, Ansible recap, Kubernetes resources/scaling/rolling update/rollback, Argo CD health, Canary progression/abort, Grafana metrics, Kibana logs and app CRUD. Complete `docs/evidence-checklist.md` and the report with actual results. Do not claim unrun cloud deployments or tests.
