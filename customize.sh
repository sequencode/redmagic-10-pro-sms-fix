#!/system/bin/sh
SKIPUNZIP=0

MODEL=$(getprop ro.build.product)
ui_print "- Geraet: $MODEL"
if [ "$MODEL" != "NX789J" ]; then
    ui_print "! Nicht als RedMagic 10/10S Pro (NX789J) erkannt."
    ui_print "! Modul wird installiert, bleibt auf diesem Geraet aber inaktiv."
elif pm path org.codeaurora.ims > /dev/null 2>&1; then
    ui_print "- org.codeaurora.ims vorhanden: Modul bleibt inaktiv, IMS laeuft weiter."
else
    ui_print "- Kein ImsService gefunden: imsdaemon wird ab dem naechsten Start gestoppt."
fi
