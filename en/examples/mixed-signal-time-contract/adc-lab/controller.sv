`timescale 1fs/1fs
module controller(input wire clk, input wire signed [22:0] input_uv,
                  output reg sense = 0, output reg control = 0);
    wire signed [22:0] limited_uv = input_uv < 0 ? 23'sd0 :
                                    input_uv > 750000 ? 23'sd750000 : input_uv;

    always @(posedge clk) begin
        if (limited_uv >= 500000) sense <= 1;
        else if (limited_uv <= 400000) sense <= 0;
        control <= sense;
    end
endmodule

module bench;
    reg clk = 0;
    reg signed [22:0] input_uv = 0;
    wire sense, control;
    controller dut(clk, input_uv, sense, control);
    integer samples, i, value;
    time edge_fs;

    initial begin
        samples = $fopen("input-uv.txt", "r");
        if (!samples) $fatal(1, "input-uv.txt");
        for (i = 1; i <= 8; i = i + 1) begin
            edge_fs = i * 10000000;
            if (i == 1 && $test$plusargs("EARLY")) edge_fs = edge_fs - 1;
            if (i < 8) begin
                if ($fscanf(samples, "%d", value) != 1) $fatal(1, "missing input");
                input_uv = value;
            end
            #(edge_fs - $time) clk = 1;
            $strobe("EDGE %0d %0d %b %b", i, $time, sense, control);
            #1 clk = 0;
        end
        $fclose(samples);
        $finish;
    end
endmodule
