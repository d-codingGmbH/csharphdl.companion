"""EX-143: export-derived structural and technology-bound netlist handoff."""
from collections import Counter
import copy
import json
from pathlib import Path
import shutil
from hdl import replay
from tools import sha


def admit(directory, manifest):
    """Check every input before a downstream tool sees it."""
    if manifest['kind'] not in ['generic-netlist', 'technology-bound-netlist']:
        raise ValueError('artifact kind')
    for name, digest in manifest['files'].items():
        path = Path(name)
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('unsafe artifact path')
        if sha(directory/path) != digest:
            raise ValueError('artifact integrity')
    netlist = json.loads((directory/manifest['netlist']).read_text())
    if manifest['top'] not in netlist['modules']:
        raise ValueError('missing top')
    top = netlist['modules'][manifest['top']]
    if top['ports'] != manifest['ports']:
        raise ValueError('port contract')
    types = {c['type'] for c in top['cells'].values()}
    if types-set(manifest['cellTypes']):
        raise ValueError('cell library')
    return top


def qualify(tools, reset, target_reset):
    exported = Path(reset['directory'])
    meta = json.loads((exported/'export.json').read_text())
    top = meta['verilog']['top']
    directory = tools.work/'netlist'; directory.mkdir(exist_ok=True)
    files = [exported/'verilog'/f['path'] for f in meta['verilog']['files']]
    read = 'read_verilog -DSYNTHESIS '+ ' '.join(map(str, files))+'; '
    models = directory/'primitives'; models.mkdir(exist_ok=True)
    for name in ['cells_sim_ecp5.v', 'common_sim.vh', 'ccu2c_sim.vh', 'cells_ff.vh', 'cells_io.vh']:
        shutil.copy2(tools.root/'share/yosys/lattice'/name, models/name)
    library = {str(p.relative_to(directory)):sha(p) for p in sorted(models.iterdir())}
    results = []; controls = []
    for target in ['generic', 'ecp5']:
        selected = reset if target=='generic' else target_reset
        exported = Path(selected['directory']); meta=json.loads((exported/'export.json').read_text())
        top=meta['verilog']['top']
        read='read_verilog -DSYNTHESIS '+' '.join(str((exported/'verilog'/f['path']).relative_to(tools.work)) for f in meta['verilog']['files'])+'; '
        output = directory/(target+'.json')
        synthesis = f'synth -top {top} -flatten' if target=='generic' else f'synth_ecp5 -top {top} -noiopad -nobram -nolutram'
        tools.run('netlist-'+target+'-synthesis', 'yosys', ['-Q','-T','-p', read+synthesis+
            f'; check -assert; scc -expect 0; write_json {output}'])
        emitted=json.loads(output.read_text())
        netlist=emitted['modules'][top]
        # Package only the top; cell definitions are an explicit separate dependency.
        emitted['modules']={top:netlist}
        def portable_metadata(value):
            if isinstance(value,dict):
                return {k:(v.replace(str(tools.root),'<TOOLS>') if k=='src' and isinstance(v,str) else portable_metadata(v)) for k,v in value.items()}
            if isinstance(value,list):return [portable_metadata(v) for v in value]
            return value
        emitted=portable_metadata(emitted)
        output.write_text(json.dumps(emitted,indent=2)+'\n')
        cells = Counter(c['type'] for c in netlist['cells'].values())
        allowed = {'$_DFF_PN0_', '$_DFF_PP0_', '$_NOT_'} if target=='generic' else {'TRELLIS_FF', 'LUT4', '$scopeinfo'}
        if set(cells)-allowed:
            raise ValueError('unreviewed mapped cells: '+str(cells))
        # A fresh process reads only the handoff, with its explicit cell models.
        libraries = library if target=='ecp5' else {}
        manifest = dict(schema='book.netlist-handoff.v1',kind='generic-netlist' if target=='generic' else 'technology-bound-netlist',
            top=top,netlist=output.name,ports=netlist['ports'],cellTypes=sorted(allowed),
            sourceHashes=selected['identity']['sourceHashes'],modelHash=selected['identity']['modelHash'],
            files={output.name:sha(output),**libraries},sourceMapping='partial',placeAndRoute=False)
        admit(directory,manifest)
        (directory/(target+'-manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n')
        # Restore the cell definitions, not an RTL source, for structural checking.
        bind = '' if target=='generic' else f'read_verilog -lib -specify -I{models} {models/"cells_sim_ecp5.v"}; '
        tools.run('netlist-'+target+'-readback','yosys',['-Q','-T','-p',bind+
            f'read_json {output}; hierarchy -check -top {top}; check -assert; write_verilog -noattr {directory/(target+".v")}'])
        route = replay(tools,exported,selected['capture']['frames'],'netlist-'+target,
            verilog_files=[directory/(target+'.v')],top=top,
            extra=['-I'+str(models),models/'cells_sim_ecp5.v'] if target=='ecp5' else [])
        bad = copy.deepcopy(manifest); bad['files'][output.name]='0'*64
        try:admit(directory,bad)
        except ValueError as error:
            assert str(error)=='artifact integrity'; controls.append(target+'-corrupt-content')
        else:raise AssertionError('integrity control missed')
        # A self-consistent altered artifact must still fail cell admission.
        changed = json.loads(output.read_text())
        next(iter(changed['modules'][top]['cells'].values()))['type']='UNDECLARED_CELL'
        mutant=directory/(target+'-unknown.json');mutant.write_text(json.dumps(changed))
        bad=copy.deepcopy(manifest);bad['netlist']=mutant.name;bad['files']={mutant.name:sha(mutant),**libraries}
        try:admit(directory,bad)
        except ValueError as error:
            assert str(error)=='cell library';controls.append(target+'-unknown-cell')
        else:raise AssertionError('cell control missed')
        results.append(dict(target=target,kind=manifest['kind'],cells=dict(cells),routes=route,
            manifestSha256=sha(directory/(target+'-manifest.json')),library=libraries))
    return dict(id='EX-143',results=results,controls=controls,sourceMapping='partial',deviceActions=0,placeAndRoute=False)
