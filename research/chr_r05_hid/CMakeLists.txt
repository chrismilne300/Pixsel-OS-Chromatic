idf_component_register(SRCS "esp_adapter.c" "tx_policy.c" "pad.c"
                       INCLUDE_DIRS "." REQUIRES esp_hid bt)
target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,-u,chr_r05_link_probe")
