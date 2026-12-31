`timescale 1ns/1ps
module tb_transport;
reg pClk=0;
always #5 pClk=~pClk;
reg RESET_IN=1,usb_busreset=0;
reg rxval=0,rxpktval=0,rxact=0,txpop=0,txpktfin=0,txact=0;
reg [7:0] rxdata=0;
wire rxrdy,stream_reset;
wire [7:0] txdata;
wire [12:0] tx_count,tx_free,rx_count;
r67_transport dut(.pClk(pClk),.RESET_IN(RESET_IN),.usb_busreset(usb_busreset),
.cartio_rxval(rxval),.usb_rxdat(rxdata),.usb_rxpktval(rxpktval),.usb_rxact(rxact),
.cartio_txpop(txpop),.usb_txpktfin(txpktfin),.cartio_txact(txact),
.cartio_rxfifo_rxrdy(rxrdy),.cartio_txdat(txdata),.tx_count(tx_count),.tx_free(tx_free),.rx_count(rx_count),.cartio_stream_reset(stream_reset));
task start_packet;
begin
    @(negedge pClk);
    if(rxrdy!==1) $fatal(1,"unexpected RX backpressure");
    rxact=1;
end
endtask
task push_byte(input [7:0] x);
begin
    @(negedge pClk);rxval=1;rxdata=x;
end
endtask
task finish_packet(input bit commit);
begin
    @(negedge pClk);rxval=0;rxpktval=commit;
    @(negedge pClk);rxpktval=0;rxact=0;
end
endtask
task waitcycles(input integer n);
begin repeat(n)@(negedge pClk);end
endtask
task read_one(input [7:0] expected,input bit commit);
begin
    waitcycles(2);txact=1;
    @(negedge pClk);
    if(tx_count<1||txdata!==expected) $fatal(1,"bad reply %h vs %h",txdata,expected);
    txpop=1;txpktfin=commit;
    @(negedge pClk);txpop=0;txpktfin=0;txact=0;
    waitcycles(3);
end
endtask
integer i,j;
initial begin
    waitcycles(4);RESET_IN=0;waitcycles(4);
    // USB retransmission: uncommitted RX packet must generate no identity reply.
    start_packet();push_byte(1);push_byte(8'h23);finish_packet(0);
    waitcycles(12);if(tx_count!==0||rx_count!==0)$fatal(1,"RX rewind failed");
    start_packet();push_byte(1);push_byte(8'h23);finish_packet(1);
    waitcycles(12);if(tx_count!==1)$fatal(1,"commit failed");
    read_one(8'hdc,0);if(tx_count!==1)$fatal(1,"TX rewind failed");
    read_one(8'hdc,1);if(tx_count!==0)$fatal(1,"TX commit failed");
    // Bus reset resets FIFO and parser together, even after a committed odd byte.
    start_packet();push_byte(1);finish_packet(1);waitcycles(8);
    usb_busreset=1;waitcycles(3);
    if(stream_reset!==1||tx_count!==0||rx_count!==0)$fatal(1,"stream reset failed");
    usb_busreset=0;waitcycles(3);
    start_packet();push_byte(16);push_byte(1);finish_packet(1);waitcycles(12);
    read_one("P",1);if(tx_count!==0)$fatal(1,"stale opcode or TX after reset");
    // 15 full incoming packets of 256 PING pairs, without TX reads.
    for(i=0;i<15;i=i+1)begin
        start_packet();
        for(j=0;j<256;j=j+1)begin push_byte(1);push_byte(8'h5a);end
        finish_packet(1);waitcycles(540);
        if(tx_count!==(i+1)*256)$fatal(1,"TX count %0d packet %0d",tx_count,i);
        if(tx_free!==4096-(i+1)*256)$fatal(1,"TX free capacity mismatch");
    end
    if(rxrdy!==0)$fatal(1,"expected backpressure");
    usb_busreset=1;waitcycles(3);usb_busreset=0;waitcycles(5);
    if(tx_count!==0||tx_free!==4096||rx_count!==0||rxrdy!==1)$fatal(1,"backpressure reset recovery");
    $display("R67 transport HDL PASS: RX/TX commit/rewind, odd-byte bus reset, 7680 incoming bytes, 3840 queued replies and backpressure");
    $finish;
end
endmodule
