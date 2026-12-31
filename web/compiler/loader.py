"""Load all repository sources into unified Entry objects (Everything is an Entry)."""
from datetime import date
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

from compiler.bundles import read_bundle
from compiler.taxonomy import Taxonomy
from compiler.yaml_util import load_yaml_unique

BLOCKED_FIELDS = {
    'messages', 'request_json', 'response_content', 'api_key', 'authorization',
    'password', 'secret', 'kubeconfig', 'access_token', 'raw_payload',
}
ID_RE = re.compile(r'^[a-z0-9][a-z0-9_-]*$')
ICON_EXTS = ('.png', '.webp', '.svg')


def check(cond: bool, msg: str):
    if not cond:
        raise ValueError(msg)


def check_https(url: str, label: str):
    check(isinstance(url, str) and bool(url), f'{label}: missing URL')
    u = urlsplit(url)
    check(u.scheme == 'https' and bool(u.hostname) and u.username is None, f'{label}: invalid HTTPS URL {url!r}')


def parse_json_strict(text: str, path_label: str):
    def unique_pairs(items):
        out = {}
        for k, v in items:
            check(k not in out, f'{path_label}: duplicate key {k!r}')
            out[k] = v
        return out

    try:
        obj = json.loads(text, object_pairs_hook=unique_pairs)
    except json.JSONDecodeError as exc:
        raise ValueError(f'{path_label}: invalid JSON ({exc})') from exc

    def inspect(node):
        if isinstance(node, dict):
            for k, v in node.items():
                check(k.lower() not in BLOCKED_FIELDS, f'{path_label}: forbidden field {k!r}')
                if k in ('source', 'url', 'architectureSource', 'extraSource'):
                    check_https(v, f'{path_label}.{k}')
                inspect(v)
        elif isinstance(node, list):
            for item in node:
                inspect(item)
        elif isinstance(node, float):
            check(math.isfinite(node), f'{path_label}: non-finite number')

    inspect(obj)
    return obj


def read_json_file(path: Path, root: Path):
    check(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), f'path outside repo: {path}')
    return parse_json_strict(path.read_text(encoding='utf-8'), path.relative_to(root).as_posix())


def split_frontmatter(path: Path, root: Path):
    check(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), f'path outside repo: {path}')
    raw = path.read_text(encoding='utf-8').replace('\r\n', '\n').strip()
    if raw.startswith('---\n'):
        fm_text, sep, body = raw[4:].partition('\n---\n')
        check(bool(sep), f'{path}: unterminated frontmatter')
        return fm_text.strip(), body.strip()
    return None, raw


def strip_inline_md(text: str) -> str:
    """Strip inline Markdown markers (**bold**, `code`, [label](url)) for plain-text summaries."""
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    s = re.sub(r'\*\*([^\*\n]+?)\*\*', r'\1', s)
    s = re.sub(r'`([^`\n]+)`', r'\1', s)
    return s


def parse_md_doc(body_text: str, path_label: str):
    """Extract # H1 title, lead summary paragraph, and body markdown."""
    chunks = re.split(r'\n\s*\n', body_text.strip(), maxsplit=2)
    check(len(chunks) >= 2, f'{path_label}: expected # title, blank line, summary, and body')
    title_line = chunks[0].strip()
    check(bool(re.fullmatch(r'# \S[^\n]*', title_line)), f'{path_label}: first line must be "# Title"')
    title = title_line[2:].strip()
    summary = strip_inline_md(' '.join(line.strip() for line in chunks[1].splitlines()).strip())
    check(bool(summary) and not summary.startswith('#'), f'{path_label}: missing plain summary paragraph')
    rest = chunks[2].strip() if len(chunks) == 3 else ''
    return title, summary, rest


def reading_minutes(text: str) -> int:
    clean = re.sub(r'```[\s\S]*?```', '', text or '')
    chars = len(re.sub(r'\s+', '', clean))
    return max(1, round(chars / 400))


def api_model_slug(provider_id: str, model_id: str) -> str:
    return model_id if model_id.startswith(provider_id + '-') else f'{provider_id}-{model_id}'


def load_icons(root: Path) -> dict[str, Path]:
    icons_root = root / 'data' / 'assets' / 'icons'
    check(icons_root.is_dir(), f'Missing icons directory: {icons_root}')
    icon_map: dict[str, Path] = {}

    def register(key: str, path: Path):
        check(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), f'icon outside repo: {path}')
        check(key not in icon_map, f'duplicate icon key {key!r}: {path}')
        icon_map[key] = path

    for brand_name in ('brand.svg', 'brand.png'):
        brand = icons_root / brand_name
        if brand.is_file():
            register('brand', brand)
            break

    for folder, prefix in (
        ('ui', ''),
        ('providers', 'provider-'),
        ('hardware', ''),
        ('models', ''),
        ('concepts', ''),
    ):
        d = icons_root / folder
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.is_file() and p.suffix.lower() in ICON_EXTS:
                register(prefix + p.stem, p)

    return icon_map


