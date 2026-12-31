set count 0
set options 0
set runs 0
proc add_file {args} {global count; incr count; puts "ADD $args"}
proc set_device {args} {puts "DEVICE $args"}
proc set_option {args} {
    if {[lindex $args 0] eq "-gen_text_timing_rpt"} {error "unknown option: -gen_text_timing_rpt"}
    global options; incr options; puts "OPTION $args"
}
proc run {args} {global runs; incr runs; puts "RUN $args"}
if {[catch {source [lindex $argv 0]} result]} {
    puts "BLOCKED $result"
    puts "COUNTS $count $options $runs"
    exit 1
}
puts "COUNTS $count $options $runs"
