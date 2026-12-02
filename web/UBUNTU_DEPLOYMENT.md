# AION Workplace on an always-on Ubuntu host

The GitHub-hosted `ubuntu-latest` runner is temporary. It cannot host a persistent Workplace server. The `Deploy AION Workplace (Ubuntu)` workflow deploys the FastAPI app to the already-provisioned, always-on Ubuntu host over verified SSH and runs it as a persistent `systemd --user` service.

## Required GitHub Actions secrets

Configure these in **Settings → Secrets and variables → Actions** for this repository:

| Secret | Purpose |
|---|---|
| `AION_WORKPLACE_SSH_HOST` | DNS name or IP of the existing Ubuntu host |
| `AION_WORKPLACE_SSH_USER` | SSH account on that host |
| `AION_WORKPLACE_SSH_PRIVATE_KEY` | Private key authorized for that account |
| `AION_WORKPLACE_SSH_KNOWN_HOSTS` | Verified known-hosts entry for the host (do not use an unverified key scan) |
| `AION_WEB_USERNAME` | Workplace Basic Auth username |
| `AION_WEB_PASSWORD` | Strong Workplace Basic Auth password |
| `AION_WORKPLACE_PUBLIC_URL` | Public HTTPS URL routed to the Ubuntu host network address on port `8765` |
| `AION_WORKPLACE_SSH_PORT` | Optional SSH port; defaults to `22` |

The host must be Ubuntu with Python 3, `python3-venv`, `curl`, `tar`, `systemd --user`, and `loginctl`. The SSH account must be allowed to enable lingering with `sudo loginctl enable-linger <user>` if it is not already enabled. The Workplace app binds to `0.0.0.0:8765` on the Ubuntu host network interfaces. Configure the host firewall to permit port `8765` only from the HTTPS reverse proxy/tunnel or other trusted ingress, and route the public HTTPS hostname to the Ubuntu host network address on port `8765`. Do not expose an unauthenticated service.

Keep the existing Gemini provider configuration in `~/aion-runtime/provider.env`; the app reloads it from the persistent runtime directory. Do not put provider keys in the repository.

## Deployment and persistence

Every push to `main` deploys that exact commit. The workflow:
1. Verifies SSH host identity and confirms the remote OS is Ubuntu.
2. Writes the Workplace Basic Auth credentials to `~/aion-runtime/workplace-auth.env` with mode `0600`.
3. Transfers an immutable source release to `~/AION-Agent/releases/<commit-sha>`.
4. Creates/updates the persistent user service and checks the authenticated status endpoint through the Ubuntu host network address.
5. Checks the configured public HTTPS `/api/status` endpoint from GitHub Actions.

The service listens on all Ubuntu network interfaces at port `8765`. The public HTTPS endpoint still requires DNS, TLS termination, firewall rules, and a configured reverse proxy/tunnel. A deployment is not publicly verified unless the final workflow step succeeds.

The following runtime directories are stored outside the releases under `~/aion-runtime/shared/` and linked into each release: `data`, `assets`, `logs`, `reports`, `production`, and `promotion`. Existing contents are seeded only on first deployment and are never overwritten by later source deployments. The SQLite worker state and provider/auth environment files also remain under `~/aion-runtime`.

## Operations on Ubuntu

```bash
systemctl --user status aion-workplace.service
journalctl --user -u aion-workplace.service -n 100 --no-pager
systemctl --user restart aion-workplace.service
```

The old `Sync Local Workplace` workflow remains a separate, manually-triggered self-hosted ARM64/Termux sync path. The Ubuntu deployment does not require that local runner and does not use GitHub-hosted Actions as the persistent server.
