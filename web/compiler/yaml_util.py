"""Safe YAML loader supporting system PyYAML or repository .venv fallback."""
from pathlib import Path
import sys

WEB_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = WEB_ROOT.parent


def import_yaml():
    try:
        import yaml
        return yaml
    except ModuleNotFoundError:
        for venv_dir in (WEB_ROOT / '.venv', REPO_ROOT / '.venv'):
            lib = venv_dir / 'lib'
            if not lib.is_dir():
                continue
            mod = next(lib.glob('python*/site-packages/yaml/__init__.py'), None)
            if mod:
                site_dir = str(mod.parents[1])
                if site_dir not in sys.path:
                    sys.path.insert(0, site_dir)
                import yaml
                return yaml
        raise RuntimeError('PyYAML is required. Install with: pip install pyyaml')


def load_yaml_unique(text: str, path_label: str):
    yaml = import_yaml()

    class UniqueLoader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                raise ValueError(f'{path_label}: YAML aliases are not supported')
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            result = {}
            for key, value in self.construct_pairs(node, deep=deep):
                if not isinstance(key, str) or key in result:
                    raise ValueError(f'{path_label}: duplicate or invalid YAML key {key!r}')
                result[key] = value
            return result

    return yaml.load(text, Loader=UniqueLoader)
