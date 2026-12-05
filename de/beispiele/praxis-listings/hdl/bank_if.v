module bank_if #(parameter N=2,MODE=0)(input wire [0:0] Clock,Reset,input wire [3:0] Enable,input wire [31:0] Data,output wire [31:0] Output);
initial if(N<0||N>4||MODE<0||MODE>1)$fatal(1,"invalid configuration");
genvar i;generate for(i=0;i<N;i=i+1)begin:lanes
if(MODE==0)begin:copy_choice
copy_lane lane(Clock[0],Reset[0],Enable[i],Data[8*i+7:8*i],Output[8*i+7:8*i]);
end else if(MODE==1)begin:invert_choice
invert_lane lane(Clock[0],Reset[0],Enable[i],Data[8*i+7:8*i],Output[8*i+7:8*i]);
end else begin:invalid_choice initial $fatal(1,"invalid MODE");end
end
for(i=N;i<4;i=i+1)begin:inactive assign Output[8*i+7:8*i]=8'h00;end
endgenerate
endmodule