def load_scenario(root: Path) -> dict:
    sc = read_json_file(root / 'data' / 'scenario.json', root)
    for k in ('as_of', 'days', 'utilization', 'discount', 'cache', 'peak'):
        check(k in sc, f'scenario.json: missing {k}')
    date.fromisoformat(sc['as_of'])
    check(1 <= sc['days'] <= 31, 'scenario.json: days out of range')
    check(0 <= sc['discount'] <= 10, 'scenario.json: discount out of range')
    for k in ('utilization', 'cache', 'peak'):
        check(0 <= sc[k] <= 100, f'scenario.json: {k} out of range')
    if 'usd_rate' in sc:
        check(isinstance(sc['usd_rate'], (int, float)) and sc['usd_rate'] > 0, 'scenario.json: usd_rate must be > 0')
    return sc


def load_router_benchmarks(root: Path) -> list:
    path = root / 'data/docs/benchmark/router-aggregate.json'
    if not path.is_file():
        return []
    groups = read_json_file(path, root)
    check(isinstance(groups, list) and len(groups) > 0, f'{path}: expected non-empty list')
    for g in groups:
        for f in ('id', 'title', 'model', 'nodes', 'hardware', 'dataset', 'layout', 'date',
                  'default', 'windows', 'rows', 'status', 'version', 'engine', 'source', 'note', 'test'):
            check(f in g, f'{path}: group missing {f}')
    return groups


SEMANTIC_REL_FIELDS = (
    ('synergies', 'synergizes_with'),
    ('requires', 'requires'),
    ('alternatives', 'alternative_to'),
)


def parse_semantic_relations(raw_obj: dict, path_label: str, default_type: str = 'concept') -> list[dict]:
    """Parse optional synergies / requires / alternatives into unified explicit relation edges."""
    rels: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for field, kind in SEMANTIC_REL_FIELDS:
        items = raw_obj.get(field)
        if items is None:
            continue
        check(isinstance(items, list), f'{path_label}: {field} must be a list')
        for item in items:
            if isinstance(item, str):
                ref, note = item.strip(), ''
            elif isinstance(item, dict) and isinstance(item.get('id'), str):
                ref = item['id'].strip()
                note = str(item.get('note') or '').strip()
            else:
                raise ValueError(f'{path_label}: invalid {field} item {item!r}')
            check(bool(ref), f'{path_label}: empty target in {field}')
            target = ref if ':' in ref else f'{default_type}:{ref}'
            key = (kind, target)
            if key in seen:
                continue
            seen.add(key)
            rel = {'kind': kind, 'target': target, 'source': 'explicit'}
            if note:
                rel['role'] = note
            rels.append(rel)
    return rels


def _band(groups: list, prefix: str) -> str:
    for g in groups:
        for k, v in g.get('items', []):
            if k.startswith(prefix) and v != '未测':
                return v
    return '—'


def _parse_first_num(text: str) -> float | None:
    if not text or text == '—':
        return None
    m = re.search(r'([0-9][0-9,]*(?:\.[0-9]+)?)', str(text))
    if not m:
        return None
    return float(m.group(1).replace(',', ''))


def _parse_bw_tbs(text: str) -> float | None:
    val = _parse_first_num(text)
    if val is None:
        return None
    low = str(text).lower()
    if 'gb/s' in low or 'gib/s' in low:
        return round(val / 1000.0, 2)
    return round(val, 2)


def _parse_context_k(text: str | None, max_ctx: int | None = None) -> int | None:
    if isinstance(max_ctx, int) and max_ctx > 0:
        return round(max_ctx / 1024)
    if not text:
        return None
    s = str(text).strip().upper()
    m = re.match(r'^([0-9]+(?:\.[0-9]+)?)\s*([KM])?$', s)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2)
    if unit == 'M':
        return round(num * 1024)
    if unit == 'K':
        return round(num)
    return round(num / 1024)


