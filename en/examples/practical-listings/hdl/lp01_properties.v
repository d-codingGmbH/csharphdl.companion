// Cycle abstraction: one canonical positive edge per solver step, binary inputs.
module book_formal(input wire Clock,Reset,InValid,OutReady,input wire [7:0] InData);
wire InReady,OutValid;wire [7:0] OutData;
book_dut dut(Clock,Reset,InValid,OutReady,InData,InReady,OutValid,OutData);
reg past_valid=0;
always @(posedge Clock)begin
  past_valid<=1;
  if(!past_valid) assume(Reset);
`ifdef VACUOUS
  assume(!InValid);
`endif
  assert(InReady==(!OutValid||OutReady));
  if(past_valid)begin
    if($past(Reset)) assert(!OutValid);
    else if($past(InValid&&InReady))begin
      assert(OutValid);
      assert(OutData==(8'd255-$past(InData)));
    end else if($past(OutValid&&!OutReady))begin
      assert(OutValid);assert(OutData==$past(OutData));
    end else assert(!OutValid);
  end
`ifdef CONSISTENCY
  cover(past_valid);
`elsif ACTIVATION
  cover(past_valid&&!Reset&&InValid&&InReady);
`else
  cover(past_valid&&!Reset&&InValid&&InReady);
  cover(past_valid&&!Reset&&OutValid&&!OutReady);
  cover(past_valid&&!Reset&&OutValid&&OutReady&&InValid);
`endif
end
endmodule
