module elastic_buffer (
    input  logic       clk,
    input  logic       rst,
    input  logic       in_valid,
    output logic       in_ready,
    input  logic [7:0] in_data,
    output logic       out_valid,
    input  logic       out_ready,
    output logic [7:0] out_data
);

    logic push;
    logic pop;

    assign in_ready = !out_valid || out_ready;
    assign push = in_valid && in_ready;
    assign pop = out_valid && out_ready;

    always_ff @(posedge clk) begin
        if (rst) begin
            out_valid <= 1'b0;
            out_data <= '0;
        end else begin
            if (push) begin
                out_valid <= 1'b1;
                out_data <= in_data;
            end
            if (pop)
                out_valid <= 1'b0;
        end
    end
endmodule
