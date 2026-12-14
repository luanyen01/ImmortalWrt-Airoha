# My XG-040G-MD fork

Builds ImmortalWrt for the Nokia XG-040G-MD (ubi layout), English LuCI, timezone Asia/Ho_Chi_Minh (UTC+7),
with PPPoE, SmartDNS and AdBlock Fast preconfigured from my backup.

## Files
- `.github/workflows/immortalwrt-airoha.yml` - the build workflow
- `config/xg-040g-md-master.config` - package selection
- `files/` - preset configuration baked into the firmware (network, dhcp, firewall, smartdns, adblock-fast, system, ...)
- `scripts/inject-preset.py` - copies `files/` into the build and adds optional private values

## Public fork (default)
Nothing private is in the repo. After flashing:
1. Open LuCI, set the root password.
2. Network -> Interfaces -> PPPoE -> enter username/password, tick "Bring up on boot", save and apply.
SSH works with the key in `files/etc/dropbear/authorized_keys` (password login is off).

## Private repo (fully ready after flashing)
Create a private copy of this repo (a fork of a public repo cannot be made private).
Add these under Settings -> Secrets and variables -> Actions, then run with `release = artifact`:
- `PPPOE_USERNAME`, `PPPOE_PASSWORD`
- `ROOT_PASSWORD_HASH` - field 2 of the `root` line in `/etc/shadow` on the router
- `CF_DOH_URL` - optional, your Cloudflare Gateway DoH URL

The build refuses to run with secrets on a public repo or with `release = release`.
