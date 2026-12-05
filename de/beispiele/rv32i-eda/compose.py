"""Compose genuine SDK leaf exports using only verified full-model IR connections."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def digest(data):return hashlib.sha256(data).hexdigest()

def normalized_leaf(root,instance):
    ids={n.get('id'):n.tag+'|'+n.get('key') for n in root.iter() if n.get('id') and n.get('key')}
    def node(n):
        attrs={k:('$leaf' if k=='instance' else ids.get(v,v)) for k,v in n.attrib.items()}
        children=[node(c) for c in n]
        if n.tag=='locals':children.sort(key=lambda c:json.dumps(c,sort_keys=True))
        return [n.tag,attrs,children]
    result={}
    for section in ['storage','expressions','processes']:
        result[section]=sorted([node(n) for n in root.find(section) if n.get('instance')==instance],key=lambda c:json.dumps(c,sort_keys=True))
    return result


def compose(work,components):
    work=Path(work);root=ET.parse(work/'full/model.xml').getroot()
    reports={k:json.loads((work/k/'export-results.json').read_text()) for k in components}
    instances={n.get('instance'):n for n in root.find('instances')};storages={n.get('id'):n for n in root.find('storage')}
    paths=set(instances);containers={p for p in paths if any(q.startswith(p+'/') for q in paths)}
    leaves=paths-containers;mapping={}
    for path in leaves:
        name=instances[path].get('key').removeprefix('global::');matches=[k for k,c in components.items() if c['model']==name]
        if len(matches)!=1:raise ValueError('Leaf configuration missing/ambiguous: '+name)
        mapping[path]=matches[0]
    for section in ['processes','expressions']:
        if any(n.get('instance') in containers for n in root.find(section)):raise ValueError('Container contains behavior; structural composition forbidden')
    if any(s.get('instance') in containers and s.get('kind') not in ['Input','Output'] for s in storages.values()):raise ValueError('Container has private state')
    normalized={}
    for path,key in mapping.items():
        sub=ET.parse(work/key/'model.xml').getroot()
        if len(sub.find('instances'))!=1:raise ValueError('Exported component is not a leaf')
        a=normalized_leaf(root,path);b=normalized_leaf(sub,'top')
        if a!=b:raise ValueError('Full and separately elaborated leaf differ: '+path)
        normalized[path]=digest(json.dumps(a,sort_keys=True).encode())
        for lang in ['verilog','vhdl']:
            if reports[key][lang]['status']!='Exported':raise ValueError('Incomplete leaf export: '+key+'/'+lang)
    parent={key:key for key in storages}
    def find(a):
        while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
        return a
    def union(a,b):
        if a not in parent or b not in parent:raise ValueError('Unknown connection storage')
        if storages[a].find('type').attrib!=storages[b].find('type').attrib:raise ValueError('Connection type mismatch')
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    connections=list(root.find('connections'))
    for n in connections:union(n.get('from'),n.get('to'))
    ports=[s for s in storages.values() if s.get('kind') in ['Input','Output']]
    groups={}
    for s in ports:groups.setdefault(find(s.get('id')),[]).append(s)
    names={key:'net_'+key[:20] for key in groups}
    root_ports=sorted([s for s in ports if s.get('instance')=='top'],key=lambda s:s.get('key'))
    def short(s):return s.get('key').split('.')[-1]
    def width(s):return int(s.find('type').get('width'))
    def vector(s):return s.find('type').get('domain')=='Bits4'
    for key,group in groups.items():
        drivers=[s for s in group if (s.get('instance')=='top' and s.get('kind')=='Input') or (s.get('instance') in leaves and s.get('kind')=='Output')]
        if len(drivers)!=1:raise ValueError('Expected exactly one structural driver: '+str([(s.get('key'),s.get('instance')) for s in group]))
    def vtype(s):return ('['+str(width(s)-1)+':0] ') if vector(s) else ''
    def htype(s):return 'std_ulogic_vector('+str(width(s)-1)+' downto 0)' if vector(s) else 'std_ulogic'
    verilog=['`default_nettype none','module book_rv32i(', ',\n'.join('  '+('input' if s.get('kind')=='Input' else 'output')+' wire '+vtype(s)+short(s) for s in root_ports),');']
    vhdl=['library ieee;use ieee.std_logic_1164.all;','entity book_rv32i is generic(chdl_m17_synthesis:boolean:=false); port(', ';\n'.join('  '+short(s)+': '+('in' if s.get('kind')=='Input' else 'out')+' '+htype(s) for s in root_ports),');end entity;','architecture structural of book_rv32i is']
    for key,group in sorted(groups.items()):
        verilog.append('wire '+vtype(group[0])+names[key]+';');vhdl.append('signal '+names[key]+': '+htype(group[0])+" := "+("(others=>'X')" if vector(group[0]) else "'X'")+';')
    vhdl.append('begin')
    for s in root_ports:
        net=names[find(s.get('id'))];name=short(s)
        a,b=(net,name) if s.get('kind')=='Input' else (name,net)
        verilog.append('assign '+a+' = '+b+';');vhdl.append(a+' <= '+b+';')
    bindings=[]
    for path,key in sorted(mapping.items()):
        instance='u_'+key;members=sorted([s for s in ports if s.get('instance')==path],key=short)
        ports_by_lang={lang:json.loads((work/key/lang/'ports.json').read_text()) for lang in ['verilog','vhdl']}
        for lang,pp in ports_by_lang.items():
            if set(pp)!={short(s) for s in members}:raise ValueError('Leaf port closure mismatch')
        verilog.append(reports[key]['verilog']['top']+' '+instance+' (\n'+',\n'.join('  .'+ports_by_lang['verilog'][short(s)]['name']+'('+names[find(s.get('id'))]+')' for s in members)+'\n);')
        vhdl.append(instance+':entity work.'+reports[key]['vhdl']['top']+' generic map(chdl_m17_synthesis=>chdl_m17_synthesis) port map(\n'+',\n'.join('  '+ports_by_lang['vhdl'][short(s)]['name']+'=>'+names[find(s.get('id'))] for s in members)+'\n);')
        bindings.append(dict(instance=path,component=key,ports={short(s):names[find(s.get('id'))] for s in members}))
    verilog+=['endmodule','`default_nettype wire'];vhdl+=['end architecture;']
    out=work/'composed';out.mkdir(exist_ok=True)
    (out/'system.v').write_text('\n'.join(verilog)+'\n');(out/'system.vhd').write_text('\n'.join(vhdl)+'\n')
    files={lang:[] for lang in ['verilog','vhdl']}
    for lang in files:
        seen={}
        for key in sorted(components):
            for f in reports[key][lang]['files']:
                p=work/key/lang/f['path'];data=p.read_bytes()
                if digest(data)!=f['sha256']:raise ValueError('Export bytes changed')
                if f['path'] in seen:
                    if seen[f['path']]!=f['sha256']:raise ValueError('Conflicting generated filename')
                    continue
                seen[f['path']]=f['sha256'];files[lang].append(str(p.relative_to(work)))
        files[lang].sort(key=lambda x: (0 if x.endswith('/chdl_rules.vhd') else 1 if x.endswith('/chdl_m15_rules.vhd') else 2,x))
        files[lang].append('composed/system.'+('v' if lang=='verilog' else 'vhd'))
    report=dict(schema='book.rv32i.hierarchical-export.v1',fullModelHash=digest((work/'full/model.xml').read_bytes()),normalizedLeafHashes=normalized,connectionCount=len(connections),netCount=len(groups),bindings=bindings,files=files,
        wrapperHashes={n:digest((out/n).read_bytes()) for n in ['system.v','system.vhd']})
    (out/'composition.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
    here=Path(__file__).resolve().parent
    r=compose(here/'.work',json.loads((here/'components.json').read_text()));print('PASS',len(r['bindings']),'identical leaves;',r['connectionCount'],'native connections;',r['netCount'],'single-driver nets')
