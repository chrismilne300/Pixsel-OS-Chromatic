// SPDX-License-Identifier: GPL-3.0-or-later
// Pixsel Studios CHR-R71, 2026-12-31.
// Reuses the two-byte framing, PING complement, FLUSH, and firmware-info
// indexing convention from Fred Emmott's GPLv3 Chromatic FlashGBX.
// Deliberately NOT FlashGBX compatible: no cartridge-facing ports or commands.
module cartio_top #(
    parameter integer PARTIAL_TIMEOUT_CYCLES = 60_000_000
)(
    input  wire clk,
    input  wire reset,
    output wire rx_ready,
    input  wire rx_valid,
    input  wire [7:0] rx_data,
    output reg tx_flush = 1'b0,
    output reg tx_valid = 1'b0,
    output reg [7:0] tx_data = 8'd0
);
    // The existing transport pops one committed byte only when ready.
    // Top-level transport reserves space for the registered response before pop.
    assign rx_ready = !reset;

    localparam [7:0] PING = 8'd1, FLUSH = 8'd3, GET_FW_INFO = 8'd16;
    localparam integer TIMEOUT_WIDTH = $clog2(PARTIAL_TIMEOUT_CYCLES+1);
    reg waiting_arg = 1'b0;
    reg [7:0] opcode = 8'd0;
    reg [TIMEOUT_WIDTH-1:0] remaining = 0;

    // Length first, then a unique literal. Not an upstream version blob:
    // a general FlashGBX client must not treat the identity as a supported FW.
    function [7:0] identity_byte(input [7:0] index);
        case(index)
            8'd0:  identity_byte = 8'd14;
            8'd1:  identity_byte = "P";
            8'd2:  identity_byte = "I";
            8'd3:  identity_byte = "X";
            8'd4:  identity_byte = "S";
            8'd5:  identity_byte = "E";
            8'd6:  identity_byte = "L";
            8'd7:  identity_byte = "-";
            8'd8:  identity_byte = "R";
            8'd9:  identity_byte = "7";
            8'd10: identity_byte = "1";
            8'd11: identity_byte = "-";
            8'd12: identity_byte = "I";
            8'd13: identity_byte = "D";
            default: identity_byte = 8'd0;
        endcase
    endfunction

    always @(posedge clk) begin
        tx_valid <= 1'b0;
        tx_flush <= 1'b0;
        tx_data <= 8'd0;
        if (reset) begin
            waiting_arg <= 1'b0;
            opcode <= 8'd0;
            remaining <= 0;
        end else if (rx_valid) begin
            if (!waiting_arg) begin
                opcode <= rx_data;
                waiting_arg <= 1'b1;
                remaining <= PARTIAL_TIMEOUT_CYCLES;
            end else begin
                waiting_arg <= 1'b0;
                opcode <= 8'd0;
                remaining <= 0;
                case (opcode)
                    PING: begin
                        tx_valid <= 1'b1;
                        tx_data <= ~rx_data;
                    end
                    FLUSH: tx_flush <= 1'b1;
                    GET_FW_INFO: if (rx_data < 8'd14) begin
                        tx_valid <= 1'b1;
                        tx_data <= identity_byte(rx_data);
                    end
                    default: ; // NOP, BYE, and every unsupported opcode silently discarded
                endcase
            end
        end else if (waiting_arg) begin
            if (remaining <= 1) begin
                waiting_arg <= 1'b0;
                opcode <= 8'd0;
                remaining <= 0;
            end else remaining <= remaining - 1'b1;
        end
    end
endmodule
