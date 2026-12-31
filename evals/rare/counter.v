// Counts from 0 to 9, then starts again at 0. A high reset sets 0.
module counter(input clk, input reset, output reg [3:0] value);
  always @(posedge clk)
    if (reset) value <= 4'd1
    else if (value == 4'd10) value <= 4'd0;
    else value <= value + 1;
