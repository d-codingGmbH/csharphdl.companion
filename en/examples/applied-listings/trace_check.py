"""Independent exact-value assertions for the mixed recording in EX-144."""
from fractions import Fraction


def rational(value):
    return Fraction(int(value['numerator']),int(value['denominator']))


def verify(result):
    pages=result['pages']
    assert len(pages)==5 and result['originalCount']==9
    points=[p for page in pages for p in page['originals']]
    assert len(points)==9 and all(p['origin']=='Original' for p in points)
    volts=[p for p in points if p['address']['key']['signalId']=='voltage']
    assert [rational(p['originalValue']) for p in volts]==list(map(Fraction,[524287,524288,524289]))
    assert [rational(p['displayValue']) for p in volts]==[Fraction(v,1000) for v in [524287,524288,524289]]
    measure=result['measurement']
    assert measure['exact'] and measure['origin']=='Original'
    assert measure['signedTimeDeltaFs']=='20000000'
    assert rational(measure['signedValueDelta'])==Fraction(1,500)
    interpolation=result['interpolated']['interpolation']
    assert interpolation['origin']=='Interpolated' and interpolation['method']=='Linear'
    assert rational(interpolation['value'])==Fraction(41943,80)
    reduction=result['reduced']['reduction']
    assert reduction['originalPointCount']==9 and reduction['retainedPointCount']==8
    assert sum(a['key']['signalId'] in ['Code','Control'] for a in reduction['addresses'])==6
    for name,wanted in [('Code',['01111111','10000000','10000000']),('Control',['0','1','1'])]:
        assert [p['bits'] for p in points if p['address']['key']['signalId']==name]==wanted
    assert min(int(p['address']['timeFs']) for p in points)>2**53
    assert len(result['controls'])==4
    assert result['currentSourceVerified'] and not result['implicitSimulation'] and result['deviceActions']==0
    return True
