#!/bin/sh
# Retired relay client installer. Fails closed; installs nothing.
#
# The former wrappers pointed at out-of-host proof transport, which is now
# prohibited. No mission requires this retired installer.
echo '{"status":"remote_transport_disabled","reason":"the relay installer is retired; no client is installed"}' >&2
exit 9
