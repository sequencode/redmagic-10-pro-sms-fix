#!/system/bin/sh
# Shared helpers for post-fs-data.sh and service.sh. Sourced, not executed directly.

# ro.build.product stays NX789J on a GSI; the vendor product props carry the
# spoofed Pixel identity of the Play Integrity fixes.
is_nx789j() { [ "$(getprop ro.build.product)" = NX789J ]; }

# ims_rtp_daemon has to go with imsdaemon: without it, it exits and init
# restarts it in a loop.
stop_ims() {
    stop vendor.imsdaemon
    stop vendor.ims_rtp_daemon
}

log() { echo "$(date '+%F %T') $*" >> "$MODDIR/boot.log"; }
