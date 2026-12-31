"""Unit & integration tests for the TTFT.WIKI Knowledge Graph Compiler."""
from pathlib import Path
import json
import re
import tempfile
import unittest

from compiler.bundles import parse_manifest, read_bundle
from compiler.cli import run_compile
from compiler.loader import parse_semantic_relations
from compiler.markdown import annotate_markdown, convert_mkdocs_admonitions
from compiler.oss_export import audit_open_source
from compiler.taxonomy import Taxonomy
from compiler.validator import validate

WEB_ROOT = Path(__file__).resolve().parent.parent
ROOT = WEB_ROOT.parent


class CompilerIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'generated'
        cls.result = run_compile(ROOT, out_dir=cls.out, check_only=False)
        cls.payload = cls.result['payload']
        cls.nodes = cls.payload['nodes']

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_schema_invariants_and_open_weights_scope(self):
        icons = [p for p in (self.out / 'public' / 'icons').iterdir() if p.suffix in ('.png', '.svg')]
        self.assertGreaterEqual(len(icons), 50)

        counts = self.payload['stats']['counts']
        self.assertGreaterEqual(counts['model'], 9)
        self.assertGreaterEqual(counts['provider'], 5)
        self.assertGreaterEqual(counts['hardware'], 9)
        self.assertGreaterEqual(counts['concept'], 90)
        self.assertGreaterEqual(counts['plan'], 2)
        self.assertGreaterEqual(counts['dataset'], 1)
        self.assertGreaterEqual(counts['protocol'], 1)
        self.assertGreaterEqual(counts['harness'], 1)
        self.assertNotIn('run', counts)
        self.assertEqual(self.result['warnings'], [])

        # Emitted model directories match verified model count
        model_dirs = [p.name for p in (self.out / 'models').iterdir() if p.is_dir()]
        self.assertEqual(len(model_dirs), counts['model'])

        # Taxonomy model/* branches contain strictly model entries (never mixed with provider entries)
        tax_nodes = self.payload['taxonomy']['nodes']
        model_branch_entries = [eid for cid in tax_nodes['model']['children'] for eid in tax_nodes[cid]['entries']]
        self.assertEqual(len(model_branch_entries), counts['model'])
        self.assertTrue(all(eid.startswith('model:') for eid in model_branch_entries))

    def test_vp_nav_synced_with_taxonomy_yaml(self):
        tax = Taxonomy.load(ROOT)
        vp_nav = json.loads((self.out / 'vp_nav.json').read_text(encoding='utf-8'))
        self.assertEqual(vp_nav['nav'], tax.nav)
        self.assertLessEqual(len(vp_nav['nav']), 6)

    def test_plan_invariants_and_embedded_metrics(self):
        plans = [n for n in self.nodes.values() if n['type'] == 'plan' and n['status'] == 'verified']
        for p in plans:
            self.assertEqual(p['data']['code'], p['data']['pid'])
            self.assertRegex(p['data']['pid'], r'^[a-z0-9][a-z0-9_-]*$')
            self.assertTrue(p['title'])
            runs = p['data']['runs']
            self.assertGreaterEqual(len(runs), 1)
            for m in runs:
                self.assertIn(m['datasetId'], self.nodes)
                self.assertIn(m['protocolId'], self.nodes)
                if m.get('harnessId'):
                    self.assertIn(m['harnessId'], self.nodes)
                self.assertGreater(m['output_tps'], 0)
                self.assertGreater(m['tpsPerGpu'], 0)
                self.assertGreater(m['userSpeedTps'], 0)
                self.assertGreater(m['concurrency'], 0)
                self.assertFalse(m.get('demo', False))

        h200_oss = self.nodes['plan:261201_oss_dsr1_h200x8_sglang']
        self.assertEqual(len(h200_oss['data']['runs']), 2)
        b200_oss = self.nodes['plan:261201_oss_dsr1_b200x8_dynamo']
        self.assertAlmostEqual(b200_oss['data']['runs'][0]['tpsPerGpu'], 7343.0, places=0)

    def test_home_config_and_structured_table_metrics(self):
        home = self.payload['home']
        self.assertGreaterEqual(len(home['featured']), 1)
        self.assertGreaterEqual(len(home['navRows']), 1)
        for fc in home['featured']:
            self.assertIn(fc['entryId'], self.nodes)

        b300_m = self.nodes['hardware:b300']['data']['tableMetrics']
        self.assertEqual(b300_m['vramGiB'], 268.0)
        self.assertAlmostEqual(b300_m['bandwidthTBs'], 6.96, places=2)
        self.assertGreater(b300_m['fp4Tflops'], 7000)
        self.assertTrue(b300_m['hasNvlink'])

        rtx4090_m = self.nodes['hardware:rtx4090']['data']['tableMetrics']
        self.assertAlmostEqual(rtx4090_m['bandwidthTBs'], 1.01, places=2)
        self.assertFalse(rtx4090_m['hasNvlink'])

        ds_m = self.nodes['model:deepseek/deepseek-v4-1-flash']['data']['tableMetrics']
        self.assertEqual(ds_m['totalParamsB'], 552)
        self.assertEqual(ds_m['activeParamsB'], 16)
        self.assertEqual(ds_m['contextK'], 1024)
        self.assertTrue(ds_m['has3dViz'])

        r1 = self.nodes['model:deepseek/deepseek-r1']
        self.assertEqual(r1['data']['architectureViz']['totalLayers'], 61)
        self.assertEqual(r1['data']['tableMetrics']['totalParamsB'], 671)
        self.assertEqual(r1['data']['tableMetrics']['activeParamsB'], 37)
        self.assertTrue(r1['data']['tableMetrics']['has3dViz'])

        b200_m = self.nodes['hardware:b200']['data']['tableMetrics']
        self.assertEqual(b200_m['vramGiB'], 180.0)
        self.assertEqual(b200_m['fp4Tflops'], 9000.0)
        self.assertTrue(b200_m['hasNvlink'])
        self.assertEqual(self.nodes['hardware:h200']['data']['tableMetrics']['vramGiB'], 141.0)
        self.assertEqual(self.nodes['hardware:h100']['data']['tableMetrics']['vramGiB'], 80.0)

        # Full-screen Graph Explorer & lazy full-text search index emitted
        self.assertTrue((self.out / 'graph/index.md').is_file())
        self.assertIn('<GraphExplorer />', (self.out / 'graph/index.md').read_text(encoding='utf-8'))
        search_idx = json.loads((self.out / 'public/search-index.json').read_text(encoding='utf-8'))
        self.assertIn('concept:mla', search_idx)
        self.assertIn('Matrix Absorption', search_idx['concept:mla'])
        self.assertIn('hardware:b300', search_idx)
        self.assertIn('SM103', search_idx['hardware:b300'])

        # Every concept has its own dedicated SVG/PNG icon
        fallback_concepts = [
            eid for eid, n in self.nodes.items()
            if n['type'] == 'concept' and not n.get('hasOwnIcon')
        ]
        self.assertEqual(fallback_concepts, [], f'Concepts missing dedicated icons: {fallback_concepts}')

    def test_concepts_multilevel_taxonomy_cross_categories_and_navboxes(self):
        tax = self.payload['taxonomy']['nodes']
        concept_domains = tax['concept']['children']
        self.assertGreaterEqual(len(concept_domains), 4)
        leaf_subcats = [sc for dom in concept_domains for sc in tax[dom]['children']]
        self.assertGreaterEqual(len(leaf_subcats), 10)
        total = sum(len(tax[dom]['allEntries']) for dom in concept_domains)
        self.assertEqual(total, self.payload['stats']['counts']['concept'])

        eval_cat = tax['concept/cache-perf/eval-metrics']
        self.assertIn('concept:dataset', eval_cat['entries'])
        self.assertIn('dataset:inferencex-8k1k', eval_cat['crossEntries'])
        self.assertIn('protocol:inferencex-50tps', eval_cat['crossEntries'])
        self.assertIn('harness:inferencex', eval_cat['crossEntries'])

        self.assertTrue((self.out / 'categories/index.md').is_file())
        self.assertTrue((self.out / 'wiki/index.md').is_file())
        self.assertTrue((self.out / 'categories/concept/cache-perf/eval-metrics/index.md').is_file())
        for domain_key in ('hardware', 'model', 'concept', 'plan'):
            self.assertIn(domain_key, self.payload['navboxes'])
            self.assertTrue(self.payload['navboxes'][domain_key]['rows'])

        pd_md = (self.out / 'concepts/pd/index.md').read_text(encoding='utf-8')
        self.assertIn('<EntryRelations id="concept:pd" />', pd_md)
        self.assertIn('<EntryNavbox id="concept:pd" />', pd_md)

    def test_semantic_relations_compiled_bidirectionally(self):
        outlinks = self.payload['outlinks']
        backlinks = self.payload['backlinks']

        pd_outs = {(e['kind'], e['to']) for e in outlinks['concept:pd']}
        self.assertIn(('requires', 'concept:rdma'), pd_outs)
        self.assertIn(('synergizes_with', 'concept:mooncake'), pd_outs)
        self.assertIn(('alternative_to', 'concept:chunked-prefill'), pd_outs)

        bw_ins = {(e['kind'], e['from']) for e in backlinks['concept:blackwell']}
        self.assertIn(('requires', 'concept:fp4'), bw_ins)
        rdma_ins = {(e['kind'], e['from']) for e in backlinks['concept:rdma']}
        self.assertIn(('requires', 'concept:pd'), rdma_ins)

        fp4_outs = {(e['kind'], e['to']) for e in outlinks['concept:fp4']}
        self.assertIn(('synergizes_with', 'hardware:b300'), fp4_outs)
        b300_outs = {(e['kind'], e['to']) for e in outlinks['hardware:b300']}
        self.assertIn(('requires', 'concept:blackwell'), b300_outs)

        # Every verified concept participates in the semantic knowledge graph (zero isolated concepts!)
        sem_kinds = {'synergizes_with', 'requires', 'alternative_to'}
        isolated = [
            eid for eid, n in self.nodes.items()
            if n['type'] == 'concept'
            and not any(e['kind'] in sem_kinds for e in outlinks[eid])
            and not any(e['kind'] in sem_kinds for e in backlinks[eid])
        ]
        self.assertEqual(isolated, [], f'Isolated concepts without semantic edges: {isolated}')

    def test_infobox_labels_autolinked_and_model_visualizer_emitted(self):
        ds = self.nodes['model:deepseek/deepseek-v4-1-flash']
        self.assertIn('architectureViz', ds['data'])
        label_links = {
            seg['id']
            for grp in ds['infobox']
            for row in grp['rows']
            for seg in row.get('labelSegments', [])
            if seg['t'] == 'link'
        }
        self.assertIn('concept:precision-quantization', label_links)
        self.assertIn('concept:context-window', label_links)

        b300 = self.nodes['hardware:b300']
        hw_label_links = {
            seg['id']
            for grp in b300['infobox']
            for row in grp['rows']
            for seg in row.get('labelSegments', [])
            if seg['t'] == 'link'
        }
        self.assertIn('concept:gpu-architecture', hw_label_links)

        for eid, node in self.nodes.items():
            if node['type'] == 'model' and node['data'].get('architectureViz'):
                rel = node['slug'].strip('/')
                md = (self.out / f'{rel}/index.md').read_text(encoding='utf-8')
                self.assertIn(f'<ModelVisualizer id="{eid}" />', md)
                self.assertIn(f'<EntryNavbox id="{eid}" />', md)

        pq_md = (self.out / 'concepts/precision-quantization/index.md').read_text(encoding='utf-8')
        for target_id in ('concept:bf16-fp16', 'concept:fp8', 'concept:fp4', 'concept:int8-int4', 'concept:smoothquant', 'concept:awq', 'concept:gptq'):
            self.assertIn(f'<EntryLink id="{target_id}">', pq_md)

    def test_hardware_spec_tables_autolinked(self):
        b300_md = (self.out / 'hardware/b300/index.md').read_text(encoding='utf-8')
        for target_id in ('concept:blackwell', 'concept:hbm', 'concept:nvlink', 'concept:collective-ops'):
            self.assertIn(f'<EntryLink id="{target_id}">', b300_md)

    def test_graph_bidirectional_integrity_and_no_raw_markdown(self):
        for eid, node in self.nodes.items():
            self.assertNotIn('bodyMarkdown', node)
            self.assertNotIn('markdown', node)
            self.assertTrue(node['title'])
            self.assertTrue(node['summary'])
            self.assertIn(node['icon'], self.payload['icons'])

        outlinks = self.payload['outlinks']
        backlinks = self.payload['backlinks']
        for src, edges in outlinks.items():
            for e in edges:
                tgt = e['to']
                self.assertIn(tgt, self.nodes)
                matching = [
                    b for b in backlinks[tgt]
                    if b['from'] == src and b['kind'] == e['kind'] and b['source'] == e['source']
                ]
                self.assertTrue(matching, f'Missing backlink for {src} -> {tgt} ({e["kind"]})')

    def test_admonition_and_mermaid_and_autolink_safety(self):
        converted = convert_mkdocs_admonitions('!!! note "提示"\n    正文内容\n')
        self.assertIn('::: info', converted)
        self.assertNotIn('!!! note', converted)

        for md_file in self.out.rglob('*.md'):
            txt = md_file.read_text(encoding='utf-8')
            for m in re.finditer(r'```mermaid\n([\s\S]*?)```', txt):
                self.assertNotIn('<EntryLink', m.group(1))
            for m in re.finditer(r'<(?:EntryLink|EntryRelations|EntryNavbox) id="([^"]+)"', txt):
                self.assertIn(m.group(1), self.nodes, f'Broken component ref in {md_file}: {m.group(1)}')

    def test_autolink_precision_and_no_noisy_false_positives(self):
        ds_md = (self.out / 'models/deepseek-v4-1-flash/index.md').read_text(encoding='utf-8')
        self.assertIn('<EntryLink id="concept:attention-mechanism">注意力头</EntryLink>', ds_md)
        self.assertIn('<EntryLink id="concept:gqa-mqa">KV 头</EntryLink>', ds_md)
        self.assertIn('<EntryLink id="concept:moe">路由专家</EntryLink>', ds_md)
        self.assertIn('<EntryLink id="concept:moe">共享专家</EntryLink>', ds_md)
        self.assertNotIn('<EntryLink id="concept:inference-router">路由</EntryLink>', ds_md)
        self.assertNotIn('<EntryLink id="concept:kv-quantization">KV 压缩</EntryLink>', ds_md)

        b300_md = (self.out / 'hardware/b300/index.md').read_text(encoding='utf-8')
        self.assertIn('<EntryLink id="concept:hbm">单卡显存带宽</EntryLink>', b300_md)
        self.assertIn('<EntryLink id="concept:hbm">显存 Triad</EntryLink>', b300_md)
        self.assertIn('<EntryLink id="concept:h2d">D2H</EntryLink>', b300_md)

        sglang_md = (self.out / 'concepts/sglang/index.md').read_text(encoding='utf-8')
        self.assertIn('<EntryLink id="concept:kernel-libraries">DeepGEMM</EntryLink>', sglang_md)
        self.assertIn('<EntryLink id="concept:kernel-libraries">FlashInfer</EntryLink>', sglang_md)
        self.assertNotIn('<EntryLink id="concept:kernel-patch">DeepGEMM</EntryLink>', sglang_md)

        router_md = (self.out / 'concepts/inference-router/index.md').read_text(encoding='utf-8')
        self.assertIn('<EntryLink id="concept:sgl-router">SMG</EntryLink>', router_md)
        self.assertNotIn('<EntryLink id="concept:sglang">SMG</EntryLink>', router_md)

        mc_md = (self.out / 'concepts/memory-coalescing/index.md').read_text(encoding='utf-8')
        self.assertNotIn('向<EntryLink id="concept:precision-quantization">量化</EntryLink>', mc_md)

        from compiler.graph import build_symbol_table
        sym, rx, _ = build_symbol_table({
            'concept:pd': {'id': 'concept:pd', 'type': 'concept', 'status': 'verified', 'title': 'PD 分离', 'aliases': ['PD']},
            'concept:sm-warp': {'id': 'concept:sm-warp', 'type': 'concept', 'status': 'verified', 'title': 'SM 与 Warp', 'aliases': ['SM']},
        })
        out, _ = annotate_markdown('采用 PD 架构与 pd 小写，SM 单元与 sm 小写，以及 pd 分离。', sym, rx, 'doc:x', {
            'concept:pd': {'type': 'concept'}, 'concept:sm-warp': {'type': 'concept'},
        })
        self.assertIn('采用 <EntryLink id="concept:pd">PD</EntryLink> 架构与 pd 小写', out)
        self.assertIn('<EntryLink id="concept:sm-warp">SM</EntryLink> 单元与 sm 小写', out)
        self.assertIn('<EntryLink id="concept:pd">pd 分离</EntryLink>', out)

    def test_concepts_english_first_bilingual_i18n_and_authoritative_sources(self):
        search_idx = json.loads((self.out / 'public/search-index.json').read_text(encoding='utf-8'))
        cb = self.nodes['concept:continuous-batching']
        self.assertEqual(cb['title'], 'Continuous Batching')
        self.assertEqual(cb['titleZh'], '连续批处理')
        self.assertEqual(cb['shortTitle'], 'Cont. Batching')
        self.assertIn('连续批处理', search_idx['concept:continuous-batching'])
        cb_rows = {r['label']: r['value'] for g in cb['infobox'] for r in g['rows']}
        self.assertEqual(cb_rows.get('中文译名'), '连续批处理')

        cuda = self.nodes['concept:cuda-programming']
        self.assertEqual(cuda['title'], 'CUDA')
        self.assertEqual(cuda['titleZh'], '')

        for eid, node in self.nodes.items():
            if node['type'] != 'concept':
                continue
            self.assertFalse(re.search(r'[\u4e00-\u9fff]', node['title']), f'Non-English concept H1: {eid} -> {node["title"]}')
            self.assertNotIn('$', node['summary'], f'Raw LaTeX $ in plain summary: {eid}')
            rel_slug = node['data']['slug']
            emitted = (self.out / f'concepts/{rel_slug}/index.md').read_text(encoding='utf-8')
            self.assertRegex(emitted, r'https://', f'Concept missing authoritative external reference: {eid}')


