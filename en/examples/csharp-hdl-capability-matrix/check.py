#!/usr/bin/env python3
"""Finite local matrix/oracle checks; never a product qualification."""
import copy, json, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
COLUMNS=('native','elab_ir','interpretation','vhdl_import','vhdl_export','verilog_import','verilog_export','fpga')
DIMENSIONS=('configuration','width','values','time','observation','resources','latency','syntax')
EXPECTED_HOST={('generate_zero','elab_ir'),('generate_multi','elab_ir'),('logic_resolved','interpretation'),('logic_unresolved','interpretation'),('logic_reduction','interpretation'),('shift','interpretation')}
STATUS={'target':'T','not-qualified':'Q','not-applicable':'N'}

class Reject(Exception): pass

def require(ok,reason):
    if not ok: raise Reject(reason)

def search(rows,filters):
    def lookup(row,path):
        value=row
        for part in path.split('.'):
            if not isinstance(value,dict) or part not in value: return None
            value=value[part]
        return value
    return [row['id'] for row in rows if all(lookup(row,k)==v for k,v in filters.items())]

def reduce9(v):
    if v in ('0','L'): return '0'
    if v in ('1','H'): return '1'
    if v=='Z': return 'Z'
    if v in ('U','X','W','-'): return 'X'
    raise ValueError('invalid IEEE state')

def resolve_sample(drivers):
    if type(drivers) is not list or any(v not in ('U','X','0','1','Z','W','L','H','-') for v in drivers):
        raise ValueError('invalid IEEE state')
    if len(drivers)==1: return drivers[0]
    states=set(drivers)
    if states=={'H','L'}: return 'W'
    if states in ({'0','1'},{'Z','-'}): return 'X'
    raise ValueError('outside explicitly selected sample')

def unresolved(drivers):
    if len(drivers)!=1: return 'invalid'
    return drivers[0]

def hierarchy(n,runtime_select=False):
    if type(n) is not int or n<0 or n>2 or runtime_select: raise ValueError('invalid structural elaboration')
    return ['g['+str(i)+']' for i in range(n)]

def shift32(value,amount):
    if type(value) is not int or not 0<=value<=0xffffffff or type(amount) is not int or amount<0:
        raise ValueError('invalid bit-vector/shift count')
    return (value<<amount)&0xffffffff if amount<32 else 0

def validate(matrix,ref):
    require(matrix.get('schema')=='ex134-v1' and ref.get('schema')=='ex134-reference-v1','schema')
    require(matrix.get('columns')==list(COLUMNS),'columns')
    rows=matrix.get('rows'); require(isinstance(rows,list),'rows')
    ids=[r.get('id') for r in rows]
    require(len(ids)==len(set(ids)) and set(ids)==set(ref['status_rows']),'row-identities')
    actual_host=set()
    for row in rows:
        ident=row['id']
        require(all(isinstance(row.get(x),str) and row[x].strip() for x in ('label_de','label_en')+DIMENSIONS),'dimensions')
        require(row['syntax']=='pseudocode-not-confirmed','syntax-is-not-hardware')
        p=row.get('profile',{})
        require(p=={'future':'hypothetical-csharp-hdl-future','fpga':'f1-fictional-not-qualified','hdl':'VHDL-2008 / Verilog-2001','isa':'RV32I-2.1'},'profile')
        cells=row.get('cells'); require(isinstance(cells,dict) and set(cells)==set(COLUMNS),'cell-coverage')
        for name in COLUMNS:
            cell=cells[name]
            require(cell.get('status') in STATUS,'invalid-status')
            require(all(isinstance(cell.get(k),str) and len(cell[k].strip())>=15 for k in ('reason_de','reason_en')),'missing-bilingual-reason')
            require(cell.get('evidence') in ('none','host-finite'),'unfounded-evidence')
            if cell['evidence']=='host-finite': actual_host.add((ident,name))
        require(''.join(STATUS[cells[c]['status']] for c in COLUMNS)==ref['status_rows'][ident],'expected-status')
    require(actual_host==EXPECTED_HOST,'unfounded-evidence')
    oracle=matrix.get('finite_oracles',{})
    for k in ('nine_to_four','resolved_samples','hierarchy'):
        require(oracle.get(k)==ref[k],'finite-oracle-reference')
    require(oracle.get('shift_u32_1')==ref['shift'],'finite-oracle-reference')
    require(oracle.get('unresolved_two')=='invalid','finite-oracle-reference')
    require({str(n):shift32(1,n) for n in (0,31,32,33)}==ref['shift'],'shift-rule')
    require({v:reduce9(v) for v in ('U','X','0','1','Z','W','L','H','-')}==ref['nine_to_four'],'reduction-rule')
    require({'H+L':resolve_sample(['H','L']),'0+1':resolve_sample(['0','1']),'Z+-':resolve_sample(['Z','-']),'single--':resolve_sample(['-'])}==ref['resolved_samples'],'resolution-rule')
    require({str(n):hierarchy(n) for n in (0,2)}==ref['hierarchy'] and unresolved(['0','1'])=='invalid','elaboration-rule')
    try: hierarchy(1,True)
    except ValueError: pass
    else: raise Reject('dynamic-structure-accepted')
    for query in ref['queries']:
        require(search(rows,query['filters'])==query['ids'],'query')
    return 'matrix, bounded host checks and searches agree; no product proof'

