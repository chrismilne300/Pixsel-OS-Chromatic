// Exact stock UART TX wrapper instantiated against a synthetic reproducer
// of the system_monitor channel-2 two-byte live mux. No board model.
module tb;
  reg clk=0;always #5 clk=~clk;
  reg reset=1,write=0,menuDisabled=1,uartDisabled=0;
  reg [13:0] live_word=14'h0200,latched_word=14'h0200;
  reg use_latch=0,change=0;
  wire [13:0] source_word=use_latch?latched_word:live_word;
  wire [7:0] data,bytepos;
  wire val,done;
  wire [7:0] senddata=bytepos==0?{2'd0,source_word[13:8]}:source_word[7:0];
  uart_packet_wrapper_tx dut(.clk(clk),.reset(reset),.uart_tx_busy(1'b0),
    .uart_tx_data(data),.uart_tx_val(val),.write_done(done),.write(write),
    .menuDisabled(menuDisabled),.uartDisabled(uartDisabled),.tx_address(7'd2),
    .tx_byteCount(8'd2),.tx_bytepos(bytepos),.tx_senddata(senddata));
  reg [7:0] frame[0:5];
  integer count=0;
  always @(negedge clk) begin
    if(!reset && val && count<6) begin
      if(count!=0 || data==8'h8f)begin
        frame[count]=data;count=count+1;
        if(count==4 && change)begin
          // After high byte was sent, change menu and low byte together.
          // 0x0200 -> 0x0008; mixed 0x0208 never existed as physical word.
          live_word=14'h0008;menuDisabled=0;
        end
      end
    end
  end
  task trial(input integer id,input reg latch,input reg mutate);
    integer cycles,i;
    begin
      @(posedge clk);#1;reset=1;write=0;menuDisabled=1;count=0;live_word=14'h0200;
      latched_word=14'h0200;use_latch=latch;change=mutate;
      repeat(5) @(posedge clk);#1;reset=0;
      repeat(5) @(posedge clk);#1;write=1;
      @(posedge clk);#1;write=0;
      cycles=0;
      while(count<6 && cycles<2000)begin @(posedge clk);#1;cycles=cycles+1;end
      if(count!=6)$fatal(1,"missing frame %0d count %0d",id,count);
      if(frame[0]!==8'h8f||frame[1]!==8'h02||frame[2]!==8'h02)$fatal(1,"header");
      if({frame[3],frame[4]}!==(mutate&&!latch?16'h0208:16'h0200))$fatal(1,"unexpected word");
      $write("FRAME %0d",id);for(i=0;i<6;i=i+1)$write(" %02x",frame[i]);$display("");
      repeat(10) @(posedge clk);
    end
  endtask
  initial begin
    trial(0,0,0);
    trial(1,0,1);
    trial(2,1,1);
    $display("R07_UART_WRAPPER_SIM_PASS synthetic_mux_only");
    $finish;
  end
  initial begin #1000000;$fatal(1,"timeout");end
endmodule