def load_home(root: Path) -> dict:
    path = root / 'data' / 'home.yaml'
    if not path.is_file():
        return {'repoUrl': '', 'repoBranch': 'main', 'quickNav': [], 'featured': [], 'navRows': [], 'baseline': []}
    raw = load_yaml_unique(path.read_text(encoding='utf-8'), 'data/home.yaml') or {}
    check(isinstance(raw, dict), 'data/home.yaml: expected mapping')
    repo_url = str(raw.get('repoUrl') or '').strip().rstrip('/')
    if repo_url:
        check_https(repo_url, 'data/home.yaml.repoUrl')
    return {
        'repoUrl': repo_url,
        'repoBranch': str(raw.get('repoBranch') or 'main').strip(),
        'quickNav': raw.get('quickNav') or [],
        'featured': raw.get('featured') or [],
        'navRows': raw.get('navRows') or [],
        'baseline': raw.get('baseline') or [],
    }


def load_all(root: Path, taxonomy: Taxonomy) -> dict:
    icons = load_icons(root)
    scenario = load_scenario(root)
    home = load_home(root)
    router = load_router_benchmarks(root)
    entries: dict[str, dict] = {}
    redirects: dict[str, str] = {}

    def add_entry(entry: dict):
        eid = entry['id']
        check(eid not in entries, f'Duplicate entry id: {eid}')
        entries[eid] = entry

    # 1. Hardware entries
    hw_dir = root / 'data/hardware'
    for p in sorted(hw_dir.glob('*.json')):
        raw = read_json_file(p, root)
        hid = raw['id']
        check(bool(ID_RE.match(hid)) and p.stem == hid, f'{p}: id must match filename')
        cat = raw['category'].split('/')
        taxonomy.validate_category(cat, p.relative_to(root).as_posix())
        rent = raw.get('rent')
        bw = _band(raw['groups'], '显存 Triad')
        if bw == '—':
            bw = _band(raw['groups'], '单卡显存带宽')
        if bw == '—':
            bw = _band(raw['groups'], '显存带宽')
        fp = _band(raw['groups'], 'FP8')
        if fp == '—':
            fp = _band(raw['groups'], 'BF16')
        fp8_str = _band(raw['groups'], 'FP8')
        fp4_str = _band(raw['groups'], 'NVFP4')
        if fp4_str == '—':
            fp4_str = _band(raw['groups'], 'MXFP4')
        if fp4_str == '—':
            fp4_str = _band(raw['groups'], 'FP4')
        bf16_str = _band(raw['groups'], 'BF16')
        if bf16_str == '—':
            bf16_str = _band(raw['groups'], 'FP16 / BF16')
        interconnect = _band(raw['groups'], '卡间互连')
        tdp_str = _band(raw['groups'], '单卡 TDP')
        hw_table_metrics = {
            'arch': _band(raw['groups'], 'GPU 架构'),
            'vramGiB': _parse_first_num(raw['memory']),
            'vramLabel': raw['memory'],
            'bandwidthTBs': _parse_bw_tbs(bw),
            'bandwidthLabel': bw,
            'fp8Tflops': _parse_first_num(fp8_str),
            'fp4Tflops': _parse_first_num(fp4_str),
            'bf16Tflops': _parse_first_num(bf16_str),
            'tdpW': _parse_first_num(tdp_str),
            'interconnect': interconnect,
            'hasNvlink': ('nvlink' in interconnect.lower()) and ('无 nvlink' not in interconnect.lower()),
            'rentMonth': rent['month'] if rent else None,
        }

        infobox_rows = [
            {'label': 'GPU 芯片', 'value': raw['gpu']},
            {'label': 'GPU 架构', 'value': _band(raw['groups'], 'GPU 架构')},
            {'label': '整机形态', 'value': f"单机 {raw['count']} 卡"},
            {'label': '单卡显存容量', 'value': raw['memory']},
            {'label': '显存带宽', 'value': bw},
            {'label': '算力参考', 'value': fp},
        ]
        if rent:
            infobox_rows.append({'label': '参考月租', 'value': f"¥{rent['month']:,} / 月"})

        add_entry({
            'id': f'hardware:{hid}',
            'type': 'hardware',
            'slug': f'/hardware/{hid}/',
            'title': raw['name'],
            'shortTitle': raw['name'],
            'aliases': raw.get('aliases', []),
            'summary': raw['summary'],
            'category': cat,
            'order': raw.get('order', 999),
            'icon': hid,
            'hasOwnIcon': True,
            'colorToken': 'c-hardware',
            'badge': f"{raw['count']} × {raw['memory']}",
            'kicker': f"物理机型 ({raw['count']} 卡整机)",
            'status': 'verified',
            'sources': [{'label': '硬件规格来源', 'url': raw['source']}],
            'infobox': [{'title': '基础规格', 'rows': infobox_rows}],
            'categories': raw.get('categories', []),
            'relations': parse_semantic_relations(raw, p.relative_to(root).as_posix()),
            'plugins': ['spec-tables', 'related-plans', 'git-history'],
            'data': {
                'hid': hid,
                'gpu': raw['gpu'],
                'count': raw['count'],
                'memory': raw['memory'],
                'rent': rent,
                'groups': raw['groups'],
                'tableMetrics': hw_table_metrics,
            },
            'bodyMarkdown': '',
            'meta': {'sourcePath': p.relative_to(root).as_posix()},
        })

    # 2. Providers & Open-Weights Models
    models_root = root / 'data/models'
    for pdir in sorted(d for d in models_root.iterdir() if d.is_dir()):
        pid = pdir.name
        check(bool(ID_RE.match(pid)), f'{pdir}: invalid provider directory name')
        pfile = pdir / 'provider.json'
        praw = read_json_file(pfile, root)
        check(praw['id'] == pid, f'{pfile}: provider id mismatch')
        prov_cat = ['model']
        cat_node = taxonomy.validate_category(['model', pid], pfile.relative_to(root).as_posix())

        model_files = sorted(m for m in pdir.glob('*.json') if m.name != 'provider.json')
        check(len(model_files) > 0, f'{pdir}: provider has no models')

        prov_rows = [
            {'label': '地区', 'value': praw['region']},
            {'label': '收录模型', 'value': f'{len(model_files)} 款'},
            *[{'label': k, 'value': v} for k, v in praw.get('billing', [])],
        ]
        add_entry({
            'id': f'provider:{pid}',
            'type': 'provider',
            'slug': f'/providers/{pid}/',
            'title': praw['name'],
            'shortTitle': praw['name'],
            'aliases': praw.get('aliases', []),
            'summary': praw['summary'],
            'category': prov_cat,
            'order': cat_node.get('order', 999),
            'icon': f'provider-{pid}',
            'hasOwnIcon': True,
            'colorToken': 'c-providers',
            'badge': f"{praw['region']} {len(model_files)} 款模型",
            'kicker': f"{praw['region']}模型厂商",
            'status': 'verified',
            'sources': [{'label': '官方定价页', 'url': praw['source']}],
            'infobox': [{'title': '厂商概览', 'rows': prov_rows}],
            'relations': [],
            'plugins': ['rate-table', 'related-plans', 'git-history'],
            'data': {
                'pid': pid,
                'region': praw['region'],
                'defaultModel': praw.get('default_model'),
                'billing': praw.get('billing', []),
                'modelIds': [f'model:{pid}/{m.stem}' for m in model_files],
            },
            'bodyMarkdown': '',
            'meta': {'sourcePath': pfile.relative_to(root).as_posix()},
        })

        for idx, mpath in enumerate(model_files, 1):
            mraw = read_json_file(mpath, root)
            mid = mraw['id']
            check(bool(ID_RE.match(mid)) and mpath.stem == mid, f'{mpath}: model id must match filename')
            check(mraw['provider'] == pid, f'{mpath}: provider mismatch')
            mcat = mraw['category'].split('/')
            taxonomy.validate_category(mcat, mpath.relative_to(root).as_posix())
            slug = f'/models/{api_model_slug(pid, mid)}/'
            pr = mraw['pricing']
            spec = mraw.get('spec')

            rows = [{'label': '所属厂商', 'value': praw['name']}]
            if spec:
                rows.extend([
                    {'label': '模型架构', 'value': spec['architecture']},
                    {'label': '数值精度', 'value': spec['precision']},
                    {'label': '文本主干', 'value': f"{spec['layers']} 层"},
                    {'label': '最大上下文', 'value': spec['context']},
                ])
            else:
                rows.append({'label': '地区', 'value': praw['region']})
            rows.extend([
                {'label': '输入单价', 'value': f"¥{pr['input']:g} / 百万"},
                {'label': '缓存命中', 'value': f"¥{pr['cached']:g} / 百万"},
                {'label': '输出单价', 'value': f"¥{pr['output']:g} / 百万"},
            ])
            if pr.get('offpeak') is not None:
                rows.append({'label': '非高峰系数', 'value': f"{pr['offpeak']}×"})

            badge = f"{spec['architecture']} / {spec['precision']}" if spec else f"¥{pr['input']:g} / ¥{pr['output']:g}"
            for legacy_id in mraw.get('legacy_ids', []):
                redirects[f'/models/{legacy_id}/'] = slug

            add_entry({
                'id': f'model:{pid}/{mid}',
                'type': 'model',
                'slug': slug,
                'title': mraw['name'],
                'shortTitle': mraw['name'],
                'aliases': mraw.get('aliases', []),
                'summary': mraw['summary'],
                'category': mcat,
                'order': mraw.get('order', idx),
                'icon': f'provider-{pid}',
                'hasOwnIcon': True,
                'colorToken': 'c-models',
                'badge': badge,
                'kicker': f"{praw['region']}模型",
                'status': 'verified',
                'sources': mraw.get('sources', [{'label': '官方定价页', 'url': praw['source']}]),
                'infobox': [{'title': '模型规格与价目', 'rows': rows}],
                'categories': mraw.get('categories', []),
                'relations': [
                    {'kind': 'produced_by', 'target': f'provider:{pid}', 'source': 'explicit'},
                    *parse_semantic_relations(mraw, mpath.relative_to(root).as_posix()),
                ],
                'plugins': ['rate-card', 'spec-tables', 'related-plans', 'git-history', *(['model-visualizer'] if mraw.get('architecture_viz') else [])],
                'data': {
                    'providerId': f'provider:{pid}',
                    'providerKey': pid,
                    'modelKey': mid,
                    'region': praw['region'],
                    'isDefault': praw.get('default_model') == mid,
                    'pricing': pr,
                    'spec': spec,
                    'groups': mraw.get('groups', []),
                    'revisions': mraw.get('revisions', []),
                    'billing': praw.get('billing', []),
                    'architectureViz': mraw.get('architecture_viz'),
                    'tableMetrics': {
                        'provider': praw['name'],
                        'arch': spec['architecture'] if spec else '—',
                        'precision': spec['precision'] if spec else '—',
                        'layers': spec.get('layers') if spec else None,
                        'totalParamsB': (mraw.get('architecture_viz') or {}).get('totalParamsB'),
                        'activeParamsB': (mraw.get('architecture_viz') or {}).get('activeParamsB'),
                        'contextK': _parse_context_k(spec.get('context') if spec else None, (mraw.get('architecture_viz') or {}).get('maxContext')),
                        'contextLabel': spec.get('context') if spec else '—',
                        'inputPrice': pr['input'],
                        'cachedPrice': pr['cached'],
                        'outputPrice': pr['output'],
                        'offpeak': pr.get('offpeak'),
                        'has3dViz': bool(mraw.get('architecture_viz')),
                    },
                },
                'bodyMarkdown': '',
                'meta': {'sourcePath': mpath.relative_to(root).as_posix()},
            })

    # 3. Standards Triad: Datasets, Protocols, and Evaluation Harnesses (AgentX versions)
    for sub, etype, route_prefix, icon_name, kicker, color_tok in (
        ('datasets', 'dataset', '/datasets/', 'datasets', '标准评测数据集', 'c-datasets'),
        ('protocols', 'protocol', '/protocols/', 'protocols', '官方测试方法', 'c-protocols'),
        ('harnesses', 'harness', '/harnesses/', 'benchmark', '评测工具与版本', 'c-performance'),
    ):
        sdir = root / 'data/standards' / sub
        if not sdir.is_dir():
            continue
        for idx, p in enumerate(sorted(sdir.glob('*.json')), 1):
            raw = read_json_file(p, root)
            uid = raw['id']
            check(bool(ID_RE.match(uid)) and p.stem == uid, f'{p}: id must match filename')
            cat = raw.get('category', 'plan/standards').split('/')
            taxonomy.validate_category(cat, p.relative_to(root).as_posix())
            badge_map = {'dataset': '数据集', 'protocol': '测试方法', 'harness': '压测工具版本'}
            add_entry({
                'id': f'{etype}:{uid}',
                'type': etype,
                'slug': f'{route_prefix}{uid}/',
                'title': raw['name'],
                'shortTitle': raw['name'],
                'aliases': raw.get('aliases', []),
                'summary': raw['summary'],
                'category': cat,
                'order': raw.get('order', idx),
                'icon': icon_name,
                'colorToken': color_tok,
                'badge': badge_map[etype],
                'kicker': kicker,
                'status': 'verified',
                'sources': [{'label': '官方规范', 'url': raw['source']}],
                'infobox': [{'title': '规格参数', 'rows': [{'label': k, 'value': v} for k, v in raw['items'][:5]]}],
                'categories': ['concept/cache-perf/eval-metrics'],
                'relations': [],
                'plugins': ['spec-table', 'related-plans', 'git-history'],
                'data': {'uid': uid, 'version': raw.get('version', ''), 'items': raw['items']},
                'bodyMarkdown': '',
                'meta': {'sourcePath': p.relative_to(root).as_posix()},
            })

    # 4. Best Practice Plans (self-contained with embedded metrics + optional deployment bundles)
    plans_dir = root / 'data/plans'
    for pdir in sorted(d for d in plans_dir.iterdir() if d.is_dir()):
        plan_file = pdir / 'plan.md'
        if not plan_file.is_file():
            continue
        fm_text, body_text = split_frontmatter(plan_file, root)
        check(bool(fm_text), f'{plan_file}: missing JSON frontmatter')
        meta = parse_json_strict(fm_text, plan_file.relative_to(root).as_posix())
        pid = meta['id']
        check(bool(ID_RE.match(pid)) and pdir.name == pid, f'{plan_file}: plan id must match dir')
        cat = meta.get('category', 'plan/featured').split('/')
        taxonomy.validate_category(cat, plan_file.relative_to(root).as_posix())

        title, summary, rest_md = parse_md_doc(body_text, plan_file.relative_to(root).as_posix())
        model_id = f"model:{meta['model']}"
        hw_id = f"hardware:{meta['hardware']}"
        total_gpus = meta['nodes'] * meta['gpus_per_node']

        # Normalize embedded metrics + extra_metrics (or unified runs[]) into a clean runs list
        raw_runs: list[dict] = []
        if meta.get('runs'):
            check(isinstance(meta['runs'], list) and len(meta['runs']) > 0, f'{plan_file}: runs must be a non-empty list')
            raw_runs.extend(meta['runs'])
        else:
            check(bool(meta.get('metrics')), f'{plan_file}: plan must embed metrics or runs[]')
            raw_runs.append(meta['metrics'])
            raw_runs.extend(meta.get('extra_metrics') or [])

        runs: list[dict] = []
        seen_rel_targets: set[tuple[str, str]] = set()
        rels = [
            {'kind': 'runs_model', 'target': model_id, 'source': 'explicit',
             **({'role': f"revision:{meta['model_revision']}"} if meta.get('model_revision') else {})},
            {'kind': 'uses_hardware', 'target': hw_id, 'source': 'explicit'},
        ]

        for r_idx, raw_r in enumerate(raw_runs):
            rm = dict(raw_r)
            ds_id = f"dataset:{rm['dataset']}"
            pr_id = f"protocol:{rm['protocol']}"
            hn_id = f"harness:{rm['harness']}" if rm.get('harness') else None
            rm['datasetId'] = ds_id
            rm['protocolId'] = pr_id
            if hn_id:
                rm['harnessId'] = hn_id
            rm['label'] = rm.get('label') or rm.get('window') or f'实测口径 #{r_idx + 1}'
            if total_gpus > 0 and isinstance(rm.get('output_tps'), (int, float)):
                rm['tpsPerGpu'] = round(rm['output_tps'] / total_gpus, 2)
            tpot = rm.get('tpot_p95_ms') or rm.get('latency_ms')
            if isinstance(tpot, (int, float)) and tpot > 0:
                rm['userSpeedTps'] = round(1000.0 / tpot, 2)
            runs.append(rm)

            for kind, tgt in (('uses_dataset', ds_id), ('uses_protocol', pr_id), *(([('uses_harness', hn_id)]) if hn_id else [])):
                if (kind, tgt) not in seen_rel_targets:
                    seen_rel_targets.add((kind, tgt))
                    rels.append({'kind': kind, 'target': tgt, 'source': 'explicit'})

        metrics = runs[0]

        bundle_data = None
        bundle_zip = None
        bundle_dir = pdir / 'bundle'
        if (bundle_dir / 'bundle.json').is_file():
            model_entry = entries.get(model_id)
            context = {
                'format': 'ttft.wiki/deployment/v3',
                'plan': pid,
                'date': meta['date'],
                'target': {k: meta[k] for k in ('model', 'hardware', 'nodes', 'gpus_per_node', 'route', 'layout')},
                'weights': {
                    'name': model_entry['title'] if model_entry else meta['model'],
                    'revision': meta.get('model_revision'),
                },
                'config': meta['config'],
                'metrics': metrics,
                'references': meta['manifests'],
                'notes': body_text,
            }
            raw_bundle = read_bundle(bundle_dir, context)
            bundle_zip = raw_bundle.pop('zipBytes')
            raw_bundle.pop('archiveB64', None)
            raw_bundle['zipUrl'] = f'/packages/{pid}.zip'
            bundle_data = raw_bundle

        display_name = meta.get('short_name') or title or pid
        hw_name = entries[hw_id]['title'] if hw_id in entries else meta['hardware']
        for legacy_id in meta.get('legacy_ids', []):
            redirects[f'/plans/{legacy_id}/'] = f'/plans/{pid}/'

        plan_aliases = [pid] if pid != display_name else []
        if meta.get('name') and meta['name'] not in (display_name, pid):
            plan_aliases.append(meta['name'])

        add_entry({
            'id': f'plan:{pid}',
            'type': 'plan',
            'slug': f'/plans/{pid}/',
            'title': display_name,
            'shortTitle': display_name,
            'aliases': plan_aliases,
            'summary': summary,
            'category': cat,
            'categories': meta.get('categories', []),
            'order': meta.get('order', 999),
            'icon': 'pd' if meta['route'] == 'pd' else 'plans',
            'hasOwnIcon': True,
            'colorToken': 'c-plans',
            'badge': f"{hw_name} ×{total_gpus} | {meta['layout']}",
            'kicker': '最佳实践配方',
            'status': 'verified',
            'sources': [{'label': '上游方案来源', 'url': meta['source']}],
            'infobox': [],
            'relations': rels,
            'plugins': ['roi-sim', 'plan-workbench', 'plan-bundle', 'git-history'],
            'data': {
                'pid': pid,
                'code': pid,
                'label': meta.get('short_name') or meta['name'],
                'owner': meta.get('owner', ''),
                'modelId': model_id,
                'modelRevision': meta.get('model_revision'),
                'hardwareId': hw_id,
                'nodes': meta['nodes'],
                'gpus_per_node': meta['gpus_per_node'],
                'route': meta['route'],
                'routeLabel': meta.get('route_label') or meta['name'],
                'name': meta['name'],
                'layout': meta['layout'],
                'date': meta['date'],
                'metrics': metrics,
                'runs': runs,
                'extraMetrics': runs[1:],
                'manifests': meta['manifests'],
                'config': meta['config'],
                'bundle': bundle_data,
                '_bundleZip': bundle_zip,
            },
            'bodyMarkdown': f'{summary}\n\n{rest_md}'.strip(),
            'meta': {
                'sourcePath': plan_file.relative_to(root).as_posix(),
                'readingMinutes': reading_minutes(body_text),
                'updatedAt': meta['date'],
            },
        })

    # 5. Concepts (physically nested under data/concepts/<domain>/<subcat>/*.md)
    concepts_dir = root / 'data/concepts'
    redirects['/glossary/'] = '/concepts/'
    for idx, p in enumerate(sorted(concepts_dir.rglob('*.md')), 1):
        if p.name == 'README.md':
            continue
        slug = p.stem
        check(bool(ID_RE.match(slug)), f'{p}: invalid concept slug')
        fm_text, body_text = split_frontmatter(p, root)
        check(bool(fm_text), f'{p}: concept requires YAML frontmatter (status, category, aliases)')
        fm = load_yaml_unique(fm_text, p.relative_to(root).as_posix())
        status = str(fm.get('status', 'Verified')).lower()
        if status != 'verified':
            continue
        rel_dir_parts = list(p.relative_to(concepts_dir).parent.parts)
        derived_cat = ['concept', *rel_dir_parts] if rel_dir_parts else []
        cat = str(fm.get('category', '')).split('/') if fm.get('category') else derived_cat
        if derived_cat:
            check(cat == derived_cat, f'{p}: frontmatter category {"/".join(cat)!r} must match folder path {"/".join(derived_cat)!r}')
        cat_node = taxonomy.validate_category(cat, p.relative_to(root).as_posix())
        extra_cats = fm.get('categories') or []
        check(isinstance(extra_cats, list), f'{p}: categories must be a list')
        for ec in extra_cats:
            taxonomy.validate_category(str(ec).split('/'), p.relative_to(root).as_posix())
        aliases = fm.get('aliases') or []
        check(isinstance(aliases, list) and all(isinstance(a, str) and a.strip() for a in aliases), f'{p}: invalid aliases')
        title_zh = str(fm.get('title_zh') or '').strip()
        short_title = str(fm.get('short_title') or '').strip()
        title, summary, rest_md = parse_md_doc(body_text, p.relative_to(root).as_posix())

        canonical_url = f'/concepts/{slug}/'
        redirects[f'/wiki/glossary-{slug}/'] = canonical_url

        rows = []
        if title_zh:
            rows.append({'label': '中文译名', 'value': title_zh})
        rows.append({'label': '主分类', 'value': cat_node['label']})
        if extra_cats:
            cross_labels = [taxonomy.nodes[str(ec)]['label'] for ec in extra_cats if str(ec) in taxonomy.nodes]
            if cross_labels:
                rows.append({'label': '交叉分类', 'value': '、'.join(cross_labels)})
        if aliases:
            rows.append({'label': '常见别名', 'value': '、'.join(aliases)})

        add_entry({
            'id': f'concept:{slug}',
            'type': 'concept',
            'slug': canonical_url,
            'title': title,
            'titleZh': title_zh,
            'shortTitle': short_title or title,
            'aliases': aliases,
            'summary': summary,
            'category': cat,
            'categories': [str(ec) for ec in extra_cats],
            'order': fm.get('order', idx),
            'icon': slug if slug in icons else cat_node['icon'],
            'hasOwnIcon': slug in icons,
            'colorToken': f'c-concepts entry-{slug}',
            'badge': cat_node['label'],
            'kicker': f"核心概念 / {cat_node['label']}",
            'status': 'verified',
            'sources': [],
            'infobox': [{'title': '词条档案', 'rows': rows}],
            'relations': parse_semantic_relations(fm, p.relative_to(root).as_posix()),
            'plugins': ['git-history'],
            'data': {'slug': slug, 'categoryLabel': cat_node['label'], 'titleZh': title_zh},
            'bodyMarkdown': rest_md,
            'meta': {
                'sourcePath': p.relative_to(root).as_posix(),
                'readingMinutes': reading_minutes(body_text),
            },
        })

    # 6. Docs (data/docs/{kernel,engine,router,runtime,benchmark}/*.md)
    docs_root = root / 'data/docs'
    if docs_root.is_dir():
        for idx, p in enumerate(sorted(docs_root.rglob('*.md')), 1):
            if p.name == 'README.md' or p.name.endswith('.example'):
                continue
            parts = p.relative_to(docs_root).parts
            sec = parts[0].lower() if len(parts) >= 2 else 'runtime'
            if sec == 'benchmark':
                eid = f'doc:benchmark/{p.stem}'
                canonical_url = f'/wiki/benchmark-{p.stem}/'
                redirects[f'/wiki/report-{p.stem}/'] = canonical_url
                redirects[f'/wiki/benchmarks-{p.stem}/'] = canonical_url
            else:
                eid = f'doc:research/{sec}/{p.stem}'
                canonical_url = f'/wiki/research-{p.stem}/'
            fm_text, body_text = split_frontmatter(p, root)
            fm = load_yaml_unique(fm_text, p.relative_to(root).as_posix()) if fm_text else {}
            status = str(fm.get('status', 'Verified')).lower()
            if status not in ('verified', 'archived'):
                continue
            cat = str(fm['category']).split('/') if 'category' in fm else ['doc', sec]
            cat_node = taxonomy.validate_category(cat, p.relative_to(root).as_posix())
            title, summary, rest_md = parse_md_doc(body_text, p.relative_to(root).as_posix())

            raw_authors = fm.get('authors')
            if raw_authors is None:
                raw_authors = fm.get('author')
            if raw_authors is None:
                raw_authors = fm.get('owner')
            authors_list: list[str] = []
            if isinstance(raw_authors, list):
                authors_list = [str(a).strip() for a in raw_authors if str(a).strip()]
            elif isinstance(raw_authors, str) and raw_authors.strip():
                authors_list = [s.strip() for s in re.split(r'[,，/、]+', raw_authors) if s.strip()]
            author_label = ' · '.join(authors_list)

            add_entry({
                'id': eid,
                'type': 'doc',
                'slug': canonical_url,
                'title': title,
                'shortTitle': title,
                'aliases': fm.get('aliases', []),
                'summary': summary,
                'category': cat,
                'order': fm.get('order', idx),
                'icon': cat_node['icon'],
                'colorToken': 'c-wiki',
                'badge': '已归档' if status == 'archived' else cat_node['label'],
                'kicker': cat_node['label'],
                'status': status,
                'sources': [],
                'infobox': [],
                'relations': [],
                'plugins': ['git-history'],
                'data': {
                    'section': cat[1],
                    'sectionLabel': cat_node['label'],
                    'sectionIcon': cat_node['icon'],
                    'author': author_label,
                    'authors': authors_list,
                    'pinned': bool(fm.get('pinned', False)),
                    'supersededBy': str(fm.get('superseded_by') or ''),
                },
                'bodyMarkdown': rest_md,
                'meta': {
                    'sourcePath': p.relative_to(root).as_posix(),
                    'readingMinutes': reading_minutes(body_text),
                    **({'updatedAt': str(fm['date'])} if fm.get('date') else {}),
                },
            })

    return {
        'entries': entries,
        'icons': icons,
        'scenario': scenario,
        'home': home,
        'router': router,
        'redirects': redirects,
    }
