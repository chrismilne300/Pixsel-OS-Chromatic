set count 0
set options 0
set runs 0
proc add_file {args} {global count; incr count; puts "ADD $args"}
proc set_device {args} {puts "DEVICE $args"}
proc set_option {args} {global options; incr options; puts "OPTION $args"}
proc run {args} {global runs; incr runs; puts "RUN $args"}
source [lindex $argv 0]
puts "COUNTS $count $options $runs"
