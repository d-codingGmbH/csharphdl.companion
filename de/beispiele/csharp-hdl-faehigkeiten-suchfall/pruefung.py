#!/usr/bin/env python3
"""EX-135: finite fictional capability search and independent evidence gates."""
from copy import deepcopy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FACETS = ('native', 'ir', 'interpretation', 'vhdl_import', 'vhdl_export',
          'verilog_import', 'verilog_export', 'fpga', 'physical')
STATES = {'supported', 'bounded', 'rejected', 'not-applicable', 'not-evidenced'}
KEYS = {'id', 'construct', 'variant', 'config', 'profile', 'scope', 'binding',
        'parameter_preserved', *FACETS}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def validate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError('nonempty case list required')
    ids=set()
    for row in rows:
        if not isinstance(row, dict) or set(row)!=KEYS: raise ValueError('case fields')
        if any(type(row[k]) is not str or not row[k] for k in ('id','construct','variant','config','profile','scope','binding')):
            raise ValueError('case identity/context')
        if row['id'] in ids: raise ValueError('duplicate case')
        ids.add(row['id'])
        if type(row['parameter_preserved']) is not bool: raise ValueError('parameter boolean')
        if any(row[k] not in STATES for k in FACETS): raise ValueError('unknown status')
        # A synthetic capability can never by itself certify physical evidence.
        if row['physical'] != 'not-evidenced': raise ValueError('physical evidence is separate')
        if row['variant']=='specialized' and row['parameter_preserved']: raise ValueError('specialization is not proof of generic preservation')
    return rows


def search(rows, **filters):
    if not filters or not set(filters).issubset(KEYS): raise ValueError('explicit known search selectors required')
    if any(type(v) not in (str,bool) for v in filters.values()): raise ValueError('invalid filter')
    return sorted(r['id'] for r in validate(rows) if all(r.get(k)==v and type(r.get(k)) is type(v) for k,v in filters.items()))


def fixture():
    # All names and attestations here are fictional fixture values, never real signatures.
    return {
        'binding':{'source':'src-f1','config':'cfg-f1','target':'fpga-f1'},
        'origin':{'source':'src-f1','verified':True,'kind':'fictional'},
        'tool':{'name':'fictional-tool','version':'1.0','target':'fpga-f1'},
        'constraints':{'id':'con-f1','target':'fpga-f1','complete':True},
        'eda':{'config':'cfg-f1','constraints':'con-f1','tool':'fictional-tool/1.0','bitstream':'bit-f1','pass':True},
        'board':{'target':'fpga-f1','bitstream':'bit-f1','electrical':True,'tested':True,'kind':'fictional'},
    }


def gates(evidence):
    if not isinstance(evidence,dict): raise ValueError('evidence record required')
    # Strictly independent fictional checks, with exact identities; no one field
    # can satisfy another. Missing or type-invalid nested records fail closed.
    def obj(name):
        v=evidence.get(name)
        return v if type(v) is dict else {}
    b,o,t,c,e,d=(obj(k) for k in ('binding','origin','tool','constraints','eda','board'))
    binding=(b=={'source':'src-f1','config':'cfg-f1','target':'fpga-f1'})
    origin=(o.get('source')==b.get('source')=='src-f1' and o.get('verified') is True and o.get('kind')=='fictional')
    tool=(t=={'name':'fictional-tool','version':'1.0','target':'fpga-f1'})
    constraints=(c.get('id')=='con-f1' and c.get('target')==b.get('target')=='fpga-f1' and c.get('complete') is True)
    eda=(e.get('config')==b.get('config')=='cfg-f1' and e.get('constraints')==c.get('id')=='con-f1'
         and e.get('tool')=='fictional-tool/1.0' and e.get('bitstream')=='bit-f1' and e.get('pass') is True)
    board=(d.get('target')==b.get('target')=='fpga-f1' and d.get('bitstream')==e.get('bitstream')=='bit-f1'
           and d.get('electrical') is True and d.get('tested') is True and d.get('kind')=='fictional')
    findings={'binding':binding,'origin':origin,'tool':tool,'constraints':constraints,'eda':eda,'board':board}
    return findings


def qualify(evidence):
    result=gates(evidence)
    return all(result.values()), sorted(k for k,v in result.items() if not v)


