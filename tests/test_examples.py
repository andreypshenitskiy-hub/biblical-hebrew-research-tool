"""Every worked example in query_help.py runs on BHSA without errors and finds results.

Run:  BHRT_TF_LOCATION=<path to bhsa/tf/2021> python tests/test_examples.py
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tf.fabric import Fabric
import engine as EN, query_help as QH

api = Fabric(locations=os.environ["BHRT_TF_LOCATION"], silent="deep").load(
    "otype lex pdp sp vs vt gn nu ps st language function typ rela domain mother gloss freq_lex",
    silent="deep")
inv = EN.build_inventory(api)
wi = {w: tuple(api.T.sectionFromNode(w)) for w in api.F.otype.s("word")}
bad = 0
for name, (tpl, _) in QH.EXAMPLES.items():
    warns = EN.validate(tpl, inv)
    rows, info = EN.run_template(api, tpl, wi, max_results=5)
    ok = not warns and not info["messages"] and info["in_scope"] > 0
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {info['in_scope']:>7,}  {name}")
print("ALL PASSED" if not bad else f"{bad} FAILED")
sys.exit(1 if bad else 0)
