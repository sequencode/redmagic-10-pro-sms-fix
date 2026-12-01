#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/common.sh"
is_nx789j || exit 0

# A modem that already registered for IMS keeps the registration until the
# radio re-registers.
recycle_radio() {
    [ "$(settings get global airplane_mode_on)" = 0 ] || return  # on by choice
    cmd connectivity airplane-mode enable
    sleep 8
    cmd connectivity airplane-mode disable
    log "radio re-registered"
}

until [ "$(getprop sys.boot_completed)" = 1 ]; do sleep 2; done
sleep 15

# With an ImsService installed, IMS can take and acknowledge SMS itself.
if pm path org.codeaurora.ims > /dev/null 2>&1; then
    start vendor.imsdaemon
    start vendor.ims_rtp_daemon
    log "org.codeaurora.ims present - IMS left running, module idle"
    exit 0
fi

if [ "$(getprop init.svc.vendor.imsdaemon)" != stopped ]; then
    stop_ims
    log "imsdaemon was running after boot - stopped"
    recycle_radio
fi
stop vendor.ims_rtp_daemon
# ro.boottime.<service> is only set once init has started the service.
started=no; [ -n "$(getprop ro.boottime.vendor.imsdaemon)" ] && started=yes
log "boot ok: imsdaemon=$(getprop init.svc.vendor.imsdaemon), started this boot: $started"

# Vendor triggers (vendor.ims.DATA_DAEMON_STATUS) can restart the services.
while true; do
    sleep 60
    if [ "$(getprop init.svc.vendor.imsdaemon)" != stopped ]; then
        stop_ims
        log "watcher: imsdaemon stopped"
        recycle_radio
    fi
    [ "$(getprop init.svc.vendor.ims_rtp_daemon)" != stopped ] && stop vendor.ims_rtp_daemon
done
