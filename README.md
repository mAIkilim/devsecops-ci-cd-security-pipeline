# DevSecOps CI/CD Security Pipeline

An educational security engineering lab by Michael Lim. The project protects a small FastAPI inventory API with automated security checks, a restricted container runtime, and a release gate in GitHub Actions.

## Architecture

```mermaid
flowchart TD
    A[Push or pull request] --> B[Gitleaks: secrets]
    B --> C[Semgrep: SAST]
    C --> D[pip-audit: runtime dependencies]
    D --> E[Pytest: regression tests]
    E --> F[Docker build]
    F --> G[Trivy: vulnerabilities]
    G --> H[Isolated staging container]
    H --> I[OWASP ZAP: API DAST]
    I --> J[Approved image artifact]
    B & C & D & E & G & I -->|Failure| K[Release blocked]
```

The API uses synthetic inventory data and parameterized SQLite queries. It exposes two read-only endpoints, with a public OpenAPI specification for automated testing. The container runs without root privileges, added Linux capabilities, or a writable root filesystem. Staging exists only within the CI runner's private Docker network.

## Security policy

| Control | Gate |
| --- | --- |
| Gitleaks | Fail on a detected secret in Git history or the current checkout. Reports redact secrets. |
| Semgrep | Fail on findings from local Python rules and the Python registry ruleset. |
| pip-audit | Fail on known vulnerabilities in resolved runtime dependencies or audit errors. |
| Pytest | Fail on a regression; checks include SQL injection resistance, input validation, and security headers. |
| Trivy | Fail on HIGH or CRITICAL vulnerabilities in the actual container image, including unfixed findings. |
| OWASP ZAP | Fail on selected injection and security-header alerts. Other warnings remain in scan evidence. |

Only a successful clean run exports the exact scanned image and its SHA-256 checksum. Vulnerable controls never qualify for release. Scanner failures block subsequent steps as well. The pipeline uses read-only repository permissions, does not persist checkout credentials, and uploads security evidence for failed runs.

## Run locally

Prerequisites: Python 3.12, Docker with a running engine, and Internet access for dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
docker compose up --build -d
curl.exe http://localhost:8000/health
curl.exe "http://localhost:8000/items?name=monitor"
docker compose down
```

On Ubuntu, use `.venv/bin/python` instead of the Windows Python path. To run the database tests without additional packages:

```bash
python -m unittest discover -s tests -p test_inventory.py -v
```

## CI demonstration

After publishing the repository to GitHub, enable Actions and run **DevSecOps Security Gate** from the Actions page. The workflow also runs on pushes and pull requests. Select a scenario with **Run workflow**.

| Scenario | Disposable change | Expected result |
| --- | --- | --- |
| `clean` | None | All checks pass and the approved image is available, provided the current vulnerability databases report no blocking issues. |
| `secret` | Generate a dedicated synthetic token | Gitleaks blocks release. |
| `sql` | Add a function with an interpolated SQL query | Semgrep blocks release. |
| `dependency` | Add an outdated Requests dependency | pip-audit blocks release. |
| `container` | Add outdated Requests during the image build | Trivy blocks release. |
| `dast` | Remove the nosniff header after source checks, before the image build | OWASP ZAP blocks release. |

These controls are generated during the workflow and exist only in its disposable checkout. The DAST target is the application's own isolated staging container. If an earlier gate fails for a different reason, inspect its report and resolve the issue before claiming the intended control was demonstrated.

Download the `security-evidence-*` artifact to inspect JSON scanner reports, the pytest JUnit report, the ZAP HTML report and staging logs. On a clean success, download the `approved-image-*` artifact. For deployment to a separate Ubuntu lab host:

```bash
sha256sum -c inventory-image.sha256
docker load -i inventory-image.tar.gz
docker image ls inventory-lab
docker run -d --name inventory-lab --read-only --cap-drop ALL \
  --security-opt no-new-privileges -p 127.0.0.1:8000:8000 \
  inventory-lab:<commit-sha>
```

Replace `<commit-sha>` with the tag shown by `docker image ls`. Use `docker rm -f inventory-lab` to stop the lab. The deployment command uses the approved image instead of resolving dependencies again.

## Verification status

This repository is a local implementation. The following local checks passed on 20 December 2026:

- Four database unit tests, including the SQL injection input regression.
- Python source compilation and Docker Compose configuration validation.
- Gitleaks TOML parsing and generation of all six disposable scenario variants.

The FastAPI integration tests and full scanner pipeline could not run locally because the required Python packages were unavailable and the Docker Engine was stopped. Complete the following demonstrations before citing their results as achievements:

- [ ] Clean GitHub Actions run and approved image artifact.
- [ ] Five separate positive-control runs, each with a finding from the expected scanner.
- [ ] Capture actual reports and the CI run URLs.
- [ ] Load and smoke-test the approved image on an Ubuntu lab host.

Dependency ranges are resolved once per CI run and the exact runtime versions are archived. Tool and base-image tags may change; vulnerability data also changes over time. A newly published advisory or unavailable scanner service can block a previously successful build. Review findings, remediate dependencies or base images, and rerun the gate.

## References

- [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [Semgrep CI](https://docs.semgrep.dev/deployment/oss-deployment)
- [pip-audit](https://github.com/pypa/pip-audit)
- [Trivy Action](https://github.com/aquasecurity/trivy-action)
- [OWASP ZAP API Scan](https://www.zaproxy.org/docs/docker/api-scan/)
