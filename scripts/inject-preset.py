#!/usr/bin/env python3
"""Copy the repo's files/ preset into the OpenWrt tree and add optional private values.

usage: inject-preset.py <repo files dir> <openwrt files dir>

Private values come from GitHub Secrets (environment variables), never from the repo:
  PPPOE_USERNAME, PPPOE_PASSWORD   PPPoE login
  ROOT_PASSWORD_HASH               root password hash ($6$...), copy field 2 of the root line in /etc/shadow
  CF_DOH_URL                       personal Cloudflare Gateway DoH URL (https://...)

If any of them is set, the repo must be private and the release mode must be 'artifact',
otherwise the firmware (which contains them) would be downloadable by everyone.
"""
import os, re, shutil, stat, sys

src, dst = sys.argv[1], sys.argv[2]
env = os.environ.get
user, pw = env("PPPOE_USERNAME", ""), env("PPPOE_PASSWORD", "")
rhash, cf = env("ROOT_PASSWORD_HASH", ""), env("CF_DOH_URL", "")
private = any([user, pw, rhash, cf])

if not os.path.isdir(src):
    sys.exit("::error::files/ directory not found in the repository")

if private:
    if env("REPO_PRIVATE", "false") != "true":
        sys.exit("::error::Secrets are set but this repository is public. The firmware would leak them. "
                 "Use a private repository, or delete the secrets.")
    if env("RELEASE_MODE", "release") != "artifact":
        sys.exit("::error::Secrets are set: choose release = artifact (a Release would publish them).")

if bool(user) != bool(pw):
    sys.exit("::error::Set both PPPOE_USERNAME and PPPOE_PASSWORD, or neither.")

shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst, symlinks=True)

def q(v):
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'

def append(rel, text):
    with open(os.path.join(dst, rel), "a", encoding="utf-8") as f:
        f.write(text)

# PPPoE credentials
if user:
    append("etc/config/network", "\toption username %s\n\toption password %s\n" % (q(user), q(pw)))
else:
    # no credentials: do not dial on boot, fill them in LuCI and tick "Bring up on boot"
    append("etc/config/network", "\toption auto '0'\n")
    print("PPPoE credentials not provided: interface will not auto-start.")

# Cloudflare Gateway DoH
if cf:
    if not re.match(r"^https://[A-Za-z0-9.\-]+/[A-Za-z0-9._~/\-]*$", cf):
        sys.exit("::error::CF_DOH_URL must look like https://host/dns-query")
    append("etc/config/smartdns",
           "\nconfig server\n\toption enabled '1'\n\toption name 'cloudflare-doh'\n"
           "\toption ip %s\n\toption type 'https'\n" % q(cf))

# root password hash, applied on first boot
if rhash:
    if not re.match(r"^\$[0-9a-z]+\$[A-Za-z0-9./$]+$", rhash):
        sys.exit("::error::ROOT_PASSWORD_HASH has an unexpected format (expected $6$...)")
    p = os.path.join(dst, "etc/uci-defaults/20_root_password")
    with open(p, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\nsed -i 's|^root:[^:]*:|root:%s:|' /etc/shadow\nexit 0\n" % rhash)
    os.chmod(p, 0o755)

# permissions that git does not keep
for rel, mode in (("etc/dropbear", 0o700), ("etc/dropbear/authorized_keys", 0o600),
                  ("etc/crontabs/root", 0o600), ("etc/uci-defaults/10_enable_services", 0o755)):
    p = os.path.join(dst, rel)
    if os.path.exists(p):
        os.chmod(p, mode)

print("Preset injected. private values: %s" % ("yes" if private else "no"))
