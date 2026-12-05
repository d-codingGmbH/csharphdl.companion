// EX-024: illustrative SystemVerilog; this source is not executed by host tests.
module pipeline_sv (
    input  logic       clk,
    input  logic       reset,
    input  logic [7:0] x,
    output logic [7:0] y
);
    logic [7:0] q;

    always_ff @(posedge clk) begin
        if (reset) begin
            q <= 8'h00;
            y <= 8'h00;
        end else begin
            q <= x ^ 8'hFF;
            y <= q;
        end
    end
endmodule
