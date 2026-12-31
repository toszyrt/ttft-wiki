"""Emit thin VitePress pages, compact graph.json (no raw markdown), and static assets."""
import hashlib
import json
from pathlib import Path
import re
import shutil

from compiler.markdown import annotate_markdown
from compiler.taxonomy import Taxonomy


def _plain_search_text(entry: dict) -> str:
    """Build compact plain-text body for lazy full-text search (strips markdown/code noise)."""
    parts: list[str] = []
    if entry.get('titleZh'):
        parts.append(str(entry['titleZh']))
    body = entry.get('bodyMarkdown') or ''
    if body:
        # Keep inline code terms (e.g. `cuda_mxfp4_decode_moe`), drop fenced code blocks, table rules & URLs
        cleaned = re.sub(r'```[\s\S]*?```', ' ', body)
        cleaned = re.sub(r'(?m)^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$', ' ', cleaned)
        cleaned = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', cleaned)
        cleaned = re.sub(r'https?://\S+', ' ', cleaned)
        cleaned = re.sub(r'[#*`>|_~]+', ' ', cleaned)
        cleaned = re.sub(r'\s*-{3,}\s*', ' ', cleaned)
        cleaned = re.sub(r':::\s*\w*', ' ', cleaned)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        if cleaned:
            parts.append(cleaned[:2400])
    for grp in entry.get('data', {}).get('groups', []):
        for k, v in grp.get('items', []):
            parts.append(f'{k} {v}')
    for k, v in entry.get('data', {}).get('items', []):
        parts.append(f'{k} {v}')
    if entry.get('type') == 'plan':
        owner = entry.get('data', {}).get('owner')
        if owner:
            parts.append(str(owner))
        cfg = entry.get('data', {}).get('config') or {}
        if cfg.get('engine'):
            parts.append(str(cfg['engine']))
        if cfg.get('transport'):
            parts.append(str(cfg['transport']))
    elif entry.get('type') == 'doc':
        author = entry.get('data', {}).get('author')
        if author:
            parts.append(str(author))
    return re.sub(r'\s+', ' ', ' '.join(parts)).strip()[:2800]


def _yaml_str(text: str) -> str:
    return json.dumps(str(text or ''), ensure_ascii=False)


def _write_md(base: Path, rel_path: str, content: str):
    target = base / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.rstrip() + '\n', encoding='utf-8')


