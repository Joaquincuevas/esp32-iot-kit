## Summary

<!-- Briefly describe what this PR changes and why. -->

Closes #

## How to test

<!-- Exact commands or steps to verify this change. -->

## Checklist

- [ ] PR is focused on a single logical change
- [ ] Firmware builds without `config.h` (`cd firmware && pio run`)
- [ ] Bridge tests pass (`cd bridge && pytest -q`)
- [ ] Compose config and Mosquitto entrypoint test pass (`docker compose config -q` and `sh infra/mosquitto/test_entrypoint.sh`)
- [ ] No secrets, `.env`, or `config.h` committed
- [ ] Updated `config.example.h`, `.env.example`, or docs if configuration or the MQTT payload changed
- [ ] Added an entry under `Unreleased` in `CHANGELOG.md` (if user-facing)
- [ ] If security-related, added the `security` label and a brief threat model above
