"""Publish reviewed, manifest-listed deployment bundles with strict security checks.

No package code is imported or executed. Preserves all v0.1 security guardrails:
credential/payload rejection, DAG dependency verification, patch registration,
and deterministic ZIP + SHA256SUMS packaging.
"""
import ast
import base64
from graphlib import TopologicalSorter
import hashlib
import io
import json
import math
from pathlib import Path
import re
import zipfile

from compiler.yaml_util import import_yaml

MAX_FILE = 256 * 1024
MAX_TOTAL = 1024 * 1024
MAX_FILES = 32
PLAN_ID = r'[a-z0-9][a-z0-9_-]*'
FILENAME = r'(?![^/]*\.\.)[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\.(?:yaml|json|sh|py|patch|txt)'
RESERVED = re.compile(r'(?:con|prn|aux|nul|com\d|lpt\d)\.', re.I)
PAYLOAD = r'(?:messages|request[_-]?json|response[_-]?content|raw[_-]?payload)'
CREDENTIAL = (
    r'(?:[a-z0-9]+[_-])*(?:api[_-]?key|access[_-]?key(?:[_-]?id)?|private[_-]?key|'
    r'access[_-]?token|auth[_-]?token|token|secret(?:[_-]?key)?|authorization|'
    r'password|passwd|kubeconfig|client[_-]?key[_-]?data)'
)
BLOCKED = re.compile(rf'{PAYLOAD}|{CREDENTIAL}', re.I)
LITERAL = re.compile(
    rf'''(?<![\w-]){PAYLOAD}['"]?\s*[:=]|'''
    r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|'
    r'\b(?:sk-(?:proj-)?[a-z0-9_-]{16,}|AKIA[A-Z0-9]{16}|gh[pousr]_\w{20,}|'
    r'glpat-[a-z0-9_-]{12,}|hf_[a-z0-9]{20,}|eyJ[\w-]{10,}\.[\w-]{8,}\.[\w-]+)|'
    r'\b(?:Bearer|Basic)\s+[a-z0-9._~+/-]{6,}|'
    r'://[^\s/@]+@[^\s/]+|[?&](?:X-Amz-Signature|Signature|sig|token|access_token)=',
    re.I,
)
ASSIGN = re.compile(
    rf'''(?<![\w-])(?:{CREDENTIAL}['"]?\s*[:=]\s*|--{CREDENTIAL}(?:=|[ \t]+|['"],\s*))'''
    r'''(?:[fF]?['"])?(?:Bearer\s+|Basic\s+)?([^\s,'";#]+)''',
    re.I,
)
DYNAMIC = re.compile(r'^(?:\$\w+|\$\{[A-Za-z_]\w*\}|\{\w+\}|os\.(?:getenv|environ)|secrets\.token_)')
SHELL_GUARD = re.compile(r'\$\{[A-Za-z_]\w*:(?:\?[^}\n]*|-)\}')
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]')


def _check_text(text: str, path):
    if (
        CONTROL.search(text)
        or LITERAL.search(text)
        or any(not DYNAMIC.match(m[1]) for m in ASSIGN.finditer(SHELL_GUARD.sub('', text)))
    ):
        raise ValueError(f'{path}: unsafe text or possible credentials')


def _inspect(value, path):
    if isinstance(value, dict):
        name = value.get('name')
        if value.get('kind') == 'Secret' or (
            isinstance(name, str) and BLOCKED.fullmatch(name) and 'value' in value
        ):
            raise ValueError(f'{path}: embedded secret or sensitive environment variable')
        for key, item in value.items():
            if not isinstance(key, str) or BLOCKED.fullmatch(key):
                raise ValueError(f'{path}: invalid or sensitive field')
            _check_text(key, path)
            _inspect(item, path)
    elif isinstance(value, list):
        for item in value:
            _inspect(item, path)
    elif isinstance(value, str):
        _check_text(value, path)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f'{path}: non-finite number')
    elif value is not None and not isinstance(value, (int, float, bool)):
        raise ValueError(f'{path}: expected scalar, list or mapping')


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ValueError('duplicate or invalid field')
        result[key] = value
    return result


def _json(text: str, path):
    try:
        item = json.loads(text, object_pairs_hook=_unique)
        _inspect(item, path)
    except (ValueError, RecursionError):
        raise ValueError(f'{path}: invalid JSON or sensitive data') from None
    return item


