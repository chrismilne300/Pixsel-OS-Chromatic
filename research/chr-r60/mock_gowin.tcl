# Offline Tcl trace: does not use Gowin tools, compile or program.
proc add_file {args} { puts "ADDFILE|[join $args |]" }
proc set_device {args} { puts "DEVICE|[join $args |]" }
proc set_option {args} { puts "OPTION|[join $args |]" }
proc run {args} { puts "RUN|[join $args |]" }
source [file join [file dirname [info script]] esp32t build.tcl]
