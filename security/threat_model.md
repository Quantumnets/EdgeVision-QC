# Local-lab threat model

## Scope and assets

Scope is the isolated EdgeVision-QC Docker network and the host loopback ports. Assets are camera-frame integrity, model files, MQTT credentials, event/thumbnail integrity, API database contents, and service availability. No production network or device is in scope.

## Trust boundaries

1. Synthetic camera process to shared local frame inbox.
2. Edge inference container to Mosquitto event/summary topics.
3. Mosquitto subscriber to FastAPI persistence.
4. Host browser to localhost dashboard/API.

| Threat | Potential impact | Demo mitigation / remaining gap |
|---|---|---|
| Spoofed camera frames | False defect/no-defect result | Isolated synthetic file queue; no device identity in this demo |
| Replayed event | Duplicate record or misleading trend | QoS 1 delivery and event ID deduplication; no signed nonce or durable replay window |
| Weak/shared credentials | Unauthorized topic access | Separate local demo users and ACL; users must replace placeholders; no device certificate lifecycle |
| Cleartext MQTT | Credentials/event confidentiality risk | Demo binds broker to loopback only; TLS is documented as required outside the lab and not configured |
| Unauthorized publish | Fabricated defect event | ACL grants edge publish, API/viewer read; local authorization check still needs execution |
| Abnormal event rate | Broker/API/DB exhaustion | Edge publisher has a local 50 event/s ceiling; broker-side rate enforcement and load validation are absent |
| Oversized thumbnail/payload | Memory/storage exhaustion | Publisher and API reject payloads above 1 MB; integration test still required |
| Model/data replacement | Silent decision changes | Weights are not committed; hashes/signing, secure deployment and model governance are not implemented |
| Service outage | Missing/late dashboard events | Docker health checks and logs; no HA, alarm escalation, or operational SLO |

## Authorization rule

`security/local_security_tests.py` refuses non-loopback hosts. Run it only against the local Compose broker. Never point it at an NVIDIA, customer, school, factory, or public host. It is a student lab check, not a penetration test or security certification.

