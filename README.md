# RedMagic 10 Pro GSI — SMS Fix

Magisk module for the **RedMagic 10 Pro / 10S Pro (NX789J)**. Built and tested
on PixelOS (Android 16) with a SIM on the Telekom network in Germany; KernelSU
and APatch use the same layout but were not tested here.

Incoming SMS arrive late — up to a day late in the worst case measured — some
arrive two or three times, and long messages can vanish. Calls work normally.
Toggling airplane mode sometimes pulls stuck messages in.

## Symptoms it fixes

- SMS arrive minutes to hours after they were sent.
- The same SMS arrives more than once, with an identical SMSC timestamp.
- Multi-part SMS never show up: only the first part arrived.

## Why it happens

On Qualcomm the modem runs the IMS stack itself. The vendor service
`imsdaemon` brings up an IMS connection for it — outside the Android framework —
and the modem registers for SMS over IMS on its own. The network then delivers
SMS over IMS first.

The other end in Android, the QTI ImsService `org.codeaurora.ims`, lives in
`/system_ext` and is gone on a GSI. Nobody takes the messages and acknowledges
them, so the SMSC retries on its own schedule: the message comes late, comes
again when an acknowledgement got lost, and multi-part messages fall apart
across attempts.

You can see it after toggling airplane mode:

```bash
adb logcat -b radio -d | grep '< IMS_REGISTRATION_STATE'
```

`{1, 1}` on `PHONE0` means the modem is registered for SMS over IMS, while
Android itself has no IMS at all (`adb shell pm path org.codeaurora.ims` prints
nothing).

## What it does

- `post-fs-data.sh` stops `vendor.imsdaemon` and `vendor.ims_rtp_daemon`
  before init starts them; init skips a service stopped at that point when it
  starts the class. The RTP daemon has to go too: without `imsdaemon` it exits
  and init restarts it in a loop.
- Without its IMS connection the modem stays unregistered, and SMS take the
  circuit-switched path, where Android acknowledges them.
- `service.sh` checks again after boot and then once a minute. Should the
  daemon run anyway, it is stopped and the radio re-registered once — unless
  airplane mode is on by choice.
- With `org.codeaurora.ims` installed, the module steps aside and leaves IMS
  running.

Log: `/data/adb/modules/redmagic10pro_sms_fix/boot.log`.

## Requirements

| | |
|---|---|
| Device | RedMagic 10 / 10S Pro (NX789J) |
| Root | Magisk |
| Tested on | PixelOS GSI, Android 16 (BP4A.251205.006), fraenk SIM (Telekom DE) |

**[Download latest release](https://github.com/sequencode/redmagic-10-pro-sms-fix/releases/latest)**

## Install

```bash
adb push redmagic-10-pro-sms-fix-v1.0.zip /data/local/tmp/
adb shell su -c 'magisk --install-module /data/local/tmp/redmagic-10-pro-sms-fix-v1.0.zip'
adb reboot
```

After the reboot, `stopped` and `started this boot: no` are expected:

```bash
adb shell su -c 'cat /data/adb/modules/redmagic10pro_sms_fix/boot.log; getprop init.svc.vendor.imsdaemon'
```

## Measured

On the test device, 70 SMS from July to December before the fix:

- 27 arrived more than 10 minutes late, the worst after 27 hours.
- 3 were delivered again by the network, one of them three times.
- 2 multi-part messages were lost.

On the first day with the fix, all 7 SMS arrived within 6 seconds. One message
that had been stuck for 20 minutes came in 19 seconds after the modem dropped
its IMS registration.

## Limits

- No VoLTE and no Wi-Fi calling. Neither works on a GSI without the
  ImsService anyway.
- Calls, emergency calls included, use circuit-switched fallback (2G/3G), as
  they already did without the ImsService. This only works where the network
  still offers it.

## Diagnostics

`tools/` holds the two scripts used to find this:

- `sms_forensics.py` reads `mmssms.db` and reports delays and duplicates
  without printing message text.
- `persist_atoms.py` decodes Android's persisted telephony metrics: whether
  each SMS came over CS or IMS, and how long IMS was registered. On a GSI these
  often reach back months.

```bash
adb shell su -c 'cp /data/data/com.android.providers.telephony/databases/mmssms.db /data/local/tmp/ && chmod 644 /data/local/tmp/mmssms.db'
adb pull /data/local/tmp/mmssms.db && adb shell su -c 'rm /data/local/tmp/mmssms.db'
python3 tools/sms_forensics.py mmssms.db

adb shell su -c 'cat /data/user_de/0/com.android.phone/files/persist_atoms.pb' > persist_atoms.pb
python3 tools/persist_atoms.py persist_atoms.pb
```

## Layout

```
module.prop, customize.sh, common.sh, post-fs-data.sh, service.sh   the module
build.sh      packs redmagic-10-pro-sms-fix-<version>.zip
tools/        diagnostics
```

## Related

Other RedMagic 10 Pro GSI fixes:

- [In-Call Audio Fix](https://github.com/sequencode/redmagic-10-pro-call-fix) — restores mic and earpiece during phone calls
- [Bluetooth A2DP Fix](https://github.com/sequencode/redmagic-10-pro-bt-fix) — routes media audio to wireless headsets
- [UDFPS Fix](https://github.com/sequencode/redmagic-10-pro-udfps-fix) — gets the under-display fingerprint sensor working
- [UDC Selfie Fix](https://github.com/sequencode/redmagic-10-pro-udc-fix) — switches the pixels above the under-display camera off for selfies

> Aborts silently on unsupported devices.
