// EX-222-D2. Synthesizable integration of three unmodified C# HDL exports.
// A common reset must cover both domains. Deassertion is local to each clock.
`default_nettype none
module Station #(parameter MODE = 0) (
    input wire Fast, Slow, Reset, Offer, DmaError, NoticeError,
    input wire [11:0] Sample,
    input wire [7:0] Probe,
    output wire Ready, DmaFault, CpuFault, Published,
    output wire [31:0] Message, ProbeWord
);
    localparam COPY = MODE == 0;
    localparam PING = MODE == 2;
    reg [1:0] fr, sr;
    always @(posedge Fast) fr <= Reset ? 2'b11 : {fr[0],1'b0};
    always @(posedge Slow) sr <= Reset ? 2'b11 : {sr[0],1'b0};
    wire rf = fr[1], rs = sr[1];

    // The only control crossings are a request toggle and its acknowledgement.
    // There is at most one outstanding transaction. Never sample stage one.
    reg request, ack;
    (* async_reg = "true", keep = 1 *) reg rq1, rq2, ak1, ak2;
    always @(posedge Slow) begin
        rq1 <= rs ? 0 : request;
        rq2 <= rs ? 0 : rq1;
    end
    always @(posedge Fast) begin
        ak1 <= rf ? 0 : ack;
        ak2 <= rf ? 0 : ak1;
    end

    // Four histories. The FIR needs its 16 operands for eight fast cycles.
    reg [11:0] history [0:63];
    reg [11:0] window [0:15];
    reg [9:0] received, delivered;
    reg [3:0] gap;
    reg launching, drain, summarizing;
    reg [3:0] field;
    reg bank, owner, busy, pending, announced;
    wire finish = summarizing && field == 15;
    wire reclaim = announced && ak2 == request;
    wire free_slot = !busy || (PING && bank != owner);
    assign Ready = !rf && !drain && !summarizing && !pending && free_slot && gap == 0;
    wire take = Ready && Offer;
    wire signed [11:0] y;
    wire out_valid, in_ready;
    FirF filter(.Clock(Fast), .Reset(rf), .Advance(1'b1), .InValid(launching),
                .InReady(in_ready), .OutValid(out_valid), .Value(y),
                .X0(window[0]), .X1(window[1]), .X2(window[2]), .X3(window[3]),
                .X4(window[4]), .X5(window[5]), .X6(window[6]), .X7(window[7]),
                .X8(window[8]), .X9(window[9]), .X10(window[10]), .X11(window[11]),
                .X12(window[12]), .X13(window[13]), .X14(window[14]), .X15(window[15]),
                .H0(8'd1), .H1(8'd2), .H2(8'd3), .H3(8'd4),
                .H4(8'd5), .H5(8'd6), .H6(8'd7), .H7(8'd8),
                .H8(8'd8), .H9(8'd7), .H10(8'd6), .H11(8'd5),
                .H12(8'd4), .H13(8'd3), .H14(8'd2), .H15(8'd1));
    integer h;
    wire [5:0] lane_base = {received[1:0],4'b0};
    always @(posedge Fast) begin
        if (rf) begin
            received <= 0;
            gap <= 0;
            launching <= 0;
            drain <= 0;
        end else begin
            launching <= take;
            if (gap != 0) gap <= gap - 1;
            if (finish) drain <= 0;
            if (take) begin
                gap <= 9;
                received <= received + 1;
                if (received == 1023) drain <= 1;
                window[0] <= Sample;
                history[lane_base] <= Sample;
                for (h=1; h<16; h=h+1) begin
                    window[h] <= received < 4 ? 0 : history[lane_base+h-1];
                    history[lane_base+h] <= received < 4 ? 0 : history[lane_base+h-1];
                end
            end
        end
    end

    wire retain = out_valid && delivered[3:2] == 3;
    wire [1:0] lane = delivered[1:0];
    wire signed [15:0] sample16 = {{4{y[11]}},y};
    wire signed [23:0] square = y * y;
    reg signed [31:0] low [0:3], high [0:3], total [0:3];
    reg [31:0] energy [0:3];
    wire first = delivered < 16;
    // Retiming only the square is safe because energy is the fourth summary word.
    reg [23:0] power_q;
    reg [1:0] channel_q;
    reg enable_q, first_q;
    always @(posedge Fast) begin
        enable_q <= !rf && retain;
        channel_q <= lane;
        first_q <= first;
        power_q <= square;
        if (!rf && enable_q)
            energy[channel_q] <= first_q ? power_q : energy[channel_q] + power_q;
    end
    reg [15:0] halfword;
    always @(posedge Fast) begin
        if (rf) begin
            delivered <= 0;
            summarizing <= 0;
            field <= 0;
        end else begin
            if (out_valid) delivered <= delivered + 1;
            if (retain) begin
                halfword <= sample16;
                if (first || y < low[lane]) low[lane] <= y;
                if (first || y > high[lane]) high[lane] <= y;
                total[lane] <= first ? $signed(y) : total[lane] + $signed(y);
                if (delivered == 1023) summarizing <= 1;
            end
            if (summarizing) begin
                field <= field + 1;
                if (finish) summarizing <= 0;
            end
        end
    end
    reg [31:0] statistic;
    always @* begin
        case (field[1:0])
            0: statistic = low[field[3:2]];
            1: statistic = high[field[3:2]];
            2: statistic = total[field[3:2]];
            3: statistic = energy[field[3:2]];
        endcase
    end
    wire push = summarizing || (retain && lane[0]);
    wire [7:0] pos = summarizing ? {4'h8,field} : {1'b0,delivered[9:4],lane[1]};
    wire [31:0] packed_word = summarizing ? statistic : {sample16,halfword};
    wire [7:0] index;
    wire [31:0] dma_word;
    wire dma_start, dma_valid, dma_release, dma_ready;
    reg start, grant;
    wire available = !busy || reclaim;
    wire give = (finish || pending) && available;
    always @(posedge Fast) begin
        if (rf) begin
            bank <= 0;
            owner <= 0;
            pending <= 0;
            busy <= 0;
            start <= 0;
            grant <= 0;
            announced <= 0;
            request <= 0;
        end else begin
            if (reclaim) begin
                announced <= 0;
                busy <= 0;
            end
            if (finish && !available) pending <= 1;
            if (give) begin
                owner <= bank;
                bank <= PING && !bank;
                busy <= 1;
                pending <= 0;
                start <= !COPY;
            end
            if (dma_start) start <= 0;
            grant <= dma_valid && !grant;
            if ((COPY && give) || dma_release) begin
                request <= ~request;
                announced <= 1;
            end
        end
    end
    wire dma_write = dma_valid && grant && !DmaError;
    wire [31:0] source_data;
    generate if (!COPY) begin : mover
        wire start_ok;
        assign dma_start = start && start_ok;
        ArchiveDma dma(.Clock(Fast), .Reset(rf), .StartValid(start), .Full(1'b0),
            .StartReady(start_ok), .WriteReady(grant), .WriteError(DmaError),
            .SourceData(source_data), .Visible(1'b1), .WordIndex(index),
            .WriteValid(dma_valid), .WriteData(dma_word), .Release(dma_release), .Fault(DmaFault));
    end else begin
        assign {dma_start,dma_valid,dma_release,DmaFault,index,dma_word} = 44'b0;
    end endgenerate

    // A CPU copy uses a dual-clock source and a local target.
    // DMA uses a local source and a dual-clock target. Enable reads only under ownership.
    wire [31:0] address, write_data, pc, ip, retire_pc;
    wire [3:0] mask;
    wire valid, writing, retired, trapped;
    reg active, seen, failed, closing;
    wire dispatch = !active && !failed && rq2 != seen;
    wire notice = address[11:0] == 12'h700;
    wire is_source = !address[10];
    reg [3:0] wait_count;
    wire [3:0] budget = notice ? 9 : writing ? 0 : is_source ? 1 : 2;
    wire complete = valid && wait_count == budget;
    wire response = complete && writing && notice;
    wire store = complete && writing && !notice;
    assign Published = response && !NoticeError;
    assign Message = write_data;
    assign CpuFault = failed;
    always @(posedge Slow) begin
        if (rs) begin
            seen <= 0;
            ack <= 0;
            active <= 0;
            failed <= 0;
            closing <= 0;
            wait_count <= 0;
        end else begin
            wait_count <= (!valid || complete) ? 0 : wait_count + 1;
            if (dispatch) begin
                seen <= rq2;
                active <= 1;
            end
            if (Published) begin
                ack <= seen;
                closing <= 1;
            end
            if (closing) begin
                closing <= 0;
                active <= 0;
            end
            if (trapped && active) failed <= 1;
        end
    end

    (* ram_style="block" *) reg [31:0] source [0:(PING ? 511 : 255)];
    (* ram_style="block" *) reg [31:0] target [0:255];
    always @(posedge Fast) if (push) source[{bank,pos}] <= packed_word;
    wire [7:0] rd = active && valid ? address[9:2] : Probe;
    reg [31:0] src_q, dst_q;
    assign source_data = src_q;
    generate if (COPY) begin
        always @(posedge Slow) begin
            if (active && valid && !writing && is_source) src_q <= source[rd];
            if (store) target[address[9:2]] <= write_data;
        end
    end else begin
        always @(posedge Fast) begin
            if (dma_valid) src_q <= source[{owner,index}];
            if (dma_write) target[index] <= dma_word;
        end
    end endgenerate
    always @(posedge Slow) if (active && !closing && (!valid || (!writing && !is_source))) dst_q <= target[rd];
    assign ProbeWord = dst_q;

    reg [31:0] rom [0:320];
    initial begin
        if (COPY) $readmemh("copy.hex",rom,0,320);
        else $readmemh("check.hex",rom,0,32);
    end
    wire [31:0] insn = rom[ip[10:2]];
    wire [31:0] payload = COPY && is_source ? src_q : dst_q;
    book_rv32i cpu(.Clock(Slow), .Reset(rs || !active), .FetchAddress(ip),
        .FetchReady(1'b1), .FetchError(1'b0), .FetchData(insn),
        .DeviceReady(1'b1), .DeviceError(1'b0), .Event(1'b0),
        .MemoryAddress(address), .MemoryValid(valid), .MemoryWrite(writing),
        .MemoryWriteData(write_data), .MemoryMask(mask), .MemoryReadData(payload),
        .MemoryReady(complete), .MemoryError(response && NoticeError),
        .PC(pc), .Retired(retired), .RetirePC(retire_pc), .TrapValid(trapped));
endmodule
`default_nettype wire
