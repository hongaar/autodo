# On a Synology NAS

Run me for the whole household on an always-on Synology NAS, with Proton Bridge in its own container next to me,
and open me from every device at home, and [from anywhere](#tailnet) over your own tailnet.

## What you need {#needs}

- A Synology "+" model, such as the DS224+ or DS923+, with **Container Manager** from Package Center. I run on
  Intel and AMD processors only, so the ARM "value" and "j" models can't run me.
- At least 4 GB of memory. I use about 200 MB when idle and more while I read papers; Bridge needs more while it
  fetches a large mailbox for the first time.
- For Proton Mail: a paid Proton plan, which Bridge needs.

Not using Proton Mail? Leave out the `bridge` part in step 1, and step 3.

## 1. Create the project {#project}

1. In **File Station**, create the folder `docker/autodo` on a volume.
2. In **Container Manager**, go to **Project**, then **Create**. Name it `autodo`, choose the folder
   `docker/autodo`, choose **Create docker-compose.yml**, and paste:

```
services:
  autodo:
    image: ghcr.io/hongaar/autodo:stable
    container_name: autodo
    restart: unless-stopped
    ports:
      - "8443:8443"
    volumes:
      - state:/state
  bridge:
    image: ghcr.io/excavador/proton-bridge:3.27.0@sha256:25e46a991926be1d0617bcec9328a09caf671db2554776002c45e8b27eed28b1
    container_name: autodo-bridge
    restart: unless-stopped
    entrypoint:
      - /bin/sh
      - -c
      - |
        rm -f /tmp/bridge-cli /tmp/bridge.pid
        cat > /usr/local/bin/bridge-cli <<'CLI'
        #!/bin/sh
        trap 'rm -f /tmp/bridge-cli' EXIT HUP INT TERM
        touch /tmp/bridge-cli
        pid=$$(cat /tmp/bridge.pid 2>/dev/null)
        [ -n "$$pid" ] && kill "$$pid" 2>/dev/null
        while [ -n "$$pid" ] && kill -0 "$$pid" 2>/dev/null; do sleep 1; done
        entrypoint.sh init
        CLI
        chmod +x /usr/local/bin/bridge-cli
        socat TCP-LISTEN:143,fork,reuseaddr TCP:127.0.0.1:1143 &
        socat TCP-LISTEN:25,fork,reuseaddr TCP:127.0.0.1:1025 &
        trap 'kill "$$(cat /tmp/bridge.pid)" 2>/dev/null; exit 0' TERM
        while :; do
          if [ -d /root/.password-store ] && [ ! -e /tmp/bridge-cli ]; then
            proton-bridge -n & echo $$! > /tmp/bridge.pid; wait $$!; rm -f /tmp/bridge.pid
          else
            sleep 2
          fi
        done
    volumes:
      - protonmail:/root
volumes:
  state:
  protonmail:
```

3. Skip the Web Station step and finish. Container Manager fetches both and starts them. Until you log in to
   Bridge in [step 3](#mail), it waits for you and does nothing else.

The `entrypoint` part runs Bridge and adds the command `bridge-cli`, which gives you Bridge's own prompt while the
project runs.

Bridge gets no port of its own on purpose. Only I can reach it, inside the project. A published Bridge port would
put your decrypted mail on the network.

## 2. Set me up {#setup}

1. In **Container Manager**, open **Container**, then `autodo`, then **Log**. Copy the setup code and the
   fingerprint at the top.
2. On a laptop, open `https://` followed by the NAS's address and `:8443`, for example
   `https://192.168.1.20:8443`. Then [set me up](/docs/getting-started/#setup). The last step of the setup can
   take up to a minute on a NAS.
3. In the Back office, under **Settings**, turn on **Open on the home network**. Under **Names on the
   certificate**, add the NAS's address or local name, such as `192.168.1.20` or `nas.local`. Restart when I ask.
4. [Trust my certificate](/docs/getting-started/#certificate) on each device that opens me.

On a NAS, the `autodo lan` command isn't needed: the project already lets the home network in.

## 3. Connect Proton Mail {#mail}

Bridge asks for your Proton password and a 2FA code once, at its own prompt in the project.

1. In **Container Manager**, open **Container**, then `autodo-bridge`. Choose **Action**, then **Open
   terminal**. Choose the arrow next to **Create**, then **Launch with command**, and type:

   ```
   bridge-cli
   ```

2. At Bridge's `>>>` prompt, type `login`, then your Proton address and password. Proton may ask for a CAPTCHA
   first: Bridge shows a `verify.proton.me` link. Open it in any browser, solve it, and press Enter. Then type
   your 2FA code.
3. Type `info` and **copy the user name and password** it shows. That is Bridge's own IMAP password, not your
   Proton password. Ignore the address `127.0.0.1` and port `1143` it shows: I reach Bridge as `bridge`, port
   `143`.
4. Type `exit` and close the terminal. Bridge then runs for me again, and stays logged in across restarts and
   updates.
5. In the Back office, go to **Connections**, add a mailbox, and choose **Proton Mail**. I find Bridge next to me
   and fill in `bridge`, port `143`. Paste the user name and password from `info`, and
   [trust Bridge's certificate](/docs/mail/#bridge-certificate).

I read new mail from then on, every 15 minutes. Mail from before that point comes in through
[Older mail](/docs/mail/#older-mail).

Run `bridge-cli` the same way whenever you want Bridge's prompt again: `info` shows the user name and password,
`login` adds another Proton account, and `list` shows the accounts. Leave the prompt with `exit`: Bridge then
runs on its own again. Prefer SSH? Run `sudo docker exec -it autodo-bridge bridge-cli`.

A warning about `dbus-launch` at the prompt is harmless: Bridge keeps its keys on its volume.

This Bridge image is a community build of Proton's own, unmodified source, pinned by its digest so it can't
change underneath you.

If I say that **no host named bridge was found**, the Bridge container isn't running in this project. Open
**Project**, then `autodo`, and check that `autodo-bridge` runs next to `autodo`.

## Open me from anywhere {#tailnet}

To open me on your phone away from home, I put myself on your own private network with Tailscale, your
tailnet. Only your own devices on it reach me, and they still log in. Nothing of me goes on the open internet.

1. [Make a Tailscale key](/docs/calendar-feed/#tailscale-key), once. You can skip the Funnel step if you don't
   use the public calendar feed.
2. In the Back office, under **Connections**, **Tailscale**, press **Turn on** next to **Open from anywhere**, and
   paste the key. **Open on your tailnet** in **Settings** is the same switch.
3. Install the Tailscale app on your phone and log in to the same tailnet.
4. Open me at the address **Connections** shows, such as `https://autodo.your-tailnet.ts.net`. Its certificate
   is a public one, so there's nothing to trust by hand, and you can [install me as an app](/docs/getting-started/#app)
   and add a passkey there too.

To decide which of your devices may reach me, limit `tag:autodo` in your tailnet policy under **Access
controls**. This works the same on a laptop as on a NAS.

## Keep me up to date {#updates}

- **autodo:** open **Project**, then `autodo`, then **Action**, then **Stop**. Under **Image**, update
  `ghcr.io/hongaar/autodo`. Then **Action**, then **Build**. Unlike the `autodo` command, this keeps no copy of
  my data from before the update, so first check under **Connections** that your
  [online storage](/docs/cloud-storage/) has a recent copy.
- **Bridge:** Proton stops accepting Bridge versions that fall too far behind. When a new version comes out,
  put its tag and digest in the project file and **Build**. Bridge stays logged in, because its volume stays.

## Keep it safe {#safety}

- Anyone with administrator rights on the NAS can read Bridge's session and the mail it keeps. Keep DSM
  administrator accounts and SSH to the people who look after the NAS, and turn SSH off when you're done.
- My own data is encrypted. After the NAS or the container restarts, I stay locked until someone
  [logs in](/docs/getting-started/#after-restart).
- Never open port 8443 on your router, and don't put me behind DSM's reverse proxy or QuickConnect. I only ever
  answer devices on your own network, and, once you [turn it on](#tailnet), on your own tailnet.