class OpenSourceHygieneTest(unittest.TestCase):
    def test_repository_passes_strict_oss_audit(self):
        report = audit_open_source(ROOT)
        self.assertTrue(report['clean'], f'Unexpected privacy/internal findings: {report["findings"][:5]}')

    def test_oss_audit_detects_private_ip_internal_host_and_demo_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            (troot / 'data').mkdir()
            (troot / 'data/leak.md').write_text(
                'host=api.foo.internal\nip=10.20.30.40\n{"demo": true}\n',
                encoding='utf-8',
            )
            report = audit_open_source(troot)
            self.assertFalse(report['clean'])
            self.assertEqual(set(report['byRule'].keys()), {'private_host', 'private_ip', 'demo_plan'})


class SemanticRelationUnitTest(unittest.TestCase):
    def test_parses_shorthand_and_noted_relations(self):
        rels = parse_semantic_relations({
            'synergies': ['rdma', {'id': 'hardware:b300', 'note': '原生 FP4 算力'}],
            'requires': ['blackwell'],
            'alternatives': ['fp8'],
        }, 'test.md')
        self.assertEqual(rels, [
            {'kind': 'synergizes_with', 'target': 'concept:rdma', 'source': 'explicit'},
            {'kind': 'synergizes_with', 'target': 'hardware:b300', 'source': 'explicit', 'role': '原生 FP4 算力'},
            {'kind': 'requires', 'target': 'concept:blackwell', 'source': 'explicit'},
            {'kind': 'alternative_to', 'target': 'concept:fp8', 'source': 'explicit'},
        ])


    def test_validator_rejects_self_and_broken_relations(self):
        tax = Taxonomy({
            'nav': [],
            'roots': {
                'concept': {'label': '概念', 'route': '/concepts/', 'icon': 'concepts'},
            },
        })
        base_entry = {
            'id': 'concept:a',
            'type': 'concept',
            'slug': '/concepts/a/',
            'category': ['concept'],
            'categories': [],
            'icon': 'concepts',
            'data': {},
        }
        with self.assertRaises(ValueError):
            validate({
                'entries': {'concept:a': {**base_entry, 'relations': [{'kind': 'requires', 'target': 'concept:a', 'source': 'explicit'}]}},
                'icons': {'concepts': Path('concepts.png')},
            }, tax)
        with self.assertRaises(ValueError):
            validate({
                'entries': {'concept:a': {**base_entry, 'relations': [{'kind': 'synergizes_with', 'target': 'concept:missing', 'source': 'explicit'}]}},
                'icons': {'concepts': Path('concepts.png')},
            }, tax)


