`timescale 1ns/1ps
module tb;
    logic clk = 0;
    logic rst = 1;
    logic in_valid = 0;
    logic in_ready;
    logic [7:0] in_data = 0;
    logic out_valid;
    logic out_ready = 0;
    logic [7:0] out_data;

    elastic_buffer dut (.*);
    always #5 clk = ~clk;

    logic occupied = 0;
    logic [7:0] pending;
    int cycles = 0;
    int trace_index;
    int step;

    task automatic cycle(
        input logic reset,
        input logic offer,
        input logic ready,
        input logic [7:0] data,
        input string label
    );
        @(negedge clk);
        rst = reset;
        in_valid = offer;
        in_data = data;
        out_ready = ready;
        @(posedge clk);
        cycles++;
        if (reset) begin
            occupied = 0;
        end else begin
            if (in_ready !== (!occupied || ready))
                $fatal(1, "%s: incorrect input readiness", label);
            if (out_valid !== occupied || (occupied && out_data !== pending))
                $fatal(1, "%s: incorrect pre-edge output", label);

            if (occupied && ready)
                occupied = 0;
            if (offer && in_ready) begin
                occupied = 1;
                pending = data;
            end
        end
        #1;
        if (out_valid !== occupied)
            $fatal(1, "%s: occupancy mismatch", label);
        if (occupied && out_data !== pending)
            $fatal(1, "%s: payload mismatch", label);
    endtask

    initial begin
        cycle(1, 0, 0, 0, "reset");
        cycle(0, 1, 0, 8'hA1, "enqueue A1");
        cycle(0, 1, 1, 8'hB2, "simultaneous replacement");
        cycle(0, 0, 0, 0, "stall B2");
        cycle(0, 0, 1, 0, "drain B2");
        cycle(0, 1, 0, 8'hC3, "enqueue before reset");
        cycle(1, 1, 1, 8'hD4, "reset while occupied");

        for (trace_index = 0; trace_index < 1024; trace_index++) begin
            cycle(1, 0, 0, 0, "trace reset");
            for (step = 0; step < 5; step++)
                cycle(0, trace_index[2*step], trace_index[2*step+1],
                      8'(trace_index + 29*step),
                      $sformatf("trace %0d step %0d", trace_index, step));
            cycle(0, 0, 1, 0, "trace drain");
        end
        $display("PASS: %0d checked cycles across directed cases and 1024 traces", cycles);
        $finish;
    end
endmodule
