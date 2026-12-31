"""Cross-entry schema, icon, referential integrity, and baseline invariant validation."""
import math
from compiler.taxonomy import Taxonomy


def _num(val, minimum=0.0):
    return type(val) in (int, float) and math.isfinite(val) and val >= minimum


def validate(bundle: dict, taxonomy: Taxonomy) -> list[str]:
    entries = bundle['entries']
    icons = bundle['icons']
    warnings = []
    seen_slugs = {}

    for eid, entry in entries.items():
        # 1. Unique canonical URL slugs
        slug = entry['slug']
        if slug in seen_slugs:
            raise ValueError(f'Duplicate slug {slug!r} for {eid} and {seen_slugs[slug]}')
        seen_slugs[slug] = eid

        # 2. Valid primary and cross-cutting categories in taxonomy.yaml
        taxonomy.validate_category(entry['category'], eid)
        for extra_cat in entry.get('categories', []):
            taxonomy.validate_category(
                extra_cat if isinstance(extra_cat, list) else str(extra_cat).split('/'),
                f'{eid}.categories',
            )

        # 3. Every entry icon MUST resolve to a real asset in assets/icons/
        if entry['icon'] not in icons:
            raise ValueError(f'{eid}: missing icon asset {entry["icon"]!r}')

        # 4. Referential integrity for all explicit relation edges
        for rel in entry['relations']:
            target = rel['target']
            if target == eid:
                raise ValueError(f'{eid}: self-referential relation {rel["kind"]} -> {target}')
            if target not in entries:
                raise ValueError(f'{eid}: broken relation {rel["kind"]} -> {target}')

        # 5. Type-specific numeric / invariant checks
        etype = entry['type']
        data = entry['data']
        if etype == 'hardware':
            if type(data['count']) is not int or data['count'] <= 0:
                raise ValueError(f'{eid}: invalid GPU count')
            if data.get('rent') and not _num(data['rent'].get('month'), 1):
                raise ValueError(f'{eid}: invalid monthly rent')
        elif etype == 'model':
            pr = data['pricing']
            for k in ('input', 'cached', 'output'):
                if not _num(pr.get(k), 0):
                    raise ValueError(f'{eid}: invalid pricing.{k}')
            if 'offpeak' in pr and not (0 <= pr['offpeak'] <= 1):
                raise ValueError(f'{eid}: invalid pricing.offpeak')
        elif etype == 'plan':
            hw = entries[data['hardwareId']]['data']
            if not (type(data['nodes']) is int and data['nodes'] > 0):
                raise ValueError(f'{eid}: invalid nodes')
            if not (type(data['gpus_per_node']) is int and 0 < data['gpus_per_node'] <= hw['count']):
                raise ValueError(f'{eid}: gpus_per_node exceeds hardware capacity')
            if not data.get('config', {}).get('engine'):
                raise ValueError(f'{eid}: missing config.engine')
            runs = data.get('runs') or ([data['metrics']] if data.get('metrics') else [])
            if not runs:
                raise ValueError(f'{eid}: plan must embed at least one measured run')
            for r_idx, m in enumerate(runs):
                for k in ('input_tps', 'output_tps', 'ttft_p95_ms', 'latency_ms'):
                    if not _num(m.get(k), 0):
                        raise ValueError(f'{eid}: invalid embedded runs[{r_idx}].{k}')
                if type(m.get('concurrency')) is not int or m['concurrency'] <= 0:
                    raise ValueError(f'{eid}: invalid embedded runs[{r_idx}].concurrency')

    # 6. Taxonomy icons exist
    for cid, cnode in taxonomy.nodes.items():
        if cnode['icon'] not in icons:
            raise ValueError(f'taxonomy.yaml node {cid!r}: missing icon asset {cnode["icon"]!r}')

    # 7. Validate home.yaml entry references (single source of truth for PortalHome)
    home = bundle.get('home') or {}
    for idx, fc in enumerate(home.get('featured') or []):
        eid = fc.get('entryId')
        if not eid or eid not in entries:
            raise ValueError(f'data/home.yaml featured[{idx}]: unknown entryId {eid!r}')
    for r_idx, row in enumerate(home.get('navRows') or []):
        for l_idx, item in enumerate(row.get('links') or []):
            if isinstance(item, str) and item not in entries:
                raise ValueError(f'data/home.yaml navRows[{r_idx}].links[{l_idx}]: unknown entryId {item!r}')
            elif isinstance(item, dict) and item.get('entryId') and item['entryId'] not in entries:
                raise ValueError(f'data/home.yaml navRows[{r_idx}].links[{l_idx}]: unknown entryId {item["entryId"]!r}')
    for b_idx, row in enumerate(home.get('baseline') or []):
        eid = row.get('entryId')
        if eid and eid not in entries:
            raise ValueError(f'data/home.yaml baseline[{b_idx}]: unknown entryId {eid!r}')

    return warnings