def emit_vitepress(root: Path, bundle: dict, taxonomy: Taxonomy, graph: dict, history: dict, out_dir: Path):
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy all icons cleanly to public/icons/ and ambient wallpapers to public/bg/
    public_icons = out_dir / 'public' / 'icons'
    public_icons.mkdir(parents=True, exist_ok=True)
    for icon_key, src_path in sorted(bundle['icons'].items()):
        shutil.copy2(src_path, public_icons / f'{icon_key}{src_path.suffix.lower()}')

    wallpapers_src = root / 'data' / 'assets' / 'wallpapers'
    if wallpapers_src.is_dir():
        public_bg = out_dir / 'public' / 'bg'
        public_bg.mkdir(parents=True, exist_ok=True)
        for wp in sorted(wallpapers_src.iterdir()):
            if wp.is_file() and wp.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp', '.svg'):
                shutil.copy2(wp, public_bg / wp.name)

    # 2. Emit deterministic deployment ZIPs + lazy bundle text payloads to public/packages/
    public_pkgs = out_dir / 'public' / 'packages'
    public_pkgs.mkdir(parents=True, exist_ok=True)
    entries = bundle['entries']
    for eid, entry in entries.items():
        if entry['type'] == 'plan' and entry['data'].get('_bundleZip'):
            pid = entry['data']['pid']
            (public_pkgs / f'{pid}.zip').write_bytes(entry['data']['_bundleZip'])
            b = entry['data'].get('bundle')
            if b and b.get('files'):
                files_map = {f['name']: f['text'] for f in b['files']}
                (public_pkgs / f'{pid}.bundle.json').write_text(
                    json.dumps(files_map, ensure_ascii=False, separators=(',', ':')),
                    encoding='utf-8',
                )

    # 3. Build compact graph.json (ZERO raw markdown, ZERO duplicated spec tables or bundle file texts!)
    nodes_payload = {}
    for eid, entry in entries.items():
        clean_data = {
            k: v for k, v in entry['data'].items()
            if not k.startswith('_')
            and k not in ('groups', 'items')
            and not (entry['type'] == 'model' and k == 'billing')
        }
        if entry['type'] == 'plan' and clean_data.get('bundle'):
            b = dict(clean_data['bundle'])
            b['files'] = [{k: v for k, v in f.items() if k != 'text'} for f in b.get('files', [])]
            b['filesUrl'] = f"/packages/{clean_data['pid']}.bundle.json"
            clean_data['bundle'] = b
        nodes_payload[eid] = {
            'id': entry['id'],
            'type': entry['type'],
            'slug': entry['slug'],
            'title': entry['title'],
            'titleZh': entry.get('titleZh', ''),
            'shortTitle': entry['shortTitle'],
            'aliases': entry['aliases'],
            'summary': entry['summary'],
            'summarySegments': entry['summarySegments'],
            'category': entry['category'],
            'categoryTags': entry['categoryTags'],
            'breadcrumb': entry['breadcrumb'],
            'order': entry['order'],
            'icon': entry['icon'],
            'hasOwnIcon': bool(entry.get('hasOwnIcon', False)),
            'colorToken': entry['colorToken'],
            'badge': entry['badge'],
            'kicker': entry['kicker'],
            'status': entry['status'],
            'sources': entry['sources'],
            'infobox': entry['infobox'],
            'plugins': entry['plugins'],
            'planIds': entry['planIds'],
            'planCount': entry['planCount'],
            'hasPlan': entry['hasPlan'],
            'data': clean_data,
            'meta': entry['meta'],
        }

    verified_entries = [e for e in entries.values() if e['status'] == 'verified']
    counts = {}
    for e in verified_entries:
        counts[e['type']] = counts.get(e['type'], 0) + 1

    # Separate VitePress config nav/sidebar from browser graph.json so sidebar isn't duplicated in client bundle
    vp_config_data = {
        'nav': taxonomy.nav,
        'sidebar': taxonomy.build_sidebar(entries),
    }
    (out_dir / 'vp_nav.json').write_text(
        json.dumps(vp_config_data, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    # Emit lazy full-text search index to public/search-index.json (zero impact on initial JS bundle!)
    search_index = {}
    for eid, entry in entries.items():
        if entry['status'] == 'draft':
            continue
        txt = _plain_search_text(entry)
        if txt:
            search_index[eid] = txt
    search_json = json.dumps(search_index, ensure_ascii=False, separators=(',', ':'))
    search_hash = hashlib.sha256(search_json.encode('utf-8')).hexdigest()[:10]
    (out_dir / 'public' / 'search-index.json').write_text(search_json, encoding='utf-8')

    graph_payload = {
        'version': 2,
        'stats': {
            'icons': len(bundle['icons']),
            'symbols': graph['symbolCount'],
            'counts': counts,
        },
        'searchIndexUrl': f'/search-index.json?v={search_hash}',
        'taxonomy': taxonomy.to_payload(entries),
        'navboxes': taxonomy.build_navboxes(entries),
        'redirects': bundle['redirects'],
        'scenario': bundle['scenario'],
        'home': bundle.get('home') or {},
        'router': bundle['router'],
        'history': history,
        'icons': sorted(bundle['icons'].keys()),
        'iconFiles': {k: f'/icons/{k}{p.suffix.lower()}' for k, p in sorted(bundle['icons'].items())},
        'nodes': nodes_payload,
        'outlinks': graph['outlinks'],
        'backlinks': graph['backlinks'],
    }
    graph_path = out_dir / 'graph.json'
    graph_path.write_text(
        json.dumps(graph_payload, ensure_ascii=False, separators=(',', ':')),
        encoding='utf-8',
    )

    annotated = graph['annotatedMarkdown']
    sym_table = graph['symbolTable']
    sym_regex = graph['regex']

    def link_md(md: str, self_id: str) -> str:
        linked, _ = annotate_markdown(md, sym_table, sym_regex, self_id, entries)
        return linked

    # 4. Emit thin Markdown pages (zero business logic, zero shadow model pages)
    _write_md(out_dir, 'index.md', '''---
layout: page
title: 推理优化知识库
---

<PortalHome />
''')

    _write_md(out_dir, 'graph/index.md', '''---
layout: page
title: 交互知识图谱
---

<GraphExplorer />
''')

    # Hardware index & pages
    _write_md(out_dir, 'hardware/index.md', '''---
title: GPU 机型目录
---

# GPU 机型目录

<CategoryAtlas root="hardware" />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'hardware'), key=taxonomy.sort_key):
        hid = e['data']['hid']
        spec_sections = []
        for grp in e['data']['groups']:
            rows = '\n'.join(f"| {k} | {v} |" for k, v in grp['items'])
            spec_sections.append(f"## {grp['title']}\n\n| 指标 | 参数 |\n| :--- | ---: |\n{rows}")
        body = link_md('\n\n'.join(spec_sections), e['id'])
        plans_sec = f'\n## 最佳实践\n\n<RelatedPlans id="{e["id"]}" />\n' if e['hasPlan'] else ''
        _write_md(out_dir, f'hardware/{hid}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<EntryInfobox id="{e['id']}" />

{body}
{plans_sec}
<EntryRelations id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryReferences id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<EntryNavbox id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Models index & canonical pages
    _write_md(out_dir, 'models/index.md', '''---
title: 模型目录
---

# 模型目录

<CategoryAtlas root="model" />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'model'), key=taxonomy.sort_key):
        rel_dir = e['slug'].strip('/')
        spec_sections = []
        for grp in e['data'].get('groups', []):
            rows = '\n'.join(f"| {k} | {v} |" for k, v in grp['items'])
            spec_sections.append(f"## {grp['title']}\n\n| 项目 | 说明 |\n| :--- | :--- |\n{rows}")
        if e['data'].get('revisions'):
            rev_rows = '\n'.join(
                f"| `{r['id']}` | {r['name']} | {r['precision']} | {r['note']} |"
                for r in e['data']['revisions']
            )
            spec_sections.append(f"## 权重修订版本\n\n| 修订 | 标识 | 精度 | 说明 |\n| :--- | :--- | :--- | :--- |\n{rev_rows}")
        spec_md = (link_md('\n\n'.join(spec_sections), e['id']) + '\n\n') if spec_sections else ''
        pr = e['data']['pricing']
        offpeak_str = '不区分峰谷' if pr.get('offpeak') is None else f"{pr['offpeak']}×（非高峰折算）"
        billing_rows = '\n'.join(f"| {k} | {v} |" for k, v in e['data'].get('billing', []))
        billing_sec = f"\n## 厂商计费规则\n\n| 项目 | 说明 |\n| :--- | :--- |\n{billing_rows}\n" if billing_rows else ''
        plans_sec = f'\n## 最佳实践\n\n<RelatedPlans id="{e["id"]}" />\n' if e['hasPlan'] else ''
        viz_sec = f'\n## 模型架构可视化\n\n<ModelVisualizer id="{e["id"]}" />\n\n' if e['data'].get('architectureViz') else ''
        _write_md(out_dir, f'{rel_dir}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<EntryInfobox id="{e['id']}" />

{spec_md}{viz_sec}## 官方 API 人民币价目

| 计费项 | 单价 / 说明 |
| :--- | :--- |
| 输入单价 | ¥{pr['input']:g} / 百万 token |
| 缓存命中 | ¥{pr['cached']:g} / 百万 token |
| 输出单价 | ¥{pr['output']:g} / 百万 token |
| 峰谷系数 | {offpeak_str} |
| 统计基准日 | {bundle['scenario']['as_of']} |
{billing_sec}{plans_sec}
<EntryRelations id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryReferences id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<EntryNavbox id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Providers index & pages
    _write_md(out_dir, 'providers/index.md', '''---
title: 模型厂商目录
---

# 模型厂商目录

<ProvidersIndex />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'provider'), key=taxonomy.sort_key):
        pid = e['data']['pid']
        _write_md(out_dir, f'providers/{pid}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<EntryInfobox id="{e['id']}" />

## 官方 API 人民币价目表

<RateTable id="{e['id']}" />

## 仓库内自建推荐方案

<RelatedPlans id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryReferences id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Pricing & Scenario
    _write_md(out_dir, 'pricing/index.md', '''---
title: 价格与官方 API 价目表
---

# 价格与官方 API 价目表

<PricingIndex />
''')
    _write_md(out_dir, 'pricing/scenario/index.md', '''---
title: 计费与销售假设
---

# 计费与销售假设

<ScenarioDetail />
''')

    # Plans index & 4 pages
    _write_md(out_dir, 'plans/index.md', '''---
title: 最佳实践
---

# 最佳实践

<PlansIndex />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'plan'), key=taxonomy.sort_key):
        pid = e['data']['pid']
        raw_prose = annotated.get(e['id'], '').strip()
        # Leading 1-sentence summary is already rendered under the plan H1; keep the actionable sections cleanly for the recipe tab
        sec_idx = raw_prose.find('## ')
        prose = raw_prose[sec_idx:] if sec_idx > 0 else raw_prose
        _write_md(out_dir, f'plans/{pid}/index.md', f'''---
title: {_yaml_str(e['title'])}
aside: false
---

<PlanWorkbench id="{e['id']}">

{prose}

</PlanWorkbench>
''')

    # Standards: Datasets & Protocols
    _write_md(out_dir, 'datasets/index.md', '''---
title: 评测数据集
---

# 评测数据集

<SimpleIndex type="dataset" />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'dataset'), key=taxonomy.sort_key):
        uid = e['data']['uid']
        rows = link_md('\n'.join(f"| {k} | {v} |" for k, v in e['data']['items']), e['id'])
        _write_md(out_dir, f'datasets/{uid}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<EntryInfobox id="{e['id']}" />

## 数据集规格

| 项目 | 说明 |
| :--- | :--- |
{rows}

## 使用该数据集的方案

<RelatedPlans id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryReferences id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    _write_md(out_dir, 'protocols/index.md', '''---
title: 测试方法
---

# 测试方法

<SimpleIndex type="protocol" />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'protocol'), key=taxonomy.sort_key):
        uid = e['data']['uid']
        rows = link_md('\n'.join(f"| {k} | {v} |" for k, v in e['data']['items']), e['id'])
        _write_md(out_dir, f'protocols/{uid}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<EntryInfobox id="{e['id']}" />

## 口径与验收规则

| 项目 | 说明 |
| :--- | :--- |
{rows}

## 使用该方法的方案

<RelatedPlans id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryReferences id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Harnesses (AgentX versions)
    _write_md(out_dir, 'harnesses/index.md', '''---
title: 评测工具与版本
---

# 评测工具与版本

<SimpleIndex type="harness" />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'harness'), key=taxonomy.sort_key):
        uid = e['data']['uid']
        rows = link_md('\n'.join(f"| {k} | {v} |" for k, v in e['data']['items']), e['id'])
        _write_md(out_dir, f'harnesses/{uid}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<EntryInfobox id="{e['id']}" />

## 版本与口径规格

| 项目 | 说明 |
| :--- | :--- |
{rows}

## 使用该版本的方案

<RelatedPlans id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryReferences id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Router interactive benchmark page
    _write_md(out_dir, 'router/index.md', '''---
title: 路由与 PD 分离实测看板
---

# 路由与 PD 分离实测看板

<RouterBench />
''')

    # Concepts index & 27 categorized pages
    _write_md(out_dir, 'concepts/index.md', '''---
title: 核心概念词典
---

# 核心概念词典

<CategoryAtlas root="concept" />
''')
    for e in sorted((x for x in verified_entries if x['type'] == 'concept'), key=taxonomy.sort_key):
        slug = e['data']['slug']
        prose = annotated.get(e['id'], '')
        page_title = f"{e['title']} · {e['titleZh']}" if e.get('titleZh') else e['title']
        _write_md(out_dir, f'concepts/{slug}/index.md', f'''---
title: {_yaml_str(page_title)}
---

<EntryInfobox id="{e['id']}" />

{prose}

<EntryRelations id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<EntryNavbox id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Docs index (data/docs/{kernel,engine,router,runtime,benchmark}) & detail pages
    _write_md(out_dir, 'wiki/index.md', '''---
title: 专题指南
---

# 专题指南

<WikiGuidesIndex />
''')
    for e in sorted((x for x in entries.values() if x['type'] == 'doc' and x['status'] in ('verified', 'archived')), key=taxonomy.sort_key):
        rel_dir = e['slug'].strip('/')
        prose = annotated.get(e['id'], '')
        _write_md(out_dir, f'{rel_dir}/index.md', f'''---
title: {_yaml_str(e['title'])}
---

<ArticleHeader id="{e['id']}" />

{prose}

<EntryRelations id="{e['id']}" />

<EntryBacklinks id="{e['id']}" />

<EntryCategories id="{e['id']}" />

<EntryNavbox id="{e['id']}" />

<GitHistory id="{e['id']}" collapsed />
''')

    # Auto-generated Category Hub Pages (Every category & subcategory is itself a browsable/searchable Wiki page!)
    _write_md(out_dir, 'categories/index.md', '''---
title: 全站分类树索引
---

# 全站分类树索引

<CategoryTreeIndex />
''')
    for cid, cnode in taxonomy.nodes.items():
        _write_md(out_dir, f'categories/{cid}/index.md', f'''---
title: {_yaml_str('分类：' + cnode['label'])}
---

<CategoryPage id="{cid}" />
''')

    return graph_payload
