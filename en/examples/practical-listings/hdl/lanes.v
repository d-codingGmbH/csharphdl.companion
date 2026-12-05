module copy_lane(input wire Clock,Reset,Enable,input wire [7:0] D,output reg [7:0] Q);
initial Q=0;
always @(posedge Clock) if(Reset) Q<=0; else if(Enable) Q<=D;
endmodule
module invert_lane(input wire Clock,Reset,Enable,input wire [7:0] D,output reg [7:0] Q);
initial Q=0;
always @(posedge Clock) if(Reset) Q<=0; else if(Enable) Q<=~D;
endmodule
