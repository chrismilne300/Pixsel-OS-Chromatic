// Full original-derived R08 & R09 monitors, actual RX/TX/arbiter;
// simulated parallel-byte UART only, no board/bitstream.
module tb;
    reg clk=0; always #5 clk=~clk;
    reg reset=1,appear_off=0,btn_a=0,btn_b=0,btn_down=0,btn_left=0,
        btn_right=0,btn_up=0,btn_menu=1,btn_sel=0,btn_start=0,rx_val=0;
    reg [7:0] rx_data=0;
    reg tx_busy=0;
    wire [7:0] base_data,cand_data;
    wire base_val,cand_val,base_menu,cand_menu;
    `define COMMON .appear_off(appear_off),.clk(clk),.reset(reset),.BTN_A(btn_a),.BTN_B(btn_b), \
      .BTN_DPAD_DOWN(btn_down),.BTN_DPAD_LEFT(btn_left),.BTN_DPAD_RIGHT(btn_right),.BTN_DPAD_UP(btn_up), \
      .BTN_MENU(btn_menu),.BTN_SEL(btn_sel),.BTN_START(btn_start),.LCD_INIT_DONE(1'b1), \
      .hAdcReady_r1(1'b0),.hAdcValue_r1(14'd1300),.hButtons(9'd0),.hVolume(7'd33), \
      .pmic_sys_status(8'h39),.temperature(8'd22),.hHeadphones(1'b0),.gSecondEna(1'b0), \
      .gHalfSecondEna(1'b0),.gbc_mode(1'b1),.gpd(64'h0123456789abcdef), \
      .uart_rx_data(rx_data),.uart_rx_val(rx_val),.uart_tx_busy(tx_busy),.VERSION_DET(1'b1)
    chr_r08_system_monitor base(`COMMON,.menuDisabled(base_menu),
        .uart_tx_data(base_data),.uart_tx_val(base_val));
    chr_r09_system_monitor cand(`COMMON,.menuDisabled(cand_menu),
        .uart_tx_data(cand_data),.uart_tx_val(cand_val));
    reg compare_enable=1, expected_pending=0;
    reg [63:0] expected_token,response_token;
    reg [15:0] expected_snapshot,sampled_last;
    reg [7:0] crc_c,cf[0:13];
    integer idx=0,flen=0;
    integer compared=0,compared_cycles=0,accepts=0,responses=0,other_frames=0,
        rejected=0,crc_checks=0,aborted=0;
    reg [9:0] osd_seen=0;
    reg record_osd=0;
    function automatic [7:0] crcstep(input [7:0] old,input [7:0] b);
      reg [7:0] z;integer k;
      begin z=old^b;for(k=0;k<8;k=k+1)
        z=z[7]?{z[6:0],1'b0}^8'h1d:{z[6:0],1'b0};crcstep=z;end
    endfunction
    // Capture independent expected state at actual acceptance edge.
    always @(posedge clk) begin
      if(reset) begin
        if(expected_pending) aborted=aborted+1;
        expected_pending=0;idx=0;
      end else if(cand.chr_accept) begin
        if(expected_pending || cand.chr_pending) $fatal(1,"mailbox overwrite");
        expected_pending=1;expected_token=cand.rx_data[63:0];
        expected_snapshot={2'b00,cand.buttons};accepts=accepts+1;
      end
    end
    always @(negedge clk) begin
      if(!reset) begin
        if(base_menu!==cand_menu) $fatal(1,"native menu state diverged");
        if(compare_enable) begin
          compared_cycles=compared_cycles+1;
          if(base_val!==cand_val) $fatal(1,"dormant native TX cadence diverged");
          if(base_val) begin
            compared=compared+1;
            if(base_data!==cand_data) $fatal(1,"native TX byte diverged");
          end
        end
        if(cand_val) begin
          if(idx==0 && cand_data!=8'h8f) begin
            if(cand_data!=0) $fatal(1,"unexpected preheader byte %02x",cand_data);
          end else begin
            if(idx>=14) $fatal(1,"oversize frame");
            cf[idx]=cand_data;idx=idx+1;
            if(idx==3) begin
              if(cf[2]==0 || cf[2]>10) $fatal(1,"bad response length");
              flen=integer'(cf[2])+4;
            end
            if(idx>=3 && idx==flen) begin
              crc_c=8'hff;for(integer j=0;j<flen;j=j+1) crc_c=crcstep(crc_c,cf[j]);
              if(crc_c!=0) $fatal(1,"response CRC invalid");
              crc_checks=crc_checks+1;
              if(cf[1]==8'h0a) begin
                response_token={cf[3],cf[4],cf[5],cf[6],cf[7],cf[8],cf[9],cf[10]};
                sampled_last={cf[11],cf[12]};
                if(!expected_pending || cf[2]!=10 || response_token!==expected_token ||
                   sampled_last!==expected_snapshot)
                  $fatal(1,"unexpected correlation got=%h/%h exp=%h/%h",
                    response_token,sampled_last,expected_token,expected_snapshot);
                expected_pending=0;responses=responses+1;
              end else begin
                if(cf[1]>=10) $fatal(1,"unassigned response channel");
                other_frames=other_frames+1;
                if(record_osd) osd_seen[cf[1][3:0]]=1'b1;
              end
              idx=0;
            end
          end
        end
      end
    end
    task tick(input integer n);repeat(n)begin @(posedge clk);#1;end endtask
    task byte_rx(input [7:0] b);
      begin @(negedge clk);#1;rx_data=b;rx_val=1;tick(1);rx_val=0;tick(11);end
    endtask
    task request(input [7:0] addr,input [7:0] decl,input integer actual,
                 input [63:0] token,input bit corrupt);
      reg [7:0] crc,b;integer k,shift;
      begin
        crc=8'hff;crc=crcstep(crc,8'h8f);crc=crcstep(crc,addr);crc=crcstep(crc,decl);
        byte_rx(8'h8f);byte_rx(addr);byte_rx(decl);
        for(k=0;k<actual;k=k+1) begin
          shift=(actual-k-1)*8;b=(shift>=64)?8'h33:8'(token>>shift);
          crc=crcstep(crc,b);byte_rx(b);
        end
        byte_rx(crc ^ (corrupt?8'h01:8'h00));
      end
    endtask
    task reject(input [7:0] addr,input [7:0] decl,input integer actual,
                 input [63:0] token,input bit corrupt);
      integer prev;
      begin prev=accepts;request(addr,decl,actual,token,corrupt);
        if(accepts!=prev) $fatal(1,"invalid accepted addr=%h len=%d token=%h",addr,decl,token);
        rejected=rejected+1;
      end
    endtask
    task wait_response(input integer goal);
      integer k;
      begin k=0;while(responses<goal && k<20000)begin tick(1);k=k+1;end
        if(responses!=goal)$fatal(1,"reply timeout want %0d got %0d",goal,responses);
        k=0;while(cand.chr_pending && k<2000)begin tick(1);k=k+1;end
        if(cand.chr_pending)$fatal(1,"mailbox not retired");
        tick(100);if(responses!=goal)$fatal(1,"duplicate reply");
      end
    endtask
    task toggle_menu;begin btn_menu=0;tick(40);btn_menu=1;tick(40);end endtask
    task wait_accept(input integer goal);
      begin tick(4);if(accepts!=goal || !cand.chr_pending)
        $fatal(1,"request not accepted goal=%0d got=%0d",goal,accepts);end
    endtask
    initial begin
      tick(6);reset=0;tick(40);
      if(!base_menu || !cand_menu)$fatal(1,"not initially closed");
      request(8'd6,8'd2,2,64'd0,0);tick(1600);
      request(8'd2,8'd2,2,64'd0,0);tick(1600);
      toggle_menu();if(cand_menu)$fatal(1,"OSD failed to open");
      tick(4000);toggle_menu();if(!cand_menu)$fatal(1,"OSD failed to close");
      tick(2000);
      if(compared<50 || accepts!=0 || responses!=0)$fatal(1,"insufficient dormant traffic");
      compare_enable=0;tx_busy=1;
      reject(8'h8a,8'd8,8,64'd99,0);
      reject(8'h0a,8'd7,7,64'd99,0);
      reject(8'h0a,8'd9,9,64'd99,0);
      reject(8'h0a,8'd0,1,64'd99,0);
      reject(8'h0a,8'd11,11,64'd99,0);
      reject(8'h0a,8'd255,255,64'd99,0);
      reject(8'h0a,8'd8,8,64'd99,1);
      reject(8'h0a,8'd8,8,64'd0,0);
      if(cand.chr_pending || responses!=0)$fatal(1,"invalid request mailbox");
      request(8'h0a,8'd8,8,64'd1,0);wait_accept(1);
      if(expected_snapshot!==16'h0200)$fatal(1,"wrong initial state");
      reject(8'h0a,8'd8,8,64'd2,0);reject(8'h0a,8'd8,8,64'd1,0);
      btn_a=1;btn_b=1;tick(10);tx_busy=0;wait_response(1);
      if(sampled_last!==16'h0200)$fatal(1,"not acceptance coherent");
      reject(8'h0a,8'd8,8,64'd1,0);tick(1000);
      if(responses!=1)$fatal(1,"duplicate response");
      request(8'h0a,8'd8,8,64'd2,0);wait_accept(2);wait_response(2);
      if(sampled_last!==16'h020c)$fatal(1,"wrong changed snapshot");
      btn_a=0;btn_b=0;tick(40);tx_busy=1;
      request(8'h0a,8'd8,8,64'd3,0);wait_accept(3);
      reset=1;tick(6);reset=0;tx_busy=0;tick(4000);
      if(cand.chr_pending || responses!=2 || aborted!=1)$fatal(1,"reset abort failed");
      request(8'h0a,8'd8,8,64'd4,0);wait_accept(4);wait_response(3);
      reject(8'h0a,8'd8,8,64'd3,0);tick(500);
      toggle_menu();if(cand_menu)$fatal(1,"OSD failed to reopen");
      record_osd=1;
      request(8'h0a,8'd8,8,64'd5,0);wait_accept(5);wait_response(4);
      if(sampled_last[9])$fatal(1,"missing open-menu state");
      request(8'h0d,8'd2,2,64'd0,0);tick(8000);
      if((osd_seen & 10'h3fc)!=10'h3fc)$fatal(1,"missing native OSD channel mask=%h",osd_seen);
      if(accepts!=5 || responses!=4 || aborted!=1 || rejected!=12)
        $fatal(1,"bad coverage accept=%d response=%d aborted=%d reject=%d",accepts,responses,aborted,rejected);
      $display("R09_TELEMETRY_PASS accepts=%0d responses=%0d aborted=%0d rejected=%0d native_frames=%0d crc_checks=%0d dormant_equal_bytes=%0d dormant_equal_cycles=%0d osd_mask=%03h",
        accepts,responses,aborted,rejected,other_frames,crc_checks,compared,compared_cycles,osd_seen);
      $finish;
    end
    initial begin #3000000;$fatal(1,"global timeout");end
endmodule
