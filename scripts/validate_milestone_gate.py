#!/usr/bin/env python3
"""Fail-closed QA report consistency check; does not run Unity or approve milestones."""
import argparse,json,pathlib,sys

GATES=("compilation","sceneIntegrity","editModeTests","playModeTests","playerBuild","requirements")
def check(project,mid):
    issues=[]
    base=(project/".artifacts"/"qa").resolve()
    report=base/f"milestone-{mid}-validation.json"
    try: data=json.loads(report.read_text(encoding="utf-8"))
    except (OSError,ValueError) as e:return [f"report unreadable/invalid: {e}"]
    if data.get("milestoneId")!=mid:issues.append("milestone ID mismatch")
    if data.get("schemaVersion")!="1.0":issues.append("unsupported schemaVersion")
    if not data.get("projectRevision") or data.get("projectRevision")!=data.get("validatedRevision"):
        issues.append("missing or inconsistent project revision (verify current working tree separately)")
    if not data.get("validatedAt"):issues.append("missing validation timestamp")
    if data.get("overallStatus")!="PASS":issues.append("overallStatus not PASS")
    gates=data.get("gates",{})
    if not isinstance(gates,dict):return issues+["gates must be object"]
    for name in GATES:
        gate=gates.get(name)
        if not isinstance(gate,dict):issues.append(f"{name}: missing gate");continue
        if gate.get("status")!="PASS":issues.append(f"{name}: status not PASS")
        evidence=gate.get("evidence")
        if not isinstance(evidence,list) or not evidence:issues.append(f"{name}: missing evidence");continue
        for entry in evidence:
            if not isinstance(entry,str) or not entry:issues.append(f"{name}: invalid evidence path");continue
            target=(project/entry).resolve()
            if not target.is_relative_to(project) or not target.is_file() or target.stat().st_size==0:
                issues.append(f"{name}: evidence missing/empty/outside project: {entry}")
    build=gates.get("playerBuild",{})
    if isinstance(build,dict):
        if type(build.get("exitCode")) is not int or build["exitCode"]!=0:issues.append("playerBuild: nonzero/missing exitCode")
        if str(build.get("buildVerdict","")).lower() not in ("succeeded","success"):
            issues.append("playerBuild: no authoritative success verdict")
        if not build.get("command") or not build.get("target") or not build.get("outputPath"):
            issues.append("playerBuild: command/target/outputPath missing")
        artifact=build.get("artifactPath")
        if not isinstance(artifact,str) or not artifact:issues.append("playerBuild: artifactPath missing")
        else:
            target=(project/artifact).resolve()
            if not target.is_relative_to(project) or not target.exists():issues.append("playerBuild: artifact absent/outside project")
            elif target.is_file() and target.stat().st_size==0:issues.append("playerBuild: artifact empty")
            elif target.is_dir() and not any(target.iterdir()):issues.append("playerBuild: artifact directory empty")
    req=gates.get("requirements",{})
    if isinstance(req,dict):
        criteria=req.get("criteria")
        if not isinstance(criteria,list) or not criteria:issues.append("requirements: missing criteria checks")
        else:
            for c in criteria:
                if not isinstance(c,dict) or not c.get("id") or c.get("status")!="PASS" or not c.get("evidence"):
                    issues.append("requirements: missing/nonpassing criterion")
    return issues

def main():
    a=argparse.ArgumentParser();a.add_argument("--project-root",required=True);a.add_argument("--milestone-id",required=True)
    v=a.parse_args();issues=check(pathlib.Path(v.project_root).resolve(),v.milestone_id)
    if issues:
        print("BLOCKED: QA report consistency gate failed")
        for i in issues:print(" -",i)
        return 1
    print("PASS: QA report consistency checks; independent evidence review and revision verification still required")
    return 0
if __name__=="__main__":sys.exit(main())
