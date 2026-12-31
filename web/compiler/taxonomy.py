"""Recursive Multi-Level Category Tree + Cross-Category DAG Support."""
from pathlib import Path
from compiler.yaml_util import load_yaml_unique


class Taxonomy:
    def __init__(self, raw: dict):
        if not isinstance(raw, dict) or 'nav' not in raw or 'roots' not in raw:
            raise ValueError('taxonomy.yaml: expected top-level keys "nav" and "roots"')
        self.nav = raw['nav']
        self.roots = raw['roots']
        self.nodes: dict[str, dict] = {}
        self.root_order: list[str] = []

        def walk(node_key: str, cfg: dict, parent_path: list[str], root_cfg: dict, fallback_order: int):
            path = [*parent_path, node_key]
            full_id = '/'.join(path)
            depth = len(path)
            default_route = cfg.get('route') or (
                root_cfg['route'] if depth == 1 else f'/categories/{full_id}/'
            )
            node = {
                'id': full_id,
                'key': node_key,
                'parent': '/'.join(parent_path) if parent_path else None,
                'root': path[0],
                'path': path,
                'depth': depth,
                'label': cfg['label'],
                'title': cfg.get('title', cfg['label']),
                'route': default_route,
                'categoryRoute': f'/categories/{full_id}/',
                'icon': cfg.get('icon', root_cfg.get('icon', node_key)),
                'color': cfg.get('color', root_cfg.get('color', '')),
                'layout': cfg.get('layout', 'list'),
                'desc': cfg.get('desc', ''),
                'region': cfg.get('region'),
                'sourcePath': cfg.get('path'),
                'order': cfg.get('order', fallback_order),
                'children': [],
            }
            self.nodes[full_id] = node

            children = cfg.get('children') or {}
            ordered_children = sorted(
                children.items(),
                key=lambda kv: (kv[1].get('order', 999), kv[0]),
            )
            for idx, (child_key, child_cfg) in enumerate(ordered_children, 1):
                child_id = f'{full_id}/{child_key}'
                node['children'].append(child_id)
                walk(child_key, child_cfg, path, root_cfg, idx)

        for r_idx, (root_id, rcfg) in enumerate(self.roots.items(), 1):
            self.root_order.append(root_id)
            walk(root_id, rcfg, [], rcfg, r_idx)

    @classmethod
    def load(cls, root: Path) -> 'Taxonomy':
        path = root / 'data' / 'taxonomy.yaml'
        if not path.is_file():
            raise ValueError(f'Missing taxonomy config: {path}')
        raw = load_yaml_unique(path.read_text(encoding='utf-8'), str(path))
        return cls(raw)

    def validate_category(self, category: list[str], source_label: str):
        if not category or not isinstance(category, list):
            raise ValueError(f'{source_label}: missing category path')
        key = '/'.join(category)
        if key not in self.nodes:
            raise ValueError(f'{source_label}: unknown category "{key}" not declared in taxonomy.yaml')
        return self.nodes[key]

    def _order_tuple(self, cat_path: list[str]):
        parts = []
        for depth in range(1, len(cat_path) + 1):
            node = self.nodes.get('/'.join(cat_path[:depth]), {})
            parts.append(node.get('order', 999))
        return tuple(parts)

    def sort_key(self, entry: dict):
        return (self._order_tuple(entry['category']), entry.get('order', 999), entry['title'].lower(), entry['id'])

    def breadcrumb(self, category: list[str]) -> list[dict]:
        crumbs = []
        for depth in range(1, len(category) + 1):
            key = '/'.join(category[:depth])
            node = self.nodes.get(key)
            if node:
                crumbs.append({
                    'id': node['id'],
                    'label': node['label'],
                    'route': node['route'] if depth == 1 else node['categoryRoute'],
                    'icon': node['icon'],
                })
        return crumbs

    def all_entry_categories(self, entry: dict) -> list[str]:
        """Return primary category plus any cross-cutting secondary categories (deduplicated)."""
        cats = ['/'.join(entry['category'])]
        for extra in entry.get('categories', []):
            cid = '/'.join(extra) if isinstance(extra, list) else str(extra)
            if cid in self.nodes and cid not in cats:
                cats.append(cid)
        return cats

    def descendants(self, cat_id: str) -> list[str]:
        """All descendant category IDs including self."""
        out = [cat_id]
        for child_id in self.nodes.get(cat_id, {}).get('children', []):
            out.extend(self.descendants(child_id))
        return out

    def to_payload(self, entries: dict[str, dict]) -> dict:
        direct_by_cat: dict[str, list[str]] = {cid: [] for cid in self.nodes}
        cross_by_cat: dict[str, list[str]] = {cid: [] for cid in self.nodes}

        verified = [e for e in entries.values() if e['status'] == 'verified']
        for e in sorted(verified, key=self.sort_key):
            primary = '/'.join(e['category'])
            if primary in direct_by_cat:
                direct_by_cat[primary].append(e['id'])
            for extra in e.get('categories', []):
                cid = '/'.join(extra) if isinstance(extra, list) else str(extra)
                if cid in cross_by_cat and cid != primary and e['id'] not in cross_by_cat[cid]:
                    cross_by_cat[cid].append(e['id'])

        nodes_out = {}
        for cid, node in self.nodes.items():
            # Roll-up unique entries across self + all descendant subcategories (for branch index / counts)
            desc = self.descendants(cid)
            all_primary = []
            seen = set()
            for d in desc:
                for eid in direct_by_cat.get(d, []):
                    if eid not in seen:
                        seen.add(eid)
                        all_primary.append(eid)
            all_cross = [eid for d in desc for eid in cross_by_cat.get(d, []) if eid not in seen]
            all_cross = list(dict.fromkeys(all_cross))

            nodes_out[cid] = {
                **node,
                'entries': direct_by_cat.get(cid, []),
                'crossEntries': cross_by_cat.get(cid, []),
                'allEntries': all_primary,
                'allCrossEntries': all_cross,
            }
        return {
            'roots': self.root_order,
            'nodes': nodes_out,
        }

    def build_sidebar(self, entries: dict[str, dict]) -> dict:
        # Left sidebar is disabled in MoeSkin layout; keep minimal structure for compatibility
        return {}

    def build_navboxes(self, entries: dict[str, dict]) -> dict:
        verified = [e for e in entries.values() if e['status'] == 'verified']

        def group_rows(root_id: str) -> list[dict]:
            rows = []
            for cid in self.nodes[root_id]['children']:
                cnode = self.nodes[cid]
                desc = set(self.descendants(cid))
                matched = [e for e in verified if '/'.join(e['category']) in desc]
                matched.sort(key=self.sort_key)
                if matched:
                    rows.append({
                        'group': cnode['label'],
                        'groupRoute': cnode['categoryRoute'],
                        'items': [
                            {'id': e['id'], 'href': e['slug'], 'icon': e['icon'], 'label': e.get('shortTitle') or e['title']}
                            for e in matched
                        ],
                    })
            return rows

        providers = [e for e in verified if e['type'] == 'provider']
        providers.sort(key=lambda e: (self.nodes.get(f"model/{e['id'].split(':', 1)[1]}", {}).get('order', 999), e['title']))

        return {
            'hardware': {
                'title': '同类物理机型快速导航',
                'icon': 'hardware',
                'rows': group_rows('hardware'),
            },
            'model': {
                'title': '开源模型与厂商快速导航',
                'icon': 'models',
                'rows': [
                    *group_rows('model'),
                    {
                        'group': '开源团队',
                        'groupRoute': '/providers/',
                        'items': [{'id': p['id'], 'href': p['slug'], 'icon': p['icon'], 'label': p['title']} for p in providers],
                    },
                ],
            },
            'plan': {
                'title': '全站最佳实践快速导航',
                'icon': 'plans',
                'rows': group_rows('plan')[:1],
            },
            'concept': {
                'title': '推理优化词条分类导航',
                'icon': 'concepts',
                'rows': group_rows('concept'),
            },
            'doc': {
                'title': '专题指南与评测复盘导航',
                'icon': 'research',
                'rows': group_rows('doc'),
            },
        }
