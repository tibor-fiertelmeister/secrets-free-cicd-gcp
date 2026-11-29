"""Local demonstration only. Run with Python -I from a trusted script copy."""
import argparse
import subprocess
import sys
from pathlib import Path

BASE = 'c63402cc3686f56e23edaea09db3bd837581d370'

def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trusted', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    args = parser.parse_args()
    trusted, candidate = args.trusted.resolve(), args.candidate.resolve()
    if not sys.flags.isolated or trusted == candidate:
        raise RuntimeError('Use Python -I and distinct directories')
    if git(trusted, 'rev-parse', 'HEAD') != BASE or git(trusted, 'status', '--porcelain', '--untracked-files=all'):
        raise RuntimeError('Trusted worktree must be clean at the documented baseline')
    policy = trusted / 'tests/security_policy.py'
    if git(trusted, 'hash-object', str(policy)) != git(trusted, 'rev-parse', 'HEAD:tests/security_policy.py'):
        raise RuntimeError('Policy hash mismatch')
    sys.path.insert(0, str(policy.parent))
    import security_policy as p
    if Path(p.__file__).resolve() != policy.resolve():
        raise RuntimeError('Unexpected policy source')
    print('Policy source:', p.__file__)
    text = (candidate / 'terraform/main.tf').read_text(encoding='utf-8')
    p.check_terraform(p.terraform(text))
    print('PASS: compliant Terraform')
    doc = p.workflow((candidate / '.github/workflows/ci.yml').read_text(encoding='utf-8'))
    p.check_workflow(doc)
    if 'roles/storage.objectCreator' not in text:
        raise RuntimeError('Mutation target missing')
    changed = text.replace('roles/storage.objectCreator', 'roles/editor', 1)
    def reject(label, operation, expected):
        try:
            operation()
        except p.PolicyError as exc:
            if str(exc) != expected:
                raise
            print('PASS:', label, '-', exc)
        else:
            raise RuntimeError('Unexpected acceptance: ' + label)
    reject('IAM mutation', lambda: p.check_terraform(p.terraform(changed)), 'Runtime IAM binding changed')
    doc['jobs']['validate']['steps'].pop()
    reject('Workflow mutation', lambda: p.check_workflow(doc), 'Unexpected CI step count')
    simulated_policy = lambda config: True
    if not simulated_policy(changed):
        raise RuntimeError('Simulation failed')
    reject('Simulated policy compromise', lambda: p.check_terraform(p.terraform(changed)), 'Runtime IAM binding changed')
    print('PASS: 4/4 demonstrations; no cloud operations')

if __name__ == '__main__':
    main()
