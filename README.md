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

Run **DevSecOps Security Gate** from the Actions page. The workflow also runs on pushes and pull requests. Select a scenario with **Run workflow**.

| Scenario | Disposable change | Expected result |
| --- | --- | --- |
| `clean` | None | All checks pass and the approved image is available, provided the current vulnerability databases report no blocking issues. |
| `secret` | Generate a dedicated synthetic token | Gitleaks blocks release. |
| `sql` | Add a function with an interpolated SQL query | Semgrep blocks release. |
| `dependency` | Add an outdated urllib3 dependency | pip-audit blocks release. |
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

The clean pipeline and deployment smoke test passed on 20 December 2026 UTC. All nine local and CI regression tests passed. The initial scans blocked the Debian Bookworm image and then identified four high-severity Alpine package findings. Switching to Alpine and upgrading its OS packages resolved the blocking findings while preserving the severity policy.

| Demonstration | Verified result | GitHub Actions evidence |
| --- | --- | --- |
| Clean release and deployment | All five scanners passed their gates; nine tests passed; SHA-256 verified and image loaded and smoke-tested on a fresh Ubuntu runner. | [Run 9](https://github.com/mAIkilim/devsecops-ci-cd-security-pipeline/actions/runs/50657952564) |
| Synthetic secret | Gitleaks reported `synthetic-lab-token` in the disposable control file. | [Run 2](https://github.com/mAIkilim/devsecops-ci-cd-security-pipeline/actions/runs/50656953332) |
| SQL injection | Semgrep reported `security.python-dynamic-sql`. | [Run 11](https://github.com/mAIkilim/devsecops-ci-cd-security-pipeline/actions/runs/50657972938) |
| Vulnerable dependency | pip-audit reported vulnerabilities in urllib3 2.2.1. | [Run 12](https://github.com/mAIkilim/devsecops-ci-cd-security-pipeline/actions/runs/50657975186) |
| Vulnerable container | Trivy reported HIGH CVE-2018-18074 in Requests. | [Run 13](https://github.com/mAIkilim/devsecops-ci-cd-security-pipeline/actions/runs/50657977933) |
| Missing security header | ZAP reported rule 10021 (missing X-Content-Type-Options), with three instances. | [Run 14](https://github.com/mAIkilim/devsecops-ci-cd-security-pipeline/actions/runs/50657980147) |

Each positive control blocked release at its intended security scanner. Run 2 used the initial commit; the secret control and Gitleaks rule remained the same. All other verified results are from commit `f4c5f779bfa34165763a296fdb00a4c4ebb77e2d`. The clean report recorded zero HIGH/CRITICAL Trivy findings, zero vulnerable pip-audit dependencies, and ZAP informational alerts only. Reports and the approved image can be downloaded from the workflow artifacts during their retention periods. The Ubuntu deployment was temporary and automatically removed after the smoke test.

Dependency ranges are resolved once per CI run and the exact runtime versions are archived. Tool and base-image tags may change; vulnerability data also changes over time. A newly published advisory or unavailable scanner service can block a previously successful build. Review findings, remediate dependencies or base images, and rerun the gate.

## References

- [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [Semgrep CI](https://docs.semgrep.dev/deployment/oss-deployment)
- [pip-audit](https://github.com/pypa/pip-audit)
- [Trivy Action](https://github.com/aquasecurity/trivy-action)
- [OWASP ZAP API Scan](https://www.zaproxy.org/docs/docker/api-scan/)
