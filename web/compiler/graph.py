"""Build-time Knowledge Graph Compiler: single symbol table, single scan, unified outlinks/backlinks."""
from collections import Counter
import re

from compiler.markdown import annotate_markdown, norm_term, scan_plain_text
from compiler.taxonomy import Taxonomy

AMBIGUOUS = object()

# Priority order when resolving natural-language mentions (concepts/models/hardware/standards before broad provider names)
AUTOLINK_PRIORITY = {
    'concept': 1,
    'hardware': 2,
    'model': 3,
    'dataset': 4,
    'protocol': 5,
    'harness': 6,
    'provider': 7,
}


def build_symbol_table(entries: dict[str, dict]):
    """Build one canonical term -> EntryId map across all verified entries."""
    table: dict[str, object] = {}
    ambiguous_terms: dict[str, set[str]] = {}
    raw_terms_by_key: dict[str, set[str]] = {}

    verified = [e for e in entries.values() if e['status'] == 'verified' and e['type'] in AUTOLINK_PRIORITY]
    verified.sort(key=lambda e: (AUTOLINK_PRIORITY[e['type']], e['id']))

    for entry in verified:
        eid = entry['id']
        is_provider = entry['type'] == 'provider'
        terms = [entry['title'], *entry.get('aliases', [])]
        for raw_term in terms:
            cleaned_raw = raw_term.strip()
            key = norm_term(cleaned_raw)
            if len(key) < 2:
                continue
            if key not in table:
                table[key] = eid
                raw_terms_by_key.setdefault(key, set()).add(cleaned_raw)
            elif table[key] == eid:
                raw_terms_by_key.setdefault(key, set()).add(cleaned_raw)
                continue
            elif is_provider:
                # Providers yield to more specific concept/model/hardware entries
                continue
            else:
                prev = table[key]
                table[key] = AMBIGUOUS
                ambiguous_terms.setdefault(key, set()).add(eid)
                if isinstance(prev, str):
                    ambiguous_terms[key].add(prev)

    clean_table = {k: v for k, v in table.items() if isinstance(v, str)}
    keys = sorted(clean_table.keys(), key=len, reverse=True)
    if keys:
        def _term_pattern(k: str) -> str:
            # 2-letter all-uppercase ASCII acronyms (e.g. TP, DP, EP, CP, PD, SM, IB) require exact
            # uppercase match so lowercase prose/flags never trigger false-positive autolinks.
            raws = raw_terms_by_key.get(k, set())
            if raws and all(re.fullmatch(r'[A-Z]{2}', r) for r in raws):
                return f'(?-i:{re.escape(k.upper())})'
            return re.escape(k).replace(r'\ ', r'[-\s]+')

        pattern = r'(?<![A-Za-z0-9_-])(?:' + '|'.join(_term_pattern(k) for k in keys) + r')(?![A-Za-z0-9_-]|\.\d)'
        regex = re.compile(pattern, re.IGNORECASE)
    else:
        regex = None

    return clean_table, regex, {k: sorted(v) for k, v in ambiguous_terms.items()}


