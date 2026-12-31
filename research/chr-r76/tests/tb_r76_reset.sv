`timescale 1ns/1ps
module tb_r71_reset;
reg gClk=0,pClk=0,lock_o=1,pll_locked=1,ERST=0;
always #7 gClk=~gClk;always #5 pClk=~pClk;
wire ESP32_EN,ESP32_IO0,ESP32_MCU_D4,RESET_IN;
r71_boot boot(.*);r71_usb_reset usb_reset(.*);
integer n;
task usb_release;
begin
  @(negedge pClk);pll_locked=1;ERST=0;
  for(n=1;n<=33;n=n+1)begin @(negedge pClk);if(RESET_IN!==1)$fatal(1,"short USB reset %d",n);end
  @(negedge pClk);if(RESET_IN!==0)$fatal(1,"USB reset release missing");
end
endtask
task boot_release;
begin
  @(negedge gClk);lock_o=1;
  // Two lock samples, then an EN shift every 4096 cycles. Original
  // EN assertion at the ninth shift, after 32768 cycles + first tick.
  for(n=1;n<=32770;n=n+1)begin
    @(negedge gClk);
    if(ESP32_EN!==0 || ESP32_IO0!==1 || ESP32_MCU_D4!==1)$fatal(1,"MCU boot guard %d",n);
  end
  @(negedge gClk);if(ESP32_EN!==1)$fatal(1,"MCU boot release missing");
end
endtask
initial begin
  #1;lock_o=0;pll_locked=0;#1;
  if(ESP32_EN!==0||RESET_IN!==1)$fatal(1,"asynchronous reset failure");
  usb_release();
  #1;ERST=1;#1;if(RESET_IN!==1)$fatal(1,"ERST not immediate");
  usb_release();
  #1;pll_locked=0;#1;if(RESET_IN!==1)$fatal(1,"PLL loss not immediate");
  usb_release();boot_release();
  #1;lock_o=0;#1;if(ESP32_EN!==0 || ESP32_IO0!==1 || ESP32_MCU_D4!==1)$fatal(1,"MCU lock loss");
  boot_release();
  $display("R76 reset PASS: 2-sample + 32-cycle USB hold, PLL/ERST loss, 2 full MCU boot delays and idle pins");$finish;
end
endmodule
