#!/usr/bin/env python3
"""Export an independently verified Unity scene set without changing the project build list."""
import argparse
import json
from pathlib import Path
import subprocess
import time

from unity_comparative_benchmark import digest, unity, write_json
from unity_command_error import run_editor_eval


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scene', action='append', required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    evidence = args.evidence.resolve()
    binary = args.output.resolve()
    evidence.mkdir(parents=True, exist_ok=False)
    binary.parent.mkdir(parents=True, exist_ok=False)
    settings = ['ProjectSettings/EditorBuildSettings.asset', 'Packages/manifest.json', 'ProjectSettings/ProjectSettings.asset']
    before = {name: digest(project / name) for name in settings if (project / name).is_file()}
    before_target = run_editor_eval(project, 'return UnityEditor.EditorUserBuildSettings.activeBuildTarget.ToString();', 15)
    command = ['build', 'run', '--target', 'StandaloneLinux64', '--output-path', str(binary), '--scenes', json.dumps(args.scene)]
    dry_run = unity(project, *command, '--dry-run', 'true')
    write_json(evidence / 'dry-run.json', dry_run)
    if dry_run.get('valid') is not True:
        raise ValueError('Player build did not pass preflight.')
    started = time.monotonic()
    queued = unity(project, *command, '--confirm', 'true')
    write_json(evidence / 'queued.json', queued)
    report = {}
    deadline = time.monotonic() + 720
    while time.monotonic() < deadline:
        try:
            report = unity(project, 'build', 'status')
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            (evidence / 'poll-error.txt').write_text(str(error) + '\n')
            time.sleep(10)
            continue
        if report.get('status') == 'completed':
            break
        time.sleep(10)
    after = {name: digest(project / name) for name in before}
    after_target = run_editor_eval(project, 'return UnityEditor.EditorUserBuildSettings.activeBuildTarget.ToString();', 15)
    result = {'status': report.get('status'), 'result': report.get('result'), 'elapsed_seconds': round(time.monotonic()-started, 3),
              'target': 'StandaloneLinux64', 'scenes': args.scene, 'artifact': str(binary), 'artifact_exists': binary.is_file(),
              'artifact_bytes': binary.stat().st_size if binary.is_file() else None, 'settings_preserved': before == after,
              'before_target': before_target, 'after_target': after_target, 'build_report': report}
    result['passed'] = bool(report.get('result') == 'Succeeded' and report.get('totalErrors') == 0 and binary.is_file()
                            and before == after and before_target == after_target)
    write_json(evidence / 'summary.json', result)
    print(json.dumps({key: value for key, value in result.items() if key != 'build_report'}), flush=True)
    return 0 if result['passed'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
