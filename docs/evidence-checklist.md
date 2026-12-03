# Faculty evidence checklist
1. GitHub repository, branches, merges and meaningful commits.
2. Jenkins build triggered by GitHub push; pipeline console stages.
3. Pytest/JUnit/coverage results.
4. SonarQube analysis and quality gate.
5. Docker image build and `docker compose ps`.
6. Terraform fmt/validate/plan and apply output (redact account details).
7. Ansible playbook recap.
8. Kubernetes Namespace, Deployment, Service, ConfigMap, Secret metadata only, PVC, StatefulSet and HPA.
9. Demonstrate scaling, rolling update and rollback.
10. Argo CD Synced/Healthy and Canary progression/abort.
11. Grafana CPU, memory, container health and app metrics.
12. Kibana logs and application login/patient/doctor/appointment CRUD.
Use synthetic patient data only. Never screenshot real patient records, passwords, tokens or secret values.
