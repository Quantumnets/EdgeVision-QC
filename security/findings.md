# Security test record

**Status: not run.** The local Docker/Mosquitto runtime and credential file were not available when this project package was prepared. No broker security result is claimed.

The source includes loopback-target validation, separate MQTT identities, topic ACLs, event-size rejection, and a local edge publisher rate ceiling. These controls require configuration and verification on the user's own Docker host. Broker-side rate limiting, TLS, certificate lifecycle, API authentication, signed event provenance, and production hardening remain outside this academic lab.

Use `python -m security.local_security_tests --host 127.0.0.1` only after the local lab is running. Record actual outcome, timestamp, software versions, and any remediation here; do not change this status based on code inspection alone.