def negatives(matrix,ref):
    count=0
    def run(mutator,reason):
        nonlocal count
        m=copy.deepcopy(matrix); mutator(m)
        try: validate(m,ref)
        except Reject as e:
            require(str(e)==reason,f'wrong rejection {e}, expected {reason}')
            count+=1; return
        raise Reject('undetected matrix defect '+reason)
    def row(m,id): return next(x for x in m['rows'] if x['id']==id)
    run(lambda m:row(m,'migration_parametric')['cells']['vhdl_import'].update(status='target'),'expected-status')
    run(lambda m:row(m,'migration_specialized').update(observation='parameter-preservation'),'query')
    run(lambda m:row(m,'generate_static').update(syntax='proven-hardware'),'syntax-is-not-hardware')
    run(lambda m:row(m,'shift')['cells']['fpga'].update(evidence='product-run'),'unfounded-evidence')
    run(lambda m:m['finite_oracles']['shift_u32_1'].update({'32':1}),'finite-oracle-reference')
    run(lambda m:m['finite_oracles']['shift_u32_1'].update({'33':2}),'finite-oracle-reference')
    run(lambda m:row(m,'logic_unresolved')['cells']['fpga'].update(status='target'),'expected-status')
    run(lambda m:row(m,'logic9')['cells']['fpga'].update(status='qualified'),'invalid-status')
    run(lambda m:row(m,'fence')['cells']['verilog_export'].update(reason_en=''),'missing-bilingual-reason')
    run(lambda m:row(m,'logic_reduction')['cells']['interpretation'].update(evidence='none'),'unfounded-evidence')
    run(lambda m:row(m,'vhdl')['cells'].pop('vhdl_import'),'cell-coverage')
    run(lambda m:row(m,'shift').pop('width'),'dimensions')
    run(lambda m:row(m,'generate_dynamic').update(time='elaboration'),'query')
    run(lambda m:row(m,'fpga_profile').update(resources='measured'),'query')
    run(lambda m:row(m,'lp02')['profile'].update(fpga='actual-certified-board'),'profile')
    run(lambda m:m['finite_oracles']['nine_to_four'].update({'H':'H'}),'finite-oracle-reference')
    run(lambda m:m['finite_oracles']['resolved_samples'].update({'Z+-':'-'}),'finite-oracle-reference')
    run(lambda m:m['finite_oracles']['hierarchy'].update({'0':['g[0]']}),'finite-oracle-reference')
    run(lambda m:row(m,'generate_multi')['cells']['elab_ir'].update(evidence='none'),'unfounded-evidence')
    return count

def invalid_inputs():
    cases=((hierarchy,(-1,)),(hierarchy,(3,)),(hierarchy,(1,True)),(shift32,(1,-1)),(shift32,(1,True)),(shift32,(0x100000000,1)),(reduce9,('Q',)),(resolve_sample,(['0','H'],)),(resolve_sample,(['?'],)))
    for f,args in cases:
        try: f(*args)
        except ValueError: continue
        raise Reject('invalid finite model input accepted')
    return len(cases)

if __name__=='__main__':
    try:
        matrix=json.loads((ROOT/'matrix.json').read_text()); ref=json.loads((ROOT/'expected.json').read_text())
        validate(matrix,ref); mutations=negatives(matrix,ref); invalid=invalid_inputs()
        print(f"PASS EX-134: {len(matrix['rows'])} constructs x {len(COLUMNS)} columns; {len(ref['queries'])} pinned searches; {mutations} actual mutants; {invalid} invalid inputs; finite host only")
    except (Reject,ValueError,TypeError,KeyError,OSError) as e:
        print('FAIL EX-134:',e,file=sys.stderr); sys.exit(1)
