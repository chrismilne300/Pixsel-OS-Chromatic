`timescale 1ns/1ps
module tb_r71_transport;
reg pClk=0,run_clock=1;
always #5 if(run_clock) pClk=~pClk;
reg RESET_IN=1,PHY_RESET=0,usb_busreset=0,usb_online=1,usb_suspend=0,usb_highspeed=1;
reg [3:0] endpt_sel=6;
reg rxval=0,rxpktval=0,rxact=0,txpop=0,txpktfin=0,txact=0;
reg [7:0] rxdata=0;
wire rxrdy,stream_reset;
wire [7:0] txdata;
wire [12:0] tx_count,tx_free,rx_count;
wire [11:0] txlen;wire txcork,txval;
r71_transport dut(.pClk(pClk),.RESET_IN(RESET_IN),.PHY_RESET(PHY_RESET),.usb_busreset(usb_busreset),.usb_online(usb_online),.usb_suspend(usb_suspend),.usb_highspeed(usb_highspeed),.endpt_sel(endpt_sel),
.usb_rxval(rxval),.usb_rxdat(rxdata),.usb_rxpktval(rxpktval),.usb_rxact(rxact),
.usb_txpop(txpop),.usb_txpktfin(txpktfin),.usb_txact(txact),
.usb_rxrdy(rxrdy),.usb_txdat(txdata),.usb_txdat_len(txlen),.usb_txcork(txcork),.usb_txval(txval),.tx_count(tx_count),.tx_free(tx_free),.rx_count(rx_count),.cartio_stream_reset(stream_reset));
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
    waitcycles(2);if(txcork!==0||txlen<1)$fatal(1,"reply corked");txact=1;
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
    // Adversarial endpoint routing: every data endpoint except 6
    // must cork and reject OUT; EP0 may only have local class replies.
    for(i=0;i<16;i=i+1) if(i!=6)begin
      @(negedge pClk);endpt_sel=i;rxact=1;rxval=1;rxdata=1;txact=1;txpop=1;
      @(negedge pClk);rxdata=8'hff;rxpktval=1;txpktfin=1;
      #1;if(i==0)begin
        if(txdata!==8'hcc||txlen!==1||txval!==1)$fatal(1,"EP0 local reply");
      end else if(rxrdy!==0||txdata!==0||txlen!==0||txcork!==1||txval!==0)$fatal(1,"disabled endpoint %d",i);
      @(negedge pClk);rxact=0;rxval=0;rxpktval=0;txact=0;txpop=0;txpktfin=0;
      waitcycles(4);if(rx_count!==0||tx_count!==0)$fatal(1,"non-EP6 traffic entered FIFOs");
    end
    endpt_sel=6;
    // Suspend destroys a pending half pair and previously queued TX.
    start_packet();push_byte(1);push_byte(8'h23);push_byte(1);finish_packet(1);waitcycles(12);
    if(tx_count!==1)$fatal(1,"pending TX missing");
    usb_suspend=1;waitcycles(2);
    if(stream_reset!==1||rxrdy!==0||tx_count!==0||rx_count!==0||txcork!==1)$fatal(1,"suspend permit/reset");
    usb_suspend=0;rxact=1;waitcycles(5);
    if(stream_reset!==1||rxrdy!==0)$fatal(1,"release during active traffic");
    rxact=0;waitcycles(3);if(stream_reset!==0)$fatal(1,"idle rearm");
    start_packet();push_byte(16);push_byte(9);finish_packet(1);waitcycles(12);read_one("7",1);
    usb_online=0;waitcycles(3);if(stream_reset!==1||rxrdy!==0)$fatal(1,"offline permit");
    usb_online=1;usb_highspeed=0;waitcycles(4);if(stream_reset!==1||rxrdy!==0)$fatal(1,"full-speed gate");
    usb_highspeed=1;waitcycles(3);
    start_packet();push_byte(16);push_byte(10);finish_packet(1);waitcycles(12);read_one("6",1);
    // All combinations of the independent public controller/PHY flags:
    // only 000/online/highspeed/not-suspended can release EP6.
    for(i=0;i<64;i=i+1)begin
        @(negedge pClk);
        {RESET_IN,PHY_RESET,usb_busreset,usb_online,usb_suspend,usb_highspeed}=i[5:0];
        waitcycles(4);
        if (i==5) begin
            if(stream_reset!==0||rxrdy!==1)$fatal(1,"valid permit rejected");
        end else if(stream_reset!==1||rxrdy!==0||txdata!==0||txlen!==0||txcork!==1||txval!==0)
            $fatal(1,"blocked combination %d",i);
    end
    @(negedge pClk);RESET_IN=0;PHY_RESET=0;usb_busreset=0;usb_online=1;usb_suspend=0;usb_highspeed=1;
    waitcycles(4);
    // Stopped pClk and sub-cycle PHY reset must latch the inhibit.
    start_packet();push_byte(1);push_byte(8'h23);push_byte(1);finish_packet(1);waitcycles(12);
    if(tx_count!==1)$fatal(1,"pending TX before PHY reset missing");
    @(negedge pClk);run_clock=0;
    #1;PHY_RESET=1;#1;
    if(stream_reset!==1||rxrdy!==0||txcork!==1)$fatal(1,"PHY reset not immediate");
    PHY_RESET=0;#1;
    if(stream_reset!==1||rxrdy!==0)$fatal(1,"missed/stopped-clock block not latched");
    #12;run_clock=1;
    @(negedge pClk);
    if(stream_reset!==1||tx_count!==0||rx_count!==0)$fatal(1,"parser/FIFO not cleared before rearm");
    waitcycles(3);if(stream_reset!==0||rxrdy!==1||tx_count!==0)$fatal(1,"reset rearm failed");
    start_packet();push_byte(16);push_byte(10);finish_packet(1);waitcycles(12);read_one("6",1);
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
    $display("R76 transport HDL PASS: 64 independent status combinations, short PHY reset with stopped pClk, all non-EP6 data endpoints blocked, suspend/offline reset, idle release, RX/TX commit/rewind, odd-byte bus reset, 7680 incoming bytes, 3840 queued replies and backpressure");
    $finish;
end
endmodule
