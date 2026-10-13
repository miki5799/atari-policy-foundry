"""One-shot scheduled dispatch; --check validates preparation without launching."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--plan', type=Path, default=Path(__file__).with_name('launch-plan.json'))
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    now = datetime.datetime.now(datetime.timezone.utc)
    if not args.check and not (datetime.datetime.fromisoformat(plan['not_before']) <= now <= datetime.datetime.fromisoformat(plan['latest_start'])):
        raise RuntimeError('Outside the authorized start window; do not launch a delayed duplicate')
    pending = []
    for run in plan['runs']:
        raw = Path(run['raw']); wt = Path(run['worktree'])
        if (raw/'dispatch.json').exists():
            print(json.dumps({'run_id':run['run_id'], 'status':'already-dispatched', 'dispatch':json.loads((raw/'dispatch.json').read_text())}))
            continue
        assert not (raw/'private').exists(), 'Private run state already exists'
        assert subprocess.check_output(['git','-C',str(wt),'rev-parse','HEAD'],text=True).strip() == run['expected_commit']
        assert not subprocess.check_output(['git','-C',str(wt),'status','--porcelain'],text=True).strip()
        assert hashlib.sha256((raw/'config.json').read_bytes()).hexdigest() == run['config_sha256']
        config = json.loads((raw/'config.json').read_text())
        assert config['status'] == 'reserved-ready' and config['scaffold_version'] == run['version']
        reserved = json.loads(Path(config['reservation_path']).read_text())
        assert all(reserved[k] == v for k,v in config.items())
        upstream = Path(plan['python']).parents[2]/'upstream'
        assert subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip() == config['upstream_commit']
        assert {p.relative_to(raw/'capsule').as_posix() for p in (raw/'capsule').rglob('*') if p.is_file()} == set(run['capsule_manifest'])
        for name, digest in run['capsule_manifest'].items():
            assert hashlib.sha256((raw/'capsule'/name).read_bytes()).hexdigest() == digest, name
        pending.append(run)
    if args.check:
        print(json.dumps({'status':'ready','pending':len(pending),'not_before':plan['not_before'],'learner_calls':0}))
        return
    # Validate both first. Exclusive claims prevent duplicate starts on scheduler retries.
    for run in pending:
        raw = Path(run['raw']); wt = Path(run['worktree'])
        with (raw/'dispatch.json').open('x') as claim:
            entry = {'run_id':run['run_id'],'status':'dispatching','at':now.isoformat()}
            json.dump(entry,claim);claim.flush()
            try:
                with (raw/'supervisor.log').open('x') as log:
                    process = subprocess.Popen([plan['python'],str(wt/'research/jaxatari/scaffolds/common/supervisor.py'),
                        '--config',str(raw/'config.json')], cwd=wt, stdin=subprocess.DEVNULL,
                        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                entry.update(status='dispatched',supervisor_pid=process.pid)
            except Exception as error:
                entry.update(status='dispatch-failed',error=repr(error))
                raise
            finally:
                claim.seek(0);claim.truncate();json.dump(entry,claim)
        print(json.dumps(entry))


if __name__ == '__main__':
    main()
