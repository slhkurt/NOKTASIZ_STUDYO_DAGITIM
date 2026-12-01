# SFTP backup credentials (host-local only)

This directory is bind-mounted read-only into the backup container. It is intentionally not used by default.

When enabling off-site replication, create these files on the production host (never commit their contents):

- `sftp_identity`: dedicated private key accepted by the remote backup account; restrict to mode `0600`.
- `known_hosts`: independently verified SSH host key entry for the exact SFTP host; restrict to mode `0644`.

Do not generate trust by running an unauthenticated `ssh-keyscan` during deployment. Obtain the host key fingerprint through an independent trusted channel and verify it before adding it to this file. Use a dedicated remote account restricted to the backup directory, disable interactive shell access where supported, and configure remote-side retention/quotas. The remote directory must already exist and be writable by that account.

The application only uploads encrypted `.enc` files and matching `.enc.hmac` sidecars. The encryption passphrase must be stored separately from both production and remote backup storage.