class MarkdownUnitTest(unittest.TestCase):
    def test_admonition_conversion(self):
        src = '!!! warning "注意"\n    第一行\n\n    第二行\n\n正文\n'
        out = convert_mkdocs_admonitions(src)
        self.assertIn('::: warning 注意\n第一行\n\n第二行\n:::', out)

    def test_autolink_skips_code_headings_and_math(self):
        entries = {
            'concept:pd': {'type': 'concept'},
            'hardware:b300': {'type': 'hardware'},
        }
        sym = {'pd 分离': 'concept:pd', 'b300': 'hardware:b300'}
        rx = re.compile(r'(?<![A-Za-z0-9_-])(?:pd[-\s]+分离|b300)(?![A-Za-z0-9_-]|\.\d)', re.I)
        md = (
            '## PD 分离标题\n\n'
            '正文提及 PD 分离 与 `PD 分离` 以及 $B300 + 1$ 和 B300 268 GiB。\n\n'
            '```python\n# PD 分离 on B300\n```\n'
        )
        out, counts = annotate_markdown(md, sym, rx, 'doc:test', entries)
        self.assertIn('## PD 分离标题', out)
        self.assertIn('正文提及 <EntryLink id="concept:pd">PD 分离</EntryLink> 与 `PD 分离`', out)
        self.assertIn('$B300 + 1$', out)
        self.assertIn('B300 268 GiB', out)
        self.assertNotIn('<EntryLink id="hardware:b300">', out)
        self.assertIn('# PD 分离 on B300', out)
        self.assertEqual(counts['concept:pd'], 1)


