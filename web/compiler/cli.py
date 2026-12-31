"""CLI entry point for the TTFT.WIKI Knowledge Graph Compiler."""
import argparse
from pathlib import Path
import sys

WEB_ROOT = Path(__file__).resolve().parent.parent
ROOT = WEB_ROOT.parent
if str(WEB_ROOT) not in sys.path:
    sys.path.insert(0, str(WEB_ROOT))

from compiler.emit_vitepress import emit_vitepress
from compiler.graph import compile_graph
from compiler.history import collect_history
from compiler.loader import load_all
from compiler.oss_export import audit_open_source
from compiler.taxonomy import Taxonomy
from compiler.validator import validate


def run_compile(root: Path = ROOT, out_dir: Path | None = None, check_only: bool = False):
    taxonomy = Taxonomy.load(root)
    bundle = load_all(root, taxonomy)
    warnings = validate(bundle, taxonomy)
    graph = compile_graph(bundle, taxonomy)
    history = collect_history(root, bundle['entries'])

    if graph['ambiguousTerms']:
        for term, ids in sorted(graph['ambiguousTerms'].items()):
            warnings.append(f'ambiguous autolink term {term!r} skipped ({", ".join(ids)})')

    if check_only:
        return {'bundle': bundle, 'graph': graph, 'history': history, 'warnings': warnings}

    dest = out_dir or (root / 'web' / 'site' / '.generated')
    payload = emit_vitepress(root, bundle, taxonomy, graph, history, dest)
    return {'bundle': bundle, 'graph': graph, 'history': history, 'payload': payload, 'warnings': warnings}


def main():
    parser = argparse.ArgumentParser(description='TTFT.WIKI Build-time Knowledge Graph Compiler')
    parser.add_argument('command', choices=['check', 'build', 'oss-audit'], nargs='?', default='build')
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--out', type=Path, default=None)
    parser.add_argument('--strict', action='store_true', help='Exit non-zero if oss-audit finds private/unsafe references')
    args = parser.parse_args()

    if args.command == 'oss-audit':
        report = audit_open_source(args.root)
        status = 'CLEAN' if report['clean'] else 'NEEDS_SCRUB'
        rules_str = ' | '.join(f'{k}={v}' for k, v in sorted(report['byRule'].items())) or 'none'
        print(f'[compiler:oss-audit] {status} | findings={report["totalFindings"]} | files={report["affectedFiles"]} | {rules_str}')
        for item in report['findings'][:30]:
            print(f'  [{item["rule"]}] {item["file"]}:{item["line"]} -> {item["snippet"]}')
        if report['totalFindings'] > 30:
            print(f'  ... ({report["totalFindings"] - 30} more findings omitted)')
        if args.strict and not report['clean']:
            sys.exit(1)
        return

    res = run_compile(args.root, args.out, check_only=(args.command == 'check'))
    counts = {}
    for e in res['bundle']['entries'].values():
        if e['status'] == 'verified':
            counts[e['type']] = counts.get(e['type'], 0) + 1
    summary = ' | '.join(f'{k}={v}' for k, v in sorted(counts.items()))
    print(f'[compiler:{args.command}] OK | icons={len(res["bundle"]["icons"])} | symbols={res["graph"]["symbolCount"]} | {summary}')
    if args.command == 'build':
        out_path = (args.out or (args.root / 'web' / 'site' / '.generated')) / 'graph.json'
        size_kb = out_path.stat().st_size / 1024
        print(f'[compiler:build] graph.json = {size_kb:.1f} KB ({out_path})')
    for w in res['warnings']:
        print(f'[compiler:warn] {w}', file=sys.stderr)


if __name__ == '__main__':
    main()
