#!/usr/bin/env python3
"""Validate an operator-provided registration; never invent a service or credentials."""
import argparse
import json
from pathlib import Path

KEYS={'dotnetPath','servicePath','serviceConfigPath','workspaceStatePath'}


def registration(source):
    source=Path(source).resolve();data=json.loads(source.read_text())
    if not isinstance(data,dict) or set(data)!=KEYS:raise ValueError('Exactly four host registration paths are required')
    result={}
    for key,value in data.items():
        if not isinstance(value,str) or not value.strip():raise ValueError('Missing registration path: '+key)
        path=Path(value).expanduser()
        if not path.is_absolute():path=source.parent/path
        path=path.resolve(strict=True)
        if not path.is_file():raise ValueError('Expected an existing file: '+key)
        result[key]=str(path)
    if not result['servicePath'].endswith('.dll'):raise ValueError('Expected a managed project service DLL')
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--registration',type=Path,required=True);p.add_argument('--dry-run',action='store_true');a=p.parse_args()
    root=a.workspace.resolve(strict=True)
    if not root.is_dir():raise ValueError('Existing demonstration workspace required')
    result=registration(a.registration);target=root/'.chdl-r1-host.json'
    if a.dry_run:print('Registration valid; no files written');return
    if target.exists() and json.loads(target.read_text())!=result:raise ValueError('Existing different registration preserved; choose its intended workspace')
    target.write_text(json.dumps(result,indent=2)+'\n');print('Host registration written')
if __name__=='__main__':main()