def _yaml(text: str, path):
    yaml = import_yaml()

    class Loader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                raise ValueError('YAML aliases are not supported')
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            return _unique(self.construct_pairs(node, deep=deep))

    try:
        count = 0
        for doc in yaml.load_all(text, Loader=Loader):
            if not isinstance(doc, (dict, list)):
                raise ValueError('expected YAML mapping or list')
            _inspect(doc, path)
            count += 1
        if not count:
            raise ValueError('empty YAML')
    except (ValueError, TypeError, OverflowError, RecursionError, yaml.YAMLError):
        raise ValueError(f'{path}: invalid YAML or sensitive data') from None


def parse_manifest(text: str, path):
    bundle = _json(text, path)

    def line(value):
        return isinstance(value, str) and value.strip() and value.splitlines() == [value]

    if (
        not isinstance(bundle, dict)
        or bundle.keys() != {'runtime', 'title', 'images', 'requires', 'steps', 'files', 'components', 'patches'}
        or not line(bundle['title'])
    ):
        raise ValueError(f'{path}: invalid package metadata')
    runtime = bundle['runtime']
    if (
        not isinstance(runtime, dict)
        or runtime.keys() != {'kind', 'origin', 'image', 'digest', 'inputs'}
        or runtime['kind'] not in ('kubernetes', 'docker', 'container', 'nerdctl')
        or runtime['origin'] not in ('official', 'custom', 'unknown')
        or not line(runtime['image'])
        or (
            runtime['digest'] is not None
            and (not line(runtime['digest']) or not re.fullmatch(r'sha256:[0-9a-f]{64}', runtime['digest']))
        )
    ):
        raise ValueError(f'{path}: invalid runtime or image reference')
    names = runtime['inputs']
    if (
        not isinstance(names, list)
        or not all(
            line(k) and re.fullmatch('[A-Z][A-Z0-9_]*', k) and not BLOCKED.fullmatch(k)
            for k in names
        )
        or len(set(names)) != len(names)
    ):
        raise ValueError(f'{path}: expected unique non-secret input names')
    for key in ('images', 'requires', 'steps'):
        entries = bundle[key]
        if not isinstance(entries, list) or not entries or not all(map(line, entries)):
            raise ValueError(f'{path}: expected a list of non-empty strings for {key}')
    files = bundle['files']
    if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
        raise ValueError(f'{path}: expected 1 to {MAX_FILES} files')
    seen = {'bundle.json', 'deployment.json'}
    for item in files:
        if (
            not isinstance(item, dict)
            or item.keys() != {'name', 'label'}
            or not line(item['label'])
            or not isinstance(item['name'], str)
        ):
            raise ValueError(f'{path}: invalid file description')
        name = item['name']
        if not re.fullmatch(FILENAME, name) or RESERVED.match(name) or name.lower() in seen:
            raise ValueError(f'{path}: unsafe or duplicate file name')
        seen.add(name.lower())

    components = bundle['components']
    if not isinstance(components, list) or not components:
        raise ValueError(f'{path}: missing components')
    listed = {item['name'] for item in files}
    graph = {}
    for component in components:
        if (
            not isinstance(component, dict)
            or component.keys() != {'id', 'name', 'role', 'depends_on', 'file', 'scale'}
            or not all(line(component[k]) for k in ('id', 'name', 'role', 'file', 'scale'))
            or not re.fullmatch(PLAN_ID, component['id'])
            or component['id'] in graph
            or component['file'] not in listed
        ):
            raise ValueError(f'{path}: invalid component or missing file')
        deps = component['depends_on']
        if not isinstance(deps, list) or not all(map(line, deps)) or len(set(deps)) != len(deps):
            raise ValueError(f'{path}: invalid component dependencies')
        graph[component['id']] = deps
    if any(dep not in graph for deps in graph.values() for dep in deps):
        raise ValueError(f'{path}: unknown component dependency')
    try:
        TopologicalSorter(graph).prepare()
    except ValueError:
        raise ValueError(f'{path}: cycle in component dependencies') from None

    if not isinstance(bundle['patches'], list):
        raise ValueError(f'{path}: expected patch list')
    missing = {name for name in listed if name.endswith('.patch')}
    for patch in bundle['patches']:
        if (
            not isinstance(patch, dict)
            or patch.keys() != {'name', 'file', 'target', 'stage', 'verify'}
            or not all(line(patch[k]) for k in ('name', 'target', 'verify'))
            or patch['stage'] not in ('build', 'startup', 'image')
            or (patch['file'] is not None and (not line(patch['file']) or patch['file'] not in listed))
        ):
            raise ValueError(f'{path}: invalid patch or missing file')
        missing.discard(patch['file'])
    if missing:
        raise ValueError(f'{path}: unregistered patch files')
    return bundle


