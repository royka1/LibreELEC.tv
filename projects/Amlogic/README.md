# Amlogic

This project is for Amlogic SoC devices

## Links

* http://linux-meson.com

## Useful debug commands

* `cat /sys/kernel/debug/cec/cec0/status`
* `cat /sys/kernel/debug/clk/clk_summary`
* `cat /sys/class/drm/card0-HDMI-A-1/status`
* `hexdump -C /sys/class/drm/card0-HDMI-A-1/edid`
* `edid-decode /sys/class/drm/card0-HDMI-A-1/edid`
* `cat /sys/kernel/debug/dma_buf/bufinfo`

## Amlogic S912 (GXM) CPU clock limit

On S912 boxes the four faster CPU cores are limited to 1.2 GHz instead of
the firmware maximum of 1.512 GHz: a test box hung under full CPU load at
1.512 GHz and was stable at 1.2 GHz. Hardware video decoding does not need
more; software decoding and add-ons are up to ~20% faster without it.

To remove or change the limit, create `/storage/.config/cpufreq.conf`
(network share `Configfiles`, see `cpufreq.conf.sample` in the same folder)
and reboot:

```
GXM_CPU_MAX_KHZ=off        # no limit (firmware maximum)
GXM_CPU_MAX_KHZ=1000000    # or another limit in kHz
```

Delete the file to return to the default. Check the result with
`cat /sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq` and
`journalctl -t cpufreq`. If the box hangs or reboots under load without
the limit, keep the default.
