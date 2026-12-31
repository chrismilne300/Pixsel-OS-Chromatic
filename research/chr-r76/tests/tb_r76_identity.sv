`timescale 1ns/1ps
module tb_r67;
reg clk=0;
always #5 clk=~clk;
reg hclk=0;
always #7 hclk=~hclk;
reg reset=1, lock_o=0, version_detect=0;
reg rx_valid=0;
reg [7:0] rx_data=0;
wire rx_ready, tx_flush, tx_valid;
wire [7:0] tx_data;
wire [15:0] addr;
wire [7:0] data;
wire rst_pin,cart_clk,cs,rd,wr,dir,oe,pwr,ready;
reg audio_stim=0; wire audio_pin=audio_stim;
always #11 audio_stim=~audio_stim;
wire [7:0] core_data;
cartio_top #(.PARTIAL_TIMEOUT_CYCLES(8)) dut(.clk(clk),.reset(reset),.rx_ready(rx_ready),.rx_valid(rx_valid),.rx_data(rx_data),.tx_flush(tx_flush),.tx_valid(tx_valid),.tx_data(tx_data));
r67_isolation island(.hClk(hclk),.lock_o(lock_o),.VERSION_DET(version_detect),.CART_A(addr),.CART_D(data),.CART_RST(rst_pin),.CART_AUDIN(audio_pin),.CART_CLK(cart_clk),.CART_CS(cs),.CART_RD(rd),.CART_WR(wr),.CART_DATA_DIR_E(dir),.CART_CTRL_OE(oe),.CART_PWR_EN(pwr),.ready(ready),.data_in(core_data));
integer pairs=0,edge_checks=0;
localparam [111:0] IDENT={8'd14,"PIXSEL-R76-ID"};
always @(posedge hclk or negedge hclk) begin
    #1;
    if ({pwr,oe,ready,core_data}!==11'b0) $fatal(1,"isolation output changed");
    if (addr!==16'd0) $fatal(1,"stock pad address or audio direction mismatch");
    edge_checks=edge_checks+1;
end
task send(input [7:0] x,input bit valid,input bit flush,input [7:0] expected);
begin
    @(negedge clk); rx_valid=1;rx_data=x;
    @(posedge clk);#1;
    if (tx_valid!==valid||tx_flush!==flush||tx_data!==expected)
        $fatal(1,"byte %h expected %b/%b/%h got %b/%b/%h",x,valid,flush,expected,tx_valid,tx_flush,tx_data);
    if (tx_valid && tx_flush) $fatal(1,"simultaneous flush and data");
end
endtask
task idle(input integer cycles);
begin
    @(negedge clk);rx_valid=0;
    repeat(cycles) begin @(posedge clk);#1;
        if (tx_valid!==0||tx_flush!==0) $fatal(1,"unexpected response while idle");
    end
end
endtask
task rst(input bit legacy);
begin
    @(negedge clk);reset=1;rx_valid=1;rx_data=1;lock_o=0;version_detect=legacy;
    repeat(4) begin @(posedge clk);#1;
        if (rx_ready!==0 || tx_valid!==0 || tx_flush!==0) $fatal(1,"reset output");
    end
    @(negedge clk);rx_valid=0;reset=0;lock_o=1;
    repeat(12) @(posedge hclk);
    #2;#0;
    if (audio_pin!==audio_stim) $fatal(1,"audio input is externally driven in test");
    if (legacy==0) begin
        if ({addr,data,rst_pin,cart_clk,cs,rd,wr,dir}!==30'b0) $fatal(1,"new board idle mismatch");
    end else begin
        if (addr!==16'h0000||data!==8'hzz||rst_pin!==1'bz||{cart_clk,cs,rd,wr,dir}!==5'b11111)
           $fatal(1,"legacy idle mismatch");
    end
end
endtask
integer op,arg;
reg want_v,want_f;
reg [7:0] want_byte;
initial begin
    rst(0);
    // Exhaust every opcode and argument; no native cartridge output is driven
    // by these commands, even those used to write flash or enable power upstream.
    for (op=0;op<256;op=op+1) begin
        for(arg=0;arg<256;arg=arg+1) begin
            want_v=0;want_f=0;want_byte=0;
            if(op==1)begin want_v=1;want_byte=~arg[7:0];end
            if(op==3)want_f=1;
            if(op==16&&arg<14)begin want_v=1;want_byte=IDENT[(13-arg)*8+:8];end
            send(op[7:0],0,0,0);
            send(arg[7:0],want_v,want_f,want_byte);
            pairs=pairs+1;
        end
    end
    idle(2);
    // Partial opcode across stream reset is discarded.
    send(1,0,0,0);rst(1);
    send(1,0,0,0);send(8'h55,1,0,8'haa);
    // Partial opcode times out, new aligned frame accepted.
    send(1,0,0,0);idle(9);send(16,0,0,0);send(1,1,0,"P");
    // Normal split within timeout.
    send(1,0,0,0);idle(3);send(8'hf0,1,0,8'h0f);
    send(18,0,0,0);send(8'hff,0,0,0);
    send(6,0,0,0);send(8'hff,0,0,0);
    send(9,0,0,0);send(8'hff,0,0,0);
    send(3,0,0,0);send(0,0,1,0);
    rst(0);send(16,0,0,0);send(0,1,0,14);
    idle(3);
    $display("R76 HDL PASS: %0d opcode/arg pairs, %0d asynchronous hClk edge isolation checks; reset, timeout, identity and both board straps",pairs,edge_checks);
    $finish;
end
endmodule
