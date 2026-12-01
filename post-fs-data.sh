#!/system/bin/sh
# Runs before "class_start main": init skips a service stopped at this point
# when it starts the class, so imsdaemon never brings up the IMS PDN.
MODDIR=${0%/*}
. "$MODDIR/common.sh"
is_nx789j || exit 0
stop_ims
