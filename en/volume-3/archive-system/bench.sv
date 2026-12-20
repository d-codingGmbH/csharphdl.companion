`timescale 1ns/1ps
module Bench #(parameter MODE = 0);
    reg fast=0, slow=0, reset=1;
    integer phase=3, fault=0, sent=0, releases=0, notices=0;
    reg [11:0] raw [0:3071];
    reg streaming=0;
    wire ready, bad_dma, bad_cpu, published;
    wire [31:0] message, inspected;
    wire inject = fault == 1 && dut.index == 71;
    Station #(.MODE(MODE)) dut(fast,slow,reset,streaming,inject,fault==2,
        raw[sent % 3072],8'd0,ready,bad_dma,bad_cpu,published,message,inspected);
    initial begin
        $readmemh("raw.hex",raw);
        if (!$value$plusargs("phase=%d",phase)) phase=3;
        if (!$value$plusargs("fault=%d",fault)) fault=0;
        #191 reset=0;
        #204 streaming=1;
        #525000 $fatal(1,"timeout");
    end
    initial begin #5; forever #5 fast = !fast; end
    initial begin #20; #(phase); forever #20 slow = !slow; end
    always @(posedge fast) if ($time >= 400) begin
        if (dut.launching && dut.in_ready !== 1) $fatal(1,"FIR busy");
        if (dut.take) begin
            if (sent % 1024 == 0) $display("START %0d %0d",$time-400,dut.bank);
            sent <= sent + 1;
            if (sent==3071) streaming <= 0;
        end
        if (dut.out_valid) $display("Y %0d %0d",$time-400,$signed(dut.y));
        if (dut.push && dut.busy && dut.owner==dut.bank) $fatal(1,"bank collision");
        if (dut.finish) $display("READY %0d %0d",$time-400,dut.bank);
        if (dut.dma_start) $display("DMA %0d %0d",$time-400,dut.owner);
        if (dut.dma_write) $display("W %0d %0d %08x",$time-400,dut.index,dut.dma_word);
        if ((MODE == 0 && dut.give) || dut.dma_release) $display("REQ %0d",$time-400);
        if (dut.reclaim) begin
            $display("FREE %0d",$time-400);
            releases <= releases+1;
            if (releases==2) begin
                #250;
                if (notices != 3 || sent != 3072 || releases != 3) $fatal(1,"count");
                $finish;
            end
        end
        if (bad_dma) begin
            #400;
            if (notices || releases || dut.active || !dut.busy || !bad_dma) $fatal(1,"DMA escaped");
            $display("FAULT DMA");
            $finish;
        end
    end
    // Retired is a registered observation. Read the settled value between edges.
    always @(negedge slow) if ($time >= 420 && dut.retired)
        $display("RET %0d %08x",$time-420,dut.retire_pc);
    integer k;
    always @(posedge slow) if ($time >= 400) begin
        if (dut.dispatch) $display("GO %0d",$time-400);
        if (dut.valid && !dut.complete) $display("WAIT %0d %08x",$time-400,dut.address);
        if (dut.complete) begin
            if (dut.mask !== 15) $fatal(1,"partial");
            $display("BUS %0d %08x %0d %08x %08x",$time-400,dut.pc,dut.writing,
                dut.address,dut.writing ? dut.write_data : dut.payload);
        end
        if (published) begin
            $display("NOTICE %0d %08x",$time-400,message);
            for (k=0;k<144;k=k+1) $display("RAM %0d %08x",k,dut.target[k]);
            notices <= notices + 1;
        end
        if (bad_cpu) begin
            #400;
            if (notices || releases || !dut.busy || !bad_cpu) $fatal(1,"CPU escaped");
            $display("FAULT CPU");
            $finish;
        end
    end
endmodule
