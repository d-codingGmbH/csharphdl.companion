"""Direct native MMIO-1/interconnect checks, including held-valid misuse."""
from reference import Device
from transport import values
from verify import require


def run_bus(native):
    widths={key:32 for key in ['Address','WriteData','MemoryReadData']};widths['Mask']=4
    for key in ['Clock','Reset','Valid','Write','MemoryReady','MemoryError','DeviceReady','DeviceError','Event']:widths[key]=1
    current={key:0 for key in widths};current.update(DeviceReady=1,MemoryReady=1)
    model=Device();checks=cycles=acceptances=0
    native.start({k:(v,widths[k]) for k,v in current.items()},model='Book.LP02.SystemBus')
    def equal(actual,expected,label):
        nonlocal checks
        checks+=1;require(actual==expected,f'bus standalone cycle={cycles} {label}: {actual!r} expected {expected!r}')
    def edge(**changes):
        nonlocal cycles,acceptances
        current.update(changes);current['Clock']=0
        native.step({k:(v,widths[k]) for k,v in current.items()})
        result=native.step({'Clock':(1,1)});p=values(result['pre']);q=values(result['post']);cycles+=1
        address=current['Address'];write=current['Write'];mask=current['Mask'];valid=current['Valid'];reset=current['Reset'];device=0x20000000<=address<=0x2000000f
        rom=0<=address<=0xffff;ram=0x10000000<=address<=0x1000ffff
        allowed_mask=mask in (1,2,4,8,3,12,15)
        allowed=address%4==0 and ((device and model.permitted(address,write,mask)) or ((ram or (rom and not write)) and allowed_mask))
        gate=not reset and valid and model.armed
        target_error=current['DeviceError'] if device else current['MemoryError']
        error=int(bool(gate and (not allowed or target_error)))
        available=address in (0x20000000,0x2000000c) or address==0x20000004 and not model.pending or address==0x20000008 and model.pending
        ready=int(bool(gate and (current['DeviceReady'] and (not allowed or target_error or available) if device else (not allowed or current['MemoryReady']))))
        equal(p['Ready'],ready,'ready');equal(p['Error'],error,'error');equal(p['Accepted'],ready,'acceptance')
        equal(p['MemoryValid'],int(bool(gate and (rom or ram) and allowed)),'target request gate')
        expected_input=bool(ready and not error and address==0x20000004 and write)
        expected_output=bool(ready and not error and address==0x20000008 and not write)
        equal(p['InputAccepted'],int(expected_input),'input transfer');equal(p['OutputAccepted'],int(expected_output),'output transfer')
        if ready and not error and not write and device:equal(p['ReadData'],model.read(address,mask),'pre-edge device read')
        model.edge(reset=reset,valid=valid,accepted=ready,error=error,address=address,write=write,mask=mask,data=current['WriteData'],event=current['Event'])
        equal(q['ArmedState'],int(model.armed),'rearm');equal(q['StationPending'],int(model.pending),'occupancy');equal(q['StationData'],model.data,'data hold');equal(q['Sticky'],model.sticky,'event priority')
        acceptances+=ready
        return p,q
    edge(Reset=1);edge(Reset=0,Valid=0,Event=1)
    edge(Valid=1,Address=0x2000000c,Mask=15,Event=0)
    edge();edge() # A held valid must never create a second acceptance.
    edge(Valid=0)
    edge(Valid=1,Write=1,Mask=1,WriteData=1,Event=1)
    edge(Valid=0,Event=0)
    edge(Valid=1,Event=0);edge(Valid=0)
    edge(Valid=1,Address=0x20000004,WriteData=0x35,Mask=1)
    edge();edge();edge(Valid=0)
    edge(Valid=1,WriteData=0x12);edge() # Full input stalls, including unchanged data.
    edge(Reset=1,DeviceReady=1);edge(Reset=0,Valid=0)
    edge(Valid=1,Write=0,Address=0x20000008);edge() # Empty output cannot invent data.
    edge(DeviceError=1,Event=1);edge(Valid=0,DeviceError=0,Event=0)
    edge(Valid=1,Address=0x10000000,Write=1,Mask=12,WriteData=0xcafe0000,MemoryReady=0,MemoryError=1)
    edge();edge(MemoryReady=1,MemoryError=0);edge(Valid=0)
    # All masks and directions at all four registers; reset aborts any stalled offer.
    for address in [0x20000000,0x20000004,0x20000008,0x2000000c]:
        for write in range(2):
            for mask in range(16):
                edge(Reset=1,Valid=0);edge(Reset=0,Event=1)
                edge(Valid=1,Address=address,Write=write,Mask=mask,WriteData=0x01010101,Event=0)
    for address,mask in [(0x22000000,1),(0x20000001,1),(0x10000000,0),(0x10000000,5),(0,15)]:
        edge(Reset=1,Valid=0);edge(Reset=0)
        edge(Valid=1,Address=address,Mask=mask,Write=1)
    native.call('finish')
    return dict(name='native-interconnect-MMIO-1',cycles=cycles,checks=checks,acceptances=acceptances)
