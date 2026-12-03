# CareBridge HMS — Last-minute submission runbook

## Local startup
1. Copy `.env.example` to `.env` and change sample secrets for any non-local use.
2. Run `docker compose up --build -d`.
3. Seed synthetic demo records: `docker compose exec app flask --app wsgi.py seed-demo`.
4. Check containers: `docker compose ps`.
5. Open `http://localhost:5000`. Demo account for local classroom use: `jaideep` / `2026`.

## Quick checks
- App health: `http://localhost:5000/healthz`
- Database readiness: `http://localhost:5000/readyz`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## Important test notes
- The login template now applies a 4-character browser minimum to login and keeps the 10-character minimum for registration. Server-side authentication is unchanged.
- Run tests in a Python environment with `requirements-dev.txt` installed: `pytest -q`.
- The app image is a runtime image and does not include development/test dependencies by default.
- Kubernetes, Ansible, Terraform, Jenkins, Argo CD/Rollouts, SonarQube and ELK files are starter configurations. Do not claim those stages executed unless you have screenshots/logs from your own environment.
- Use synthetic data only. Never publish `.env`, credentials, Terraform state, or real patient data.
- Restrict Terraform's EKS public endpoint CIDR to your trusted IP range before provisioning. AWS resources may incur charges.
