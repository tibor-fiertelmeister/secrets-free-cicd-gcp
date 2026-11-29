# Security gate integrity — local proof of concept

## Threat model
A contributor may propose changes to both infrastructure and the checks that validate it. A successful status check alone does not establish that the intended policy ran. The existing required `validate` check remains useful but is not an independently enforced workflow.

## Design
CODEOWNERS identifies security-critical paths and assigns the individual maintainer. Required code-owner reviews remain disabled in this solo repository. This is ownership documentation, not separation of duties.

The local demonstration loads policy from a separate worktree at baseline commit `c63402cc3686f56e23edaea09db3bd837581d370` and parses candidate configuration as data. Python isolated mode reduces import-path interference. No candidate test code is intentionally executed.

## Observed manual evidence

| Scenario | Observed result |
| --- | --- |
| Compliant Terraform | Accepted |
| IAM role changed in memory to roles/editor | PolicyError: Runtime IAM binding changed; exit 1 |
| Final CI step removed in memory | PolicyError: Unexpected CI step count; exit 1 |
| Always-accept simulated policy versus baseline policy | Simulation accepted; baseline rejected IAM mutation; exit 1 |

Both initial policy blob hashes matched: `f56715a61b6d12c284eb4d11e6fcff6f9f34353b`. The baseline worktree was clean. The always-accept function is illustrative, not evidence of a real CI bypass. No cloud resources were created.

## Reproduction (Windows CMD)
From the repository, with the existing Python 3.12 test environment activated:

```cmd
git worktree add --detach ..\secrets-free-cicd-trusted c63402cc3686f56e23edaea09db3bd837581d370
python -I scripts\validate_trusted_policy.py --trusted ..\secrets-free-cicd-trusted --candidate .
```

Skip worktree creation if it already exists at the expected baseline. Review the script before execution and use only a trusted copy of it, never a copy supplied by an untrusted PR. The script is a local demonstration; successful completion returns zero after observing the expected rejections. Unexpected errors fail the run. Remove the worktree when finished with `git worktree remove ..\secrets-free-cicd-trusted`.

## Residual risks
Both directories and the shared Python environment are writable by the same user. Git checks and isolated Python mode are not a sandbox. The script checks selected configuration files, not all candidate content, and is not a general policy engine. The baseline is intentionally fixed and must be reviewed when policies evolve. The script itself must be trusted. GitHub enforcement of an independent workflow has not been implemented or verified. Production should use independently administered required workflows or equivalent external checks and independent reviewers, with restricted credentials and no execution of untrusted candidate code in a privileged context.
