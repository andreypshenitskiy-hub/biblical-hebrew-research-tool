from tf.fabric import Fabric
from collections import Counter
F = Fabric(locations="~/text-fabric-data/github/ETCBC/bhsa/tf/2021", silent=True).load(
    "sp pdp vs vt gn nu ps st language", silent=True).F
nonheb = [w for w in F.otype.s("word") if F.language.v(w) != "Hebrew"]
print("non-Hebrew words:", len(nonheb))
for ft in ["sp","pdp","vs","vt","gn","nu","ps","st"]:
    c = Counter(getattr(F, ft).v(w) for w in nonheb)
    print(ft, "->", dict(sorted(c.items(), key=lambda kv: -kv[1])))
