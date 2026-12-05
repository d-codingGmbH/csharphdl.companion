// EX-022: illustrative combinational IP, interface contract is 8 bits.
module xor8_verilog(input wire [7:0] x, output wire [7:0] y);
  assign y = x ^ 8'hFF;
endmodule
