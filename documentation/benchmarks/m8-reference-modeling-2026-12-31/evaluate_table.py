"""Independent table geometry acceptance using saved Unity bounds."""
import json
import sys
from pathlib import Path

result=json.loads(Path(sys.argv[1]).read_text())
assert result["verified"]
asset=result["assets"][0]
geometry=asset["geometry"]
assert geometry["partCount"]==geometry["validatedMeshes"]==5
assert set(geometry["shaders"].values())=={"Universal Render Pipeline/Lit"}
bounds=geometry["partBounds"]
top=bounds["table_top"]
legs=[value for name,value in bounds.items() if name!="table_top"]
ratio=(top["max"][2]-top["min"][2])/(top["max"][0]-top["min"][0])
assert abs(ratio-170/230)<0.08, ratio
quadrants=set()
center=[(top["max"][i]+top["min"][i])/2 for i in (0,2)]
for leg in legs:
    assert abs(leg["max"][1]-top["min"][1])<0.01
    assert abs(leg["min"][1])<0.01
    assert all(leg["min"][i]>=top["min"][i]-0.01 and leg["max"][i]<=top["max"][i]+0.01 for i in (0,2))
    quadrants.add(tuple((leg["min"][i]+leg["max"][i])/2>c for i,c in zip((0,2),center)))
assert len(quadrants)==4
print(json.dumps({"passed":True,"depth_width_ratio":ratio,"expected_ratio":170/230,"support_contacts":4,"grounded_legs":4,"quadrants":len(quadrants)}))
