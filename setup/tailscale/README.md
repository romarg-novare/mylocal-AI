# Public HTTPS access with Tailscale Funnel

Open WebUI (port 8080) is published at **https://stt-mylocal.tail1debba.ts.net**
with a free Let's Encrypt certificate. No router ports are opened.

## Install (Ubuntu 24.04 "noble")

```sh
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg \
  -o /usr/share/keyrings/tailscale-archive-keyring.gpg
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.tailscale-keyring.list \
  -o /etc/apt/sources.list.d/tailscale.list
apt-get update && apt-get install -y tailscale
```

## Log in

```sh
tailscale up --hostname=stt-mylocal
```

Open the printed link and sign in with a **personal** account (GitHub).

- Do not use the work Google/Microsoft account: it joins the company tailnet,
  which needs an IT admin to choose a plan and approve the machine.
- If the browser auto-signs into the work account, use a private window.
- After signing in, click **Connect** to authorize the device.

## Enable Funnel

```sh
tailscale funnel --bg 8080
```

The first time, it prints a link to enable Funnel on the tailnet; open it and click **Enable**.
`--bg` keeps it running in the background and across reboots.

```sh
tailscale funnel status          # show what is published
tailscale funnel --https=443 off # stop public access
```

## Rename the public hostname

```sh
tailscale set --hostname=<new-name>
tailscale funnel reset && tailscale funnel --bg 8080   # Funnel is tied to the old name
```

Then update `WEBUI_URL` / `webui.url` in Open WebUI and the link in `index.html`.

## Notes

- First request after enabling takes ~25 s while the HTTPS certificate is issued.
- Funnel exposes the Open WebUI login page to the internet: use a strong admin password
  and keep public sign-up disabled (admin creates accounts).
