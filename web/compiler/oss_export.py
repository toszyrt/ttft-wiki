"""Open-source repository hygiene audit (blocks private hosts, IPs, credentials, and demo plans)."""
from pathlib import Path
import re

INTERNAL_RULES = (
    ('private_host', re.compile(r'\.(?:corp|internal|intranet|local|lan)\b', re.I)),
    ('private_ip', re.compile(r'\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})\b')),
    ('secret_token', re.compile(r'(?:-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16})\b)')),
    ('demo_plan', re.compile(r'"demo"\s*:\s*true\b')),
)

SCAN_EXTS = {'.md', '.json', '.yaml', '.yml', '.sh', '.py', '.patch', '.txt', '.ts', '.mts', '.vue'}
SKIP_DIRS = {'node_modules', '.venv', '.generated', 'dist', 'cache', '__pycache__', '.git'}


def _has_internal_match(text: str) -> list[tuple[str, int, str]]:
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule_name, rx in INTERNAL_RULES:
            if rx.search(line):
                hits.append((rule_name, lineno, line.strip()[:120]))
    return hits


def audit_open_source(root: Path) -> dict:
    """Scan repository data/ and web/site/.vitepress/ for private hosts, IPs, secrets, and demo plans."""
    findings: list[dict] = []
    scan_roots = [root / 'data', root / 'web' / 'site' / '.vitepress']
    for base in scan_roots:
        if not base.is_dir():
            continue
        for p in sorted(base.rglob('*')):
            if not p.is_file() or p.suffix.lower() not in SCAN_EXTS:
                continue
            if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
                continue
            txt = p.read_text(encoding='utf-8', errors='ignore')
            for rule_name, lineno, snippet in _has_internal_match(txt):
                findings.append({
                    'file': p.relative_to(root).as_posix(),
                    'line': lineno,
                    'rule': rule_name,
                    'snippet': snippet,
                })

    by_rule: dict[str, int] = {}
    by_file: dict[str, int] = {}
    for f in findings:
        by_rule[f['rule']] = by_rule.get(f['rule'], 0) + 1
        by_file[f['file']] = by_file.get(f['file'], 0) + 1

    return {
        'clean': len(findings) == 0,
        'totalFindings': len(findings),
        'affectedFiles': len(by_file),
        'byRule': by_rule,
        'findings': findings,
    }