def compile_graph(bundle: dict, taxonomy: Taxonomy) -> dict:
    entries = bundle['entries']
    symbol_table, regex, ambiguous = build_symbol_table(entries)

    outlinks: dict[str, list[dict]] = {eid: [] for eid in entries}
    backlinks: dict[str, list[dict]] = {eid: [] for eid in entries}
    annotated_markdown: dict[str, str] = {}

    for eid, entry in entries.items():
        mention_counts = Counter()

        # 1. Pre-tokenize summary for zero-regex frontend rendering
        summary_segs, c_sum = scan_plain_text(entry['summary'], symbol_table, regex, eid, entries)
        entry['summarySegments'] = summary_segs
        mention_counts.update(c_sum)

        # 2. Pre-tokenize infobox labels & values for zero-regex frontend rendering
        for grp in entry.get('infobox', []):
            for row in grp.get('rows', []):
                lbl_segs, c_lbl = scan_plain_text(row['label'], symbol_table, regex, eid, entries)
                row['labelSegments'] = lbl_segs
                mention_counts.update(c_lbl)
                val_segs, c_row = scan_plain_text(row['value'], symbol_table, regex, eid, entries)
                row['segments'] = val_segs
                mention_counts.update(c_row)

        # 3. Single-pass Markdown annotation (admonitions + EntryLink injection + mention extraction)
        body_md = entry.get('bodyMarkdown', '')
        if body_md:
            linked_md, c_body = annotate_markdown(body_md, symbol_table, regex, eid, entries)
            annotated_markdown[eid] = linked_md
            mention_counts.update(c_body)
        else:
            annotated_markdown[eid] = ''

        # 4. Also scan hardware/model spec groups (only for verified nodes' mention edges, never raw JSON stringify!)
        for grp in entry.get('data', {}).get('groups', []):
            for _k, v in grp.get('items', []):
                _, c_spec = scan_plain_text(v, symbol_table, regex, eid, entries)
                mention_counts.update(c_spec)

        # 5. Merge explicit relations + autolink mentions into unified directed edges
        explicit_targets = set()
        for rel in entry.get('relations', []):
            edge = {
                'to': rel['target'],
                'kind': rel['kind'],
                'source': 'explicit',
            }
            if 'role' in rel:
                edge['role'] = rel['role']
            outlinks[eid].append(edge)
            explicit_targets.add((rel['target'], rel['kind']))

            back_edge = {
                'from': eid,
                'kind': rel['kind'],
                'source': 'explicit',
            }
            if 'role' in rel:
                back_edge['role'] = rel['role']
            backlinks[rel['target']].append(back_edge)

        for target_id, cnt in mention_counts.items():
            if target_id == eid:
                continue
            outlinks[eid].append({
                'to': target_id,
                'kind': 'mentions',
                'source': 'autolink',
                'count': cnt,
            })
            backlinks[target_id].append({
                'from': eid,
                'kind': 'mentions',
                'source': 'autolink',
                'count': cnt,
            })

    # Sort outlinks & backlinks deterministically: explicit first, then higher count, then type/title
    type_rank = {'plan': 1, 'doc': 2, 'concept': 3, 'model': 4, 'hardware': 5, 'provider': 6, 'dataset': 7, 'protocol': 8, 'harness': 9}

    for eid in outlinks:
        outlinks[eid].sort(key=lambda e: (
            0 if e['source'] == 'explicit' else 1,
            -(e.get('count') or 0),
            type_rank.get(entries[e['to']]['type'], 99),
            entries[e['to']]['title'].lower(),
        ))

    for eid in backlinks:
        backlinks[eid].sort(key=lambda e: (
            0 if e['source'] == 'explicit' else 1,
            -(e.get('count') or 0),
            type_rank.get(entries[e['from']]['type'], 99),
            entries[e['from']]['title'].lower(),
        ))

    # Derive hasPlan / planCount / relatedPlanIds purely from backlinks (zero ad-hoc filtering!)
    for eid, entry in entries.items():
        plan_ids = []
        if entry['type'] in ('model', 'hardware', 'dataset', 'protocol', 'harness'):
            plan_ids = [b['from'] for b in backlinks[eid] if b['source'] == 'explicit' and entries[b['from']]['type'] == 'plan']
        elif entry['type'] == 'provider':
            for mid in entry['data'].get('modelIds', []):
                for b in backlinks.get(mid, []):
                    if b['source'] == 'explicit' and entries[b['from']]['type'] == 'plan' and b['from'] not in plan_ids:
                        plan_ids.append(b['from'])

        plan_ids = sorted(set(plan_ids), key=lambda pid: taxonomy.sort_key(entries[pid]))
        entry['planIds'] = plan_ids
        entry['planCount'] = len(plan_ids)
        entry['hasPlan'] = len(plan_ids) > 0
        entry['breadcrumb'] = taxonomy.breadcrumb(entry['category'])
        primary_cid = '/'.join(entry['category'])
        entry['categoryTags'] = [
            {
                'id': cid,
                'label': taxonomy.nodes[cid]['label'],
                'route': taxonomy.nodes[cid]['categoryRoute'],
                'primary': cid == primary_cid,
            }
            for cid in taxonomy.all_entry_categories(entry)
            if cid in taxonomy.nodes
        ]

    return {
        'outlinks': outlinks,
        'backlinks': backlinks,
        'annotatedMarkdown': annotated_markdown,
        'symbolTable': symbol_table,
        'regex': regex,
        'symbolCount': len(symbol_table),
        'ambiguousTerms': ambiguous,
    }
