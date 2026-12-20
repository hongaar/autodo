# On a Synology NAS

Run me for the whole household on an always-on Synology NAS, with Proton Bridge in its own container next to me,
and open me from every device at home, and [from anywhere](#tailnet) over your own tailnet.

## What you need {#needs}

- A Synology "+" model, such as the DS224+ or DS923+, with **Container Manager** from Package Center. I run on
  Intel and AMD processors only, so the ARM "value" and "j" models can't run me.
- At least 4 GB of memory. I use about 200 MB when idle and more while I read papers; Bridge needs more while it
  fetches a large mailbox for the first time.
- For Proton Mail: a paid Proton plan (Bridge needs one), and SSH to the NAS for Bridge's one-time login:
  **Control Panel**, then **Terminal & SNMP**, then **Enable SSH service**.

Not using Proton Mail? Leave out step 1 and the `bridge` part in step 2.

## 1. Log in to Bridge once {#bridge-login}

Bridge asks for your password and a 2FA code once, so that runs in a terminal. Connect to the NAS over SSH and run:

```
sudo docker volume create autodo_protonmail
sudo docker run --rm -it -v autodo_protonmail:/root \
  ghcr.io/excavador/proton-bridge:3.27.0@sha256:25e46a991926be1d0617bcec9328a09caf671db2554776002c45e8b27eed28b1 init
```

At Bridge's `>>>` prompt:

1. Type `login`, then your Proton address and password. Proton may ask for a CAPTCHA first: Bridge shows a
   `verify.proton.me` link. Open it in any browser, solve it, and press Enter. Then type your 2FA code.
2. Type `info` and **copy the user name and password** it shows. That is Bridge's own IMAP password, not your
   Proton password. Ignore the address `127.0.0.1` and port `1143` it shows: on the NAS I reach Bridge as
   `bridge`, port `143`.
3. Type `exit`. Bridge then runs in the project of step 2, and only one Bridge may use this volume at a time.

A warning about `dbus-launch` is harmless: Bridge keeps its keys on the volume.

This Bridge image is a community build of Proton's own, unmodified source, pinned by its digest so it can't
change underneath you.

## 2. Create the project {#project}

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
    volumes:
      - protonmail:/root
volumes:
  state:
  protonmail:
    name: autodo_protonmail
    external: true
```

3. Skip the Web Station step and finish. Container Manager fetches both and starts them.

Bridge gets no port of its own on purpose. Only I can reach it, inside the project. A published Bridge port would
put your decrypted mail on the network.

## 3. Set me up {#setup}

1. In **Container Manager**, open **Container**, then `autodo`, then **Log**. Copy the setup code and the
   fingerprint at the top.
2. On a laptop, open `https://` followed by the NAS's address and `:8443`, for example
   `https://192.168.1.20:8443`. Then [set me up](/docs/getting-started/#setup). The last step of the setup can
   take up to a minute on a NAS.
3. In the Back office, under **Settings**, turn on **Open on the home network**. Under **Names on the
   certificate**, add the NAS's address or local name, such as `192.168.1.20` or `nas.local`. Restart when I ask.
4. [Trust my certificate](/docs/getting-started/#certificate) on each device that opens me.

On a NAS, the `autodo lan` command isn't needed: the project already lets the home network in.

## 4. Connect Proton Mail {#mail}

In the Back office, go to **Connections**, add a mailbox, and choose **Proton Mail**. I find Bridge next to me
and fill in `bridge`, port `143`. Paste the user name and password from `info`, and
[trust Bridge's certificate](/docs/mail/#bridge-certificate). I read new mail from then on, every 15 minutes.
Mail from before that point comes in through [Older mail](/docs/mail/#older-mail).

If I say that **no host named bridge was found**, the Bridge container isn't running in this project. Open
**Project**, then `autodo`, and check that `autodo-bridge` runs next to `autodo`.

## Open me from anywhere {#tailnet}

To open me on your phone away from home, I go on your own private network with Tailscale, your tailnet. Only
your own devices on it reach me, and they still log in. Nothing of me goes on the open internet. There are two
ways, and either one is enough.

### With my own Tailscale {#tailnet-own}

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

### With the Tailscale on your NAS {#tailnet-nas}

Already run the Tailscale package on your NAS? Then the NAS can hand me to your tailnet under its own name, and
I need no key of my own.

1. In the Tailscale admin console, under **DNS**, turn on **MagicDNS** and **HTTPS Certificates**, once.
2. Tell the NAS's Tailscale to pass its HTTPS address on to me. In DSM, open **Control Panel**, then
   **Task Scheduler**, then **Create**, **Triggered Task**, **User-defined script**. Name it `autodo on tailnet`,
   pick the user `root` and the event **Boot-up**, and under **Task Settings** put:

   ```sh
   /var/packages/Tailscale/target/bin/tailscale serve --bg https+insecure://localhost:8443
   ```

   Save it, select it and press **Run** once. Tailscale keeps the setting from then on.
3. Find the NAS's name in the Tailscale admin console under **Machines**, such as
   `nas.your-tailnet.ts.net`. In my **Settings**, add it to **Names on the certificate**. Without it, passkeys
   don't work there. It works at once, so the restart I ask for can wait.
4. On your phone, open `https://nas.your-tailnet.ts.net`. The certificate is the NAS's public one from Tailscale,
   so there's nothing to trust by hand. You can install me as an app and add a passkey there.

Every device that may reach the NAS on your tailnet can reach me this way, so limit the NAS in your tailnet
policy if you want fewer. The public [calendar feed](/docs/calendar-feed/) still needs my own Tailscale. To stop,
run `/var/packages/Tailscale/target/bin/tailscale serve reset` the same way, and delete the task.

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
- Never open port 8443 on your router, and don't put me behind DSM's reverse proxy, QuickConnect or Tailscale
  Funnel. I only ever answer devices on your own network, and, once you [turn it on](#tailnet), on your own
  tailnet.
