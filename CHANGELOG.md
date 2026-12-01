## v1.0

- First version: stops `vendor.imsdaemon` and `vendor.ims_rtp_daemon` before
  init starts them, so the modem no longer registers for SMS over IMS without
  an ImsService to take the messages. A watcher stops them again if a vendor
  trigger brings them back, and re-registers the radio once. Steps aside when
  `org.codeaurora.ims` is installed.
