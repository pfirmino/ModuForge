"""Independent triangle-projection checks for functional through-openings."""
from unity_sculta_import import mesh_payload


def occupied_at(parts,x,y):
    """Test whether a ray parallel to Unity Z intersects any mesh triangle."""
    for part in parts:
        vertices=part["vertices"]
        indices=part["indices"]
        for index in range(0,len(indices),3):
            a,b,c=(vertices[i] for i in indices[index:index+3])
            ab=(b[0]-a[0],b[1]-a[1])
            ac=(c[0]-a[0],c[1]-a[1])
            cross=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(cross)<1e-10:
                continue
            point=(x-a[0],y-a[1])
            u=(point[0]*ac[1]-point[1]*ac[0])/cross
            v=(ab[0]*point[1]-ab[1]*point[0])/cross
            if u>=-1e-7 and v>=-1e-7 and u+v<=1+1e-7:
                return True
    return False


def vertical_intersections(parts,x,z):
    hits=[]
    for part in parts:
        vertices=part["vertices"];indices=part["indices"]
        for index in range(0,len(indices),3):
            a,b,c=(vertices[i] for i in indices[index:index+3])
            ab=(b[0]-a[0],b[2]-a[2]);ac=(c[0]-a[0],c[2]-a[2])
            cross=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(cross)<1e-10: continue
            point=(x-a[0],z-a[2])
            u=(point[0]*ac[1]-point[1]*ac[0])/cross
            v=(ab[0]*point[1]-ab[1]*point[0])/cross
            if u>=-1e-7 and v>=-1e-7 and u+v<=1+1e-7:
                hits.append(a[1]+u*(b[1]-a[1])+v*(c[1]-a[1]))
    return hits


def evaluate_openings(glb,geometry,plan):
    parts=mesh_payload(glb,geometry)
    width,depth,height=plan["dimensions_m"]
    center_x=(min(v[0] for part in parts for v in part["vertices"])+max(v[0] for part in parts for v in part["vertices"]))/2
    center_y=(min(v[1] for part in parts for v in part["vertices"])+max(v[1] for part in parts for v in part["vertices"]))/2
    center_z=(min(v[2] for part in parts for v in part["vertices"])+max(v[2] for part in parts for v in part["vertices"]))/2
    results=[]
    for check in plan["functional_checks"]:
        x=center_x+check["x"]*width
        y=center_y+check["y"]*height
        if check.get("mode") in ("above","below"):
            hits=vertical_intersections(parts,x,center_z+check["z"]*depth)
            actual=any(hit>y+1e-5 for hit in hits) if check["mode"]=="above" else any(hit<y-1e-5 for hit in hits)
        else:
            actual=occupied_at(parts,x,y)
        results.append({**check,"actual":actual,"passed":actual==check["occupied"]})
    return {"verified":all(check["passed"] for check in results),"checks":results}


def verify_openings(glb,geometry,plan):
    result=evaluate_openings(glb,geometry,plan)
    if not result["verified"]:
        raise ValueError("Exported mesh violates functional opening or support constraints: "+str(result["checks"]))
    return result
