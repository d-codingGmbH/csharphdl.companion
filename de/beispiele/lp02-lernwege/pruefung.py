#!/usr/bin/env python3
"""EX-139: check a local bilingual learning-path atlas against book sources."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
ATLAS=Path(__file__).with_name('atlas.json')
EXPECTED={
    'beginner':('ch:bits','ch:boolean','ch:time-state','ch:teaching-project','ch:teaching-project-rtl',
                'ch:lp-architecture-depth','ch:rv32i-project-contract','ch:rv32i-datapath-alu',
                'ch:rv32i-decode-immediates','ch:rv32i-load-store','ch:rv32i-mmio-system',
                'ch:rv32i-system-program-trace','ch:rv32i-verification-oracles','ch:rv32i-eda-flow'),
    'migration':('ch:generate-structure-depth','ch:nine-state-logic-depth','ch:vhdl-migration',
                 'ch:verilog-migration','ch:migration-generate-values-depth','ch:csharp-hdl-capability-matrix'),
    'reference':('ch:csharp-hdl-capability-matrix','ch:rv32i-verification-oracles','ch:rv32i-eda-flow','ch:eda-reference'),
}

class Reject(Exception): pass

def require(condition,reason):
    if not condition: raise Reject(reason)

def bilingual(obj):
    return type(obj) is dict and set(obj)=={'de','en'} and all(type(obj[x]) is str and len(obj[x].strip())>=10 for x in ('de','en'))

def example_exists(ref):
    if type(ref) is not dict or set(ref)!={'id','readme'}: return False
    ident,rel=ref['id'],ref['readme']
    if type(ident) is not str or not re.fullmatch(r'EX-[0-9]{3}',ident) or type(rel) is not str: return False
    candidate=(ROOT/rel).resolve()
    if not candidate.is_relative_to((ROOT/'beispiele').resolve()) or candidate.name!='README.md' or not candidate.is_file(): return False
    line=candidate.read_text(encoding='utf8').splitlines()
    return bool(line and re.match(r'^#\s*'+re.escape(ident)+r'(?=\s|:|–|-)',line[0]))

def validate(atlas,catalog):
    require(type(atlas) is dict and atlas.get('schema')=='ex139-atlas-v1','atlas-schema')
    paths=atlas.get('paths'); require(type(paths) is list and len(paths)==3,'path-count')
    ids=[p.get('id') for p in paths]; require(ids==['beginner','migration','reference'],'path-ids')
    for path in paths:
        ident=path['id']
        require(bilingual(path.get('title')) and bilingual(path.get('rationale')),'path-language')
        require(path.get('order')==('lookup' if ident=='reference' else 'book'),'path-policy')
        if ident=='reference':
            require('absichtlich' in path['rationale']['de'].lower() and 'intentionally' in path['rationale']['en'].lower(),'lookup-rationale')
        steps=path.get('steps'); require(type(steps) is list and bool(steps),'steps')
        anchors=[]
        for item in steps:
            require(type(item) is dict and type(item.get('anchor')) is str and bilingual(item.get('goal')),'step-language')
            anchor=item['anchor']; anchors.append(anchor)
            in_de=anchor in catalog['de']; in_en=anchor in catalog['en']
            require(in_de or in_en,'unknown-or-unincluded-anchor')
            require(in_de and in_en,'missing-language-anchor')
            require(catalog['de'][anchor][2]==catalog['en'][anchor][2],'language-source-mismatch')
            if 'example' in item: require(example_exists(item['example']),'missing-example-or-id')
        wanted=EXPECTED[ident]
        require(set(wanted).issubset(set(anchors)),'missing-foundation')
        require(tuple(anchors)==wanted,'learning-order')
        if path['order']=='book':
            for lang in ('de','en'):
                locations=[catalog[lang][a][:2] for a in anchors]
                require(all(a<b for a,b in zip(locations,locations[1:])), 'book-order-'+lang)
        else:
            for lang in ('de','en'):
                locations=[catalog[lang][a][:2] for a in anchors]
                require(locations[0]>locations[1] and locations[1]<locations[2]<locations[3], 'lookup-book-order-'+lang)
    return True

def run():
    atlas=json.loads(ATLAS.read_text(encoding='utf8'))
    catalog=json.loads(ATLAS.with_name('chapters.json').read_text(encoding='utf8'))
    catalog={lang: {key: tuple(row) for key, row in rows.items()} for lang, rows in catalog.items()}
    validate(atlas,catalog)
    count=0
    def test(name,mutate,reason, catalog_override=None):
        nonlocal count
        changed=deepcopy(atlas); mutate(changed)
        try: validate(changed,catalog if catalog_override is None else catalog_override)
        except Reject as exc:
            require(str(exc)==reason,name+' wrong rejection: '+str(exc)); count+=1; return
        raise Reject(name+' was accepted')
    test('unknown anchor',lambda a:a['paths'][0]['steps'][0].update(anchor='ch:missing-never-defined'),'unknown-or-unincluded-anchor')
    absent={lang: {key: item for key, item in rows.items() if item[2]!='rv32i-eda-weg.tex'} for lang, rows in catalog.items()}
    test('chapter not included',lambda a:None,'unknown-or-unincluded-anchor',absent)
    one_lang=deepcopy(catalog); one_lang['en'].pop('ch:rv32i-project-contract')
    test('missing language anchor',lambda a:None,'missing-language-anchor',one_lang)
    test('missing bilingual goal',lambda a:a['paths'][0]['steps'][0]['goal'].update(en=''),'step-language')
    test('missing example',lambda a:a['paths'][0]['steps'][5]['example'].update(readme='beispiele/no-such-example/README.md'),'missing-example-or-id')
    test('wrong example ID',lambda a:a['paths'][0]['steps'][5]['example'].update(id='EX-999'),'missing-example-or-id')
    def reorder(a):
        steps=a['paths'][0]['steps']; steps[1],steps[2]=steps[2],steps[1]
    test('wrong learning order',reorder,'learning-order')
    test('missing foundation',lambda a:a['paths'][0]['steps'].pop(0),'missing-foundation')
    bad_book=deepcopy(catalog); bad_book['en']['ch:rv32i-mmio-system']=(0,0,'lp02-lp01-mmio.tex')
    test('changed book order',lambda a:None,'book-order-en',bad_book)
    wrong_jump=deepcopy(catalog); wrong_jump['en']['ch:eda-reference']=(0,0,'referenz-eda.tex')
    test('changed lookup jump',lambda a:None,'lookup-book-order-en',wrong_jump)
    test('missing jump explanation',lambda a:a['paths'][2]['rationale'].update(en='Return to relevant detail.'),'lookup-rationale')
    test('wrong jump mode',lambda a:a['paths'][2].update(order='book'),'path-policy')
    print(f'PASS EX-139: 3 bilingual paths, {sum(len(p["steps"]) for p in atlas["paths"])} fixed ordered steps, DE/EN included labels and README IDs; {count} actual mutants rejected')

if __name__=='__main__':
    try: run()
    except (Reject,OSError,ValueError,KeyError,TypeError) as exc:
        print('FAIL EX-139:',exc,file=sys.stderr); sys.exit(1)
