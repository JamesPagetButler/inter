import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import relation_registry_gen as g
V = Path(sys.argv[2])
g.REGISTRY_YAML = V / "relation-types-v2.yaml"
g.SIGNED_MD = V / "relation-definitions-v2-SIGNED.md"
g.JSON_OUT = V / "relation-types-v2.json"
g.RUBRIC_OUT = V / "relation-rubric-v2.txt"
_orig = g.rubric_id
def _rid(registry, registry_text):
    s = _orig(registry, registry_text)
    assert s.startswith("RUBRIC-ID: relation-types-v1 ")
    return s.replace("relation-types-v1", "relation-types-v2", 1)
g.rubric_id = _rid
rc = g.cmd_generate(None) or g.cmd_check(None)
sys.exit(rc)
