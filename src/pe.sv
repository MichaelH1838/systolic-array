//------------------------------------------------------------
// Module:      pe
// Author:      Michael Harrington
// Date:        2026-12-29
// Description: One processing element (PE) of the systolic array.
//              Multiplies a_in * b_in, adds it to a running sum,
//              and passes a and b on to the neighboring PEs.
//------------------------------------------------------------

module pe #(
    parameter int N = 2,
    parameter int DATA_W = 4,
    localparam int ACC_W = 2 * DATA_W + $clog2(N)
) (
    input logic clk,
    input logic rst_n,
    input logic clear,
    input logic signed [DATA_W-1:0]a_in,
    input logic signed [DATA_W-1:0]b_in,
    
    output logic signed [DATA_W-1:0]a_out,
    output logic signed [DATA_W-1:0]b_out,
    output logic signed [ACC_W-1:0]acc
);

always_ff @(posedge clk) begin
    if (!rst_n) begin
        a_out<=0;
        b_out<=0;
        acc<=0;
    end else if (clear) begin
        a_out <= a_in;
        b_out <= b_in;
        acc <= a_in * b_in;
    end else begin
        a_out <= a_in;
        b_out <= b_in;
        acc <= acc + (a_in * b_in);
    end
end
endmodule 