def run():
    rows=validate(json.loads((ROOT/'faelle.json').read_text()))
    # Pinned literal expectations: not derived from actual search output.
    expected=(
        ({'construct':'generate'}, ['generate-parameterized','generate-specialized','negative-unsupported-param']),
        ({'construct':'generate','parameter_preserved':True}, ['generate-parameterized']),
        ({'construct':'generate','native':'rejected'}, ['negative-unsupported-param']),
        ({'construct':'logic9','verilog_export':'rejected'}, ['nine-resolve']),
        ({'construct':'logic9','verilog_export':'bounded'}, ['nine-four-conversion']),
        ({'construct':'shift'}, ['general-shift-40','rv32i-shift']),
        ({'fpga':'bounded','physical':'not-evidenced'}, ['fpga-source-only','general-shift-40','generate-specialized','rv32i-shift']),
        ({'variant':'general-width','physical':'supported'}, []),
    )
    for filters,want in expected:
        got=search(rows,**filters)
        require(got==want, 'search '+repr(filters)+' -> '+repr(got))
    # Literal, independent local conversion expectation with unavoidable loss.
    got_map={state: ('X' if state in 'UXW-' else '0' if state in '0L' else '1' if state in '1H' else 'Z')
             for state in 'UX01ZWLH-'}
    want_map={'U':'X','X':'X','0':'0','1':'1','Z':'Z','W':'X','L':'0','H':'1','-':'X'}
    require(got_map==want_map and got_map['0']==got_map['L'] and got_map['U']==got_map['X'], '9-to-4 map')
    # Reference values from two different explicitly stated contracts.
    general_shift=(1 << 32) & ((1 << 40)-1)
    rv32i_shift=(1 << (32 & 31)) & ((1 << 32)-1)
    require(general_shift==4294967296 and rv32i_shift==1, 'distinct shift width/masking contracts')
    for inp,expected_resolution in ((('0','1'),'X'),(('H','L'),'W'),(('-',),'-')):
        # Explicit selected host model, not the full IEEE resolution table.
        resolved= inp[0] if len(inp)==1 else ('X' if set(inp)=={'0','1'} else 'W' if set(inp)=={'H','L'} else None)
        require(resolved==expected_resolution, 'selected resolution')
    full=fixture()
    require(qualify(full)==(True,[]), 'fictional complete fixture')
    for field in ('binding','origin','tool','constraints','eda','board'):
        mutated=deepcopy(full); del mutated[field]
        ok,missing=qualify(mutated)
        require(not ok and field in missing, field+' missing gate falsely passes')
    mutated=deepcopy(full); mutated['constraints']['id']='con-stale'
    require(qualify(mutated)==(False,['constraints','eda']), 'stale constraint coupling')
    mutated=deepcopy(full); mutated['board']['target']='wrong-target'
    require(qualify(mutated)==(False,['board']), 'board mismatch')
    mutated=deepcopy(full); mutated['eda']['tool']='other/9.0'
    require(qualify(mutated)==(False,['eda']), 'EDA tool mismatch')
    mutated=deepcopy(full); mutated['origin']['verified']=1
    require(qualify(mutated)==(False,['origin']), 'integer is not verified bool')
    source_only={'binding':deepcopy(full['binding'])}
    require(qualify(source_only)==(False,['board','constraints','eda','origin','tool']), 'source is not qualification')
    # Mutate rows, not just assertions: every bogus capability must be rejected.
    mutations=0
    for change in ('physical','param','unknown','missing','duplicate'):
        altered=deepcopy(rows)
        if change=='physical': altered[0]['physical']='supported'
        elif change=='param': altered[0]['parameter_preserved']=True
        elif change=='unknown': altered[0]['ir']='apparently-green'
        elif change=='missing': del altered[0]['binding']
        else: altered.append(deepcopy(altered[0]))
        try: validate(altered)
        except ValueError: mutations+=1; continue
        raise RuntimeError('invalid capability accepted: '+change)
    for filters in ({},{'invented':'value'},{'construct':[]}):
        try: search(rows,**filters)
        except ValueError: continue
        raise RuntimeError('invalid search accepted')
    print('PASS EX-135: 8 fixed searches, 9-value mapping, 3 resolution cases, 2 shift contracts, 11 fictional evidence negatives, 5 case mutations, 3 invalid searches')


if __name__=='__main__': run()