class BundleSecurityTest(unittest.TestCase):
    def test_rejects_embedded_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'pkg'
            d.mkdir()
            manifest = {
                'title': 'Test',
                'runtime': {'kind': 'docker', 'origin': 'official', 'image': 'img:1', 'digest': None, 'inputs': ['HOST_IP']},
                'images': ['img:1'],
                'requires': ['GPU'],
                'steps': ['run'],
                'files': [{'name': 'run.sh', 'label': 'script'}],
                'components': [{'id': 'srv', 'name': 'srv', 'role': 'serve', 'depends_on': [], 'file': 'run.sh', 'scale': '1'}],
                'patches': [],
            }
            (d / 'bundle.json').write_text(json.dumps(manifest), encoding='utf-8')
            (d / 'run.sh').write_text('export HOST_IP=${HOST_IP}\napi_key=sk-1234567890abcdef123456\n', encoding='utf-8')
            with self.assertRaises(ValueError):
                read_bundle(d)

    def test_rejects_cyclic_components(self):
        manifest = {
            'title': 'Cycle',
            'runtime': {'kind': 'docker', 'origin': 'official', 'image': 'img:1', 'digest': None, 'inputs': []},
            'images': ['img:1'],
            'requires': ['GPU'],
            'steps': ['run'],
            'files': [{'name': 'a.sh', 'label': 'a'}],
            'components': [
                {'id': 'a', 'name': 'a', 'role': 'r', 'depends_on': ['b'], 'file': 'a.sh', 'scale': '1'},
                {'id': 'b', 'name': 'b', 'role': 'r', 'depends_on': ['a'], 'file': 'a.sh', 'scale': '1'},
            ],
            'patches': [],
        }
        with self.assertRaises(ValueError):
            parse_manifest(json.dumps(manifest), 'bundle.json')


if __name__ == '__main__':
    unittest.main()