def _read(path: Path) -> str:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_FILE:
        raise ValueError(f'{path}: expected a regular file of at most {MAX_FILE} bytes')
    try:
        text = path.read_bytes().decode('utf-8')
    except UnicodeDecodeError:
        raise ValueError(f'{path}: invalid UTF-8') from None
    if not text.strip():
        raise ValueError(f'{path}: empty file')
    _check_text(text, path)
    return text


def _readme(bundle: dict) -> str:
    lines = [
        '# ' + bundle['title'],
        '',
        '部署前请核对环境、镜像和资源，按所在集群的流程完成审核。请通过密钥服务提供运行时凭据。',
    ]
    runtime = bundle['runtime']
    lines.extend([
        '',
        '## 运行环境',
        '',
        f"参考运行方式为 {runtime['kind']}，镜像标识为 `{runtime['image']}`。",
        '镜像摘要为 ' + (runtime['digest'] or '未知，请向构建方核对') + '。',
        '需按目标环境提供的变量为 ' + '、'.join(runtime['inputs']) + '。',
    ])
    for heading, key in [('镜像', 'images'), ('前置条件', 'requires')]:
        lines.extend(['', '## ' + heading, ''])
        lines.extend('- ' + item for item in bundle[key])
    lines.extend(['', '## 组件与依赖', ''])
    for item in bundle['components']:
        deps = '、'.join(item['depends_on']) or '无'
        lines.append(
            f"- {item['name']} (`{item['id']}`) | {item['role']} | {item['scale']} "
            f"| `{item['file']}` | 依赖 {deps}"
        )
    lines.extend(['', '## 补丁', ''])
    if not bundle['patches']:
        lines.append('无独立补丁。')
    for item in bundle['patches']:
        source = f"`{item['file']}`" if item['file'] else '无独立文件'
        lines.append(
            f"- {item['name']} | {source} | 目标 {item['target']} | {item['stage']} "
            f"| 验证方法 {item['verify']}"
        )
    lines.extend(['', '## 部署步骤', ''])
    lines.extend(f'{i}. {step}' for i, step in enumerate(bundle['steps'], 1))
    lines.extend(['', '## 文件', '', '- `bundle.json` (部署包清单)'])
    lines.extend(f"- `{item['name']}` ({item['label']})" for item in bundle['files'])
    lines.extend(['', '在解压目录执行 `sha256sum -c SHA256SUMS` 校验以上文件及本说明。', ''])
    return '\n'.join(lines)


def _archive_bytes(bundle: dict, manifest: str, context=None) -> bytes:
    contents = {item['name']: item['text'].encode('utf-8') for item in bundle['files']}
    contents['bundle.json'] = manifest.encode('utf-8')
    contents['README.md'] = _readme(bundle).encode('utf-8')
    if context:
        spec = {**context, **json.loads(manifest)}
        spec['files'] = [{k: v for k, v in f.items() if k != 'text'} for f in bundle['files']]
        contents['deployment.json'] = (json.dumps(spec, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    contents['SHA256SUMS'] = ''.join(
        f'{hashlib.sha256(raw).hexdigest()}  {name}\n' for name, raw in contents.items()
    ).encode('ascii')
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for name, raw in contents.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def read_bundle(directory: Path, context=None) -> dict:
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f'{directory}: package directory cannot be a symlink')
    manifest = directory / 'bundle.json'
    source = _read(manifest)
    bundle = parse_manifest(source, manifest)
    total = 0
    for item in bundle['files']:
        path = directory / item['name']
        text = _read(path)
        raw = text.encode('utf-8')
        total += len(raw)
        if total > MAX_TOTAL:
            raise ValueError(f'{directory}: package exceeds {MAX_TOTAL} bytes')
        if path.suffix == '.yaml':
            _yaml(text, path)
        elif path.suffix == '.json':
            _json(text, path)
        elif path.suffix == '.py':
            try:
                ast.parse(text)
            except (SyntaxError, RecursionError, ValueError):
                raise ValueError(f'{path}: invalid Python') from None
        item.update(text=text, sha256=hashlib.sha256(raw).hexdigest())
    for name in bundle['runtime']['inputs']:
        if not any(('${' + name + '}') in f['text'] or ('${' + name + ':?') in f['text'] for f in bundle['files']):
            raise ValueError(f'{directory}: input {name} not referenced')
    zip_bytes = _archive_bytes(bundle, source, context)
    bundle['zipBytes'] = zip_bytes
    bundle['archiveB64'] = base64.b64encode(zip_bytes).decode('ascii')
    return bundle
