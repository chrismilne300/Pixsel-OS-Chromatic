// Both complete stock and candidate monitor modules; real arbiter, RX and TX,
// synthetic clock/parallel UART busy model, no PCB or FPGA programming.
module tb;
    reg clk=0; always #5 clk=~clk;
    reg reset=1,appear_off=0,btn_a=0,btn_b=0,btn_down=0,btn_left=0,
      btn_right=0,btn_up=0,btn_menu=1,btn_sel=0,btn_start=0,rx_val=0;
    reg [7:0] rx_data=0;
    reg tx_busy=0;
    wire [7:0] stock_data,cand_data; wire stock_val,cand_val,stock_menu,cand_menu;
    `define COMMON .appear_off(appear_off),.clk(clk),.reset(reset),.BTN_A(btn_a),.BTN_B(btn_b), \
    .BTN_DPAD_DOWN(btn_down),.BTN_DPAD_LEFT(btn_left),.BTN_DPAD_RIGHT(btn_right),.BTN_DPAD_UP(btn_up), \
    .BTN_MENU(btn_menu),.BTN_SEL(btn_sel),.BTN_START(btn_start),.LCD_INIT_DONE(1'b1), \
    .hAdcReady_r1(1'b0),.hAdcValue_r1(14'd1300),.hButtons(9'd0),.hVolume(7'd33), \
    .pmic_sys_status(8'h39),.temperature(8'd22),.hHeadphones(1'b0),.gSecondEna(1'b0), \
    .gHalfSecondEna(1'b0),.gbc_mode(1'b1),.gpd(64'h0123456789abcdef), \
    .uart_rx_data(rx_data),.uart_rx_val(rx_val),.uart_tx_busy(tx_busy),.VERSION_DET(1'b1)
    system_monitor stock(`COMMON,.menuDisabled(stock_menu),.uart_tx_data(stock_data),.uart_tx_val(stock_val));
    chr_r08_system_monitor cand(`COMMON,.menuDisabled(cand_menu),.uart_tx_data(cand_data),.uart_tx_val(cand_val));
    integer cycles=0,stall=0,stall_cfg=0;
    integer rx_accepts=0,accepted=0,frames=0,button_frames=0,other_frames=0,changed=0;
    integer closed_frames=0,open_frames=0,witness=0,crc_checked=0,coalesced=0;
    integer idx=0,flen=0;
    reg [7:0] sf[0:15],cf[0:15];
    reg [15:0] expected=0;
    reg pending=0,target=0,armed_change=0,changing=0;
    integer change_age=0;
    reg [7:0] crc_s,crc_c;
    function automatic [7:0] crcstep(input [7:0] old,input [7:0] b);
      reg [7:0] z;integer k;
      begin z=old^b;for(k=0;k<8;k=k+1) z=z[7]?{z[6:0],1'b0}^8'h1d:{z[6:0],1'b0};crcstep=z;end
    endfunction
    // Capture pre-edge exactly where candidate registers sample. No force.
    always @(posedge clk) begin
      cycles=cycles+1;
      if(reset)begin pending=0;idx=0;end
      else begin
        if(stock.rx_data_val)rx_accepts=rx_accepts+1;
        if(cand.chr_snapshot_accept && cand.tx_address==7'd2)begin
          if(pending)$fatal(1,"two accepts before completion");
          expected={2'b00,cand.buttons};pending=1;accepted=accepted+1;
        end
        if(cand.write_done && pending)begin
          // By this point the complete CRC byte must have been received.
          if(idx!=0)$fatal(1,"done before frame finish");
          pending=0;
        end
      end
    end
    always @(negedge clk) begin
      if(reset)begin tx_busy=0;stall=0;end
      else begin
        if(stock_val!==cand_val || stock_menu!==cand_menu)$fatal(1,"stock control cadence diverged");
        if(stock_val)begin
          if(idx==0 && stock_data!=8'h8f)begin
             if(stock_data!==cand_data)$fatal(1,"wake byte changed");
          end else begin
            if(idx>=16)$fatal(1,"oversize frame");
            sf[idx]=stock_data;cf[idx]=cand_data;idx=idx+1;
            if(idx==3)begin
               if(sf[1]!==cf[1] || sf[2]!==cf[2] || sf[2]>8)$fatal(1,"header mismatch");
               flen=integer'(sf[2])+4;
            end
            // Controlled actual monitor input transition after stock high byte:
            // first menu button bit changes (2-stage synchronizer), then A.
            if(idx==4 && sf[1]==2 && armed_change)begin
              armed_change=0;changing=1;change_age=0;target=1;
              btn_menu=0;
            end
            if(idx>=3 && idx==flen)begin
                crc_s=8'hff;crc_c=8'hff;
                for(integer i=0;i<flen;i=i+1)begin crc_s=crcstep(crc_s,sf[i]);crc_c=crcstep(crc_c,cf[i]);end
                if(crc_s!=0||crc_c!=0)$fatal(1,"wire CRC invalid stock=%02x cand=%02x",crc_s,crc_c);
                crc_checked=crc_checked+2;frames=frames+1;
                if(sf[1]==2)begin
                  button_frames=button_frames+1;
                  if(!pending || {cf[3],cf[4]}!==expected)$fatal(1,"wrong coherent payload exp %04x got %02x%02x",expected,cf[3],cf[4]);
                  if(expected[9])closed_frames=closed_frames+1;else open_frames=open_frames+1;
                  if({sf[3],sf[4]}!={cf[3],cf[4]})changed=changed+1;
                  if(target)begin
                     if({sf[3],sf[4]}!==16'h0208 || {cf[3],cf[4]}!==16'h0200 || stock.buttons!==14'h0308)$fatal(1,"expected deterministic torn witness got %02x%02x %02x%02x",sf[3],sf[4],cf[3],cf[4]);
                     $display("R08_ACTUAL_MONITOR_WITNESS stock=%02x%02x candidate=%02x%02x expected=%04x",sf[3],sf[4],cf[3],cf[4],expected);
                     witness=witness+1;target=0;btn_menu=1;
                  end
                end else begin
                  other_frames=other_frames+1;
                  for(integer i=0;i<flen;i=i+1)if(sf[i]!==cf[i])$fatal(1,"nonbutton changed ch=%0d byte=%0d",sf[1],i);
                end
                idx=0;
            end
          end
          stall=stall_cfg;
        end else if(stall>0)stall=stall-1;
        tx_busy=stall>0;
        if(changing)begin
           change_age=change_age+1;
           if(change_age==5)btn_a=1;
           // Hold menu low through transmitted payload. A clears menuDown.
           if(change_age==15)changing=0;
        end
      end
    end
    task tick(input integer n);repeat(n)begin @(posedge clk);#1;end endtask
    task byte_rx(input [7:0] b);
      begin @(negedge clk);#1;rx_data=b;rx_val=1;tick(1);rx_val=0;tick(11);end
    endtask
    task request(input [7:0] addr);
      reg [7:0] crc;
      begin crc=8'hff;crc=crcstep(crc,8'h8f);crc=crcstep(crc,addr);crc=crcstep(crc,8'd2);crc=crcstep(crc,8'd0);crc=crcstep(crc,8'd0);
       byte_rx(8'h8f);byte_rx(addr);byte_rx(8'd2);byte_rx(8'd0);byte_rx(8'd0);byte_rx(crc);end
    endtask
    task wait_buttons(input integer goal);
      integer k;
      begin k=0;while(button_frames<goal && k<10000)begin tick(1);k=k+1;end
      if(button_frames<goal)$fatal(1,"timeout waiting for button reply");tick(100);end
    endtask
    initial begin
      tick(6);reset=0;tick(40);
      if(!stock_menu)$fatal(1,"not initially closed");
      // Stable requested closed-menu case.
      request(2);wait_buttons(1);
      // Backpressure while serializing, deterministic high-byte then A transition.
      stall_cfg=7;armed_change=1;request(2);wait_buttons(2);
      if(witness!=1)$fatal(1,"missing witness");
      btn_a=0;btn_menu=1;tick(40);
      // Two requests while first response is stalled: stock request bit can coalesce.
      stall_cfg=25;
      begin integer b0,r0;b0=button_frames;r0=rx_accepts;
        request(2);request(2);tick(3000);
        if(rx_accepts-r0!=2)$fatal(1,"RX requests not accepted");
        coalesced=2-(button_frames-b0);
        if(coalesced!=1)$fatal(1,"unexpected closed response count %0d",button_frames-b0);
      end
      stall_cfg=0;
      // Actual stock menu-button debounce toggle; press & release, no other keys.
      btn_menu=0;tick(40);btn_menu=1;tick(40);
      if(stock_menu)$fatal(1,"menu failed to open");
      // Long deterministic changing physical input, with UART still delivering
      // other status channels and repeated button transmissions.
      for(integer i=0;i<7000;i=i+1)begin
          tick(1);
          if(i%17==0)begin btn_a=~btn_a;btn_left=~btn_left;end
          if(i%23==0)btn_b=~btn_b;
          if(i%41==0)btn_start=~btn_start;
      end
      if(open_frames<10||other_frames<10||closed_frames<3||changed<2)$fatal(1,"coverage too low");
      $display("R08_MONITOR_PASS frames=%0d buttons=%0d closed=%0d open=%0d other=%0d crc_checks=%0d changed=%0d rx_requests=%0d coalesced=%0d",frames,button_frames,closed_frames,open_frames,other_frames,crc_checked,changed,rx_accepts,coalesced);
      $finish;
    end
    initial begin #2000000;$fatal(1,"global timeout");end
endmodule
