"""Git first-parent entry history collector (single-pass O(commits) scan)."""
from pathlib import Path
import subprocess

MAX_COMMITS_PER_ENTRY = 15


def _git(repo: Path, *args: str) -> str | None:
    try:
        return subprocess.check_output(
            ['git', *args], cwd=repo, stderr=subprocess.DEVNULL
        ).decode('utf-8', errors='replace')
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def _parse_batch_log(raw: str, path_to_eids: dict[str, list[str]], limit_per_entry: int | None):
    per_entry: dict[str, list[dict]] = {}
    latest_date: dict[str, str] = {}
    if not raw:
        return per_entry, latest_date

    # Records separated by \x1e: header line "<sha>\x00<iso>\x00<subject>" followed by touched paths
    for rec in raw.split('\x1e'):
        rec = rec.strip()
        if not rec:
            continue
        lines = rec.splitlines()
        parts = lines[0].split('\x00')
        if len(parts) != 3:
            continue
        sha, when, subject = parts
        day = when[:10]
        for rel in lines[1:]:
            rel = rel.strip()
            if not rel or rel not in path_to_eids:
                continue
            for eid in path_to_eids[rel]:
                if eid not in latest_date:
                    latest_date[eid] = day
                bucket = per_entry.setdefault(eid, [])
                if limit_per_entry is None or len(bucket) < limit_per_entry:
                    bucket.append({
                        'sha': sha,
                        'time': when,
                        'subject': subject,
                        'comparison': [],
                    })
    return per_entry, latest_date


def collect_history(repo: Path, entries: dict[str, dict]) -> dict:
    head_sha = (_git(repo, 'rev-parse', 'HEAD') or '').strip()

    path_to_eids: dict[str, list[str]] = {}
    for eid, entry in entries.items():
        src = entry['meta'].get('sourcePath')
        if src:
            path_to_eids.setdefault(src, []).append(eid)

    raw_log = _git(
        repo, 'log', '--first-parent', '--name-only',
        '--format=%x1e%H%x00%cI%x00%s', 'HEAD',
    ) or ''
    post_map, post_dates = _parse_batch_log(raw_log, path_to_eids, MAX_COMMITS_PER_ENTRY)

    per_entry: dict[str, list[dict]] = {eid: post_map.get(eid, []) for eid in entries}
    for eid, day in post_dates.items():
        entries[eid]['meta']['updatedAt'] = day

    return {
        'headSha': head_sha[:10] if head_sha else None,
        'entries': per_entry,
    }
