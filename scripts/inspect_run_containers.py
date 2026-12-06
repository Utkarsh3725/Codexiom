#!/usr/bin/env python3
"""Read-only observation of live Harbor containers for one evidence directory.

Run concurrently with reproduction. Harbor may remove its own containers before
an after-the-fact inspection; absence is never reported as verified security.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('evidence',type=Path)
parser.add_argument('--expected',type=int,default=2)
parser.add_argument('--seconds',type=int,default=55)
args=parser.parse_args()
if not 1 <= args.seconds <= 55 or not 1 <= args.expected <= 10:
    raise SystemExit('Use seconds 1-55 and expected 1-10')
records={}
deadline=time.monotonic()+args.seconds
while time.monotonic()<deadline:
    names={p.parent.name.lower()+'__env' for p in args.evidence.glob('**/harbor/*/*/*/config.json')}
    lines=subprocess.check_output(['docker','ps','-a','--format','{{.ID}} {{.Names}}'],text=True).splitlines()
    for line in lines:
        container_id,container_name=line.split(' ',1)
        if container_name in records or not any(container_name.startswith(n+'-') for n in names):
            continue
        result=subprocess.run(['docker','inspect','--format','{"host":{{json .HostConfig}},"mounts":{{json .Mounts}}}',container_id],capture_output=True,text=True)
        if result.returncode:
            continue  # The selected container may have completed between reads.
        raw=json.loads(result.stdout); config=raw['host']
        record={'name':container_name,'network_mode':config['NetworkMode'],'privileged':config['Privileged'],
                'cap_drop':config.get('CapDrop'),'security_opt':config.get('SecurityOpt'),
                'pids_limit':config.get('PidsLimit'),'mount_targets':[m['Destination'] for m in raw['mounts']]}
        if (record['network_mode']!='none' or record['privileged'] or 'ALL' not in (record['cap_drop'] or [])
                or not any('no-new-privileges' in s for s in record['security_opt'] or [])
                or record['pids_limit']!=256 or any('docker.sock' in p for p in record['mount_targets'])):
            raise SystemExit('Unexpected Docker security configuration for selected trial')
        records[container_name]=record
    if len(records)>=args.expected:
        break
    time.sleep(1)
report={'status':'verified' if len(records)==args.expected else 'incomplete-observation',
        'expected':args.expected,'containers_verified':len(records),'read_only':True,'records':list(records.values())}
print(json.dumps(report,indent=2))
raise SystemExit(0 if len(records)==args.expected else 2)
