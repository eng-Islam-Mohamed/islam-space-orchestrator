# Hosted access in 0.3.0

The operator app reads the policies capability from the users response. Authentication and permissions are checked by a private service on every request. Its implementation and credentials are excluded from this package. The previous local_control module remains a separate offline operator ledger.

## Session lifecycle

New hosted users have one device by default. Login sends a random installation ID to the gateway for registration. The database retains its digest and the dashboard shows a short label. Older accounts keep their original daily quota, budget and approval state. On first 0.3 login they enroll a device. Login is required for subsequent use. Set devices explicitly to require immediate enrollment. Device IDs are not hardware attestation.

Logout closes one session. Disconnect closes all sessions. End-session closes one label. A valid token can sign in again until expiry, suspension or revocation. Rotation closes sessions and preserves the ledger. Never include credentials in command arguments. Administrator credentials are provisioned separately. The transient operator web session expires after 15 minutes.

## Admission and usage

Daily and calendar-month boundaries are UTC. Usage counts distinct jobs. A mission's AI planning call starts a job. Approve it within the same UTC day. Monthly and lifetime ceilings are additional restrictions. Zero blocks new jobs and unlimited explicitly removes an optional monthly or lifetime restriction. Expiry accepts a timestamp with timezone or never. The transactional ledger checks reservations plus settled costs and does not automatically replay an ambiguous call. Access restrictions apply on new requests. An already dispatched call can finish.

## Verification

The release exercise used a temporary user, checked pending and approved access, limited a second device, ran five jobs, raised the quota from 20 to 30, checked session termination, lifetime denial, expiry, rotation and revocation. Service tests use temporary fixtures. The offline test suite runs without real credentials.
