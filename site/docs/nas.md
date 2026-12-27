# On a Synology NAS

Run me for the whole household on an always-on Synology NAS, and open me from every device at home, and
from anywhere over your own tailnet.

## Choose your services {#services}

Tick what you need. This guide then shows only the steps for that.

::: choose Services on the NAS
- [always] **autodo**: that's me.
- [x] ollama: **Ollama**: search by meaning, so I find a mail or paper by what it's about. Runs on the NAS itself.
- [ ] bridge: **Proton Bridge**: only for Proton Mail. Gmail and other mailboxes don't need it.
:::

Each service runs in a container of its own. You can [add or remove one later](#change).

## What you need {#needs}

- A Synology "+" model, such as the DS224+ or DS923+, with **Container Manager** from Package Center. I run on
  Intel and AMD processors only, so the ARM "value" and "j" models can't run me.
- At least 4 GB of memory. I use about 200 MB when idle and more while I read papers.

::: with ollama
- About 1 GB of that memory for Ollama while it works, and 620 MB of disk for its search model.
:::

::: with bridge
- A paid Proton plan, which Bridge needs. Bridge also takes more memory while it fetches a large mailbox for the
  first time.
:::

## Create the project {#project}

1. In **File Station**, create the folder `docker/autodo` on a volume.
2. In **Container Manager**, go to **Project**, then **Create**. Name it `autodo`, choose the folder
   `docker/autodo`, choose **Create docker-compose.yml**, and paste this file. It holds the services you
   [ticked](#services):

```
services:
  autodo:
    image: ghcr.io/hongaar/autodo:stable
    pull_policy: always
    container_name: autodo
    restart: unless-stopped
    ports:
      - "8443:8443"
    volumes:
      - state:/state
::: with ollama
  ollama:
    image: ollama/ollama:0.40.25
    container_name: autodo-ollama
    restart: unless-stopped
    cpu_shares: 128
    entrypoint: ["/bin/sh", "-c", "ollama serve & sleep 5; ollama pull embeddinggemma; wait"]
    volumes:
      - ollama:/root/.ollama
:::
::: with bridge
  bridge:
    image: ghcr.io/excavador/proton-bridge:3.27.0@sha256:25e46a991926be1d0617bcec9328a09caf671db2554776002c45e8b27eed28b1
    container_name: autodo-bridge
    restart: unless-stopped
    entrypoint: ["/bin/sh", "-c", "[ -d /root/.password-store ] && exec entrypoint.sh || exec sleep infinity"]
    volumes:
      - protonmail:/root
:::
volumes:
  state:
::: with ollama
  ollama:
:::
::: with bridge
  protonmail:
:::
```

3. Skip the Web Station step and finish. Container Manager fetches everything in the file and starts it.

::: with ollama
On its first start, Ollama also fetches the search model EmbeddingGemma. That goes on in the background while you
set me up. Ollama gets no port of its own: only I can reach it, inside the project.
:::

::: with bridge
Until you [log in to Bridge](#mail), it waits for you and does nothing else. Bridge gets no port of its own on
purpose. Only I can reach it, inside the project. A published Bridge port would put your decrypted mail on the
network.
:::

## Set me up {#setup}

1. In **Container Manager**, open **Container**, then `autodo`, then **Log**. Copy the setup code and the
   fingerprint at the top.
2. On a laptop, open `https://` followed by the NAS's address and `:8443`, for example
   `https://192.168.1.20:8443`. Then [set me up](/docs/getting-started/#setup). The last step of the setup can
   take up to a minute on a NAS.
3. In the Back office, under **Settings**, turn on **Open on the home network**. Under **Names on the
   certificate**, add the NAS's address or local name, such as `192.168.1.20` or `nas.local`. Restart when I ask.
4. [Trust my certificate](/docs/getting-started/#certificate) on each device that opens me.

On a NAS, the `autodo lan` command isn't needed: the project already lets the home network in.

Gmail and most other mailboxes need nothing more on the NAS: [connect them](/docs/mail/#connect) in the Back office.

::: with ollama
## Search by meaning {#search}

Searching by meaning finds a mail or paper by what it's about, not only by its words. Ollama runs the model for it
on the NAS itself, so nothing leaves your home.

1. In **Container Manager**, open **Container**, then `autodo-ollama`, then **Log**, and wait for `success`. The
   search model is then in.
2. In the Back office, go to **Connections**, **AI**, press **Add an AI service** and choose **Ollama**, then
   **Look for it**. I find Ollama next to me as `ollama`.
3. Under **Searching by meaning**, choose `embeddinggemma`.

I then read through your mail and papers once to make them searchable. I do that in the background, one minute in
every five, so on a NAS it can take a day or more. After that, only new mail and papers need it. The line
`cpu_shares: 128` in the project file gives Ollama a low priority, so it makes way when the NAS has other work.

EmbeddingGemma understands Dutch, English and over 100 other languages. A NAS is fast enough for searching, but
too slow for a model that reads and sorts your mail: for that, [choose another model](/docs/ai-models/).
:::

::: with bridge
## Connect Proton Mail {#mail}

Bridge asks for your Proton password and a 2FA code once, in its own terminal. You log in to the Bridge that
already runs in the project, so nothing else needs installing.

1. In **Container Manager**, open **Container**, then `autodo-bridge`. Choose **Action**, then **Open
   terminal**. Choose the arrow next to **Create**, then **Launch with command**, and type:

   ```
   entrypoint.sh init
   ```

2. At Bridge's `>>>` prompt, type `login`, then your Proton address and password. Proton may ask for a CAPTCHA
   first: Bridge shows a `verify.proton.me` link. Open it in any browser, solve it, and press Enter. Then type
   your 2FA code.
3. Type `info` and **copy the user name and password** it shows. That is Bridge's own IMAP password, not your
   Proton password. Ignore the address `127.0.0.1` and port `1143` it shows: I reach Bridge as `bridge`, port
   `143`.
4. Type `exit`, close the terminal, and choose **Action**, then **Restart** for `autodo-bridge`. From then on
   Bridge runs for me, and stays logged in across restarts and updates.
5. In the Back office, go to **Connections**, add a mailbox, and choose **Proton Mail**. I find Bridge next to me
   and fill in `bridge`, port `143`. Paste the user name and password from `info`, and
   [trust Bridge's certificate](/docs/mail/#bridge-certificate).

I read new mail from then on, every 15 minutes. Mail from before that point comes in through
[Older mail](/docs/mail/#older-mail).

A warning about `dbus-launch` in the terminal is harmless: Bridge keeps its keys on its volume. Prefer SSH? Run
`sudo docker exec -it autodo-bridge entrypoint.sh init` instead of step 1.

This Bridge image is a community build of Proton's own, unmodified source, pinned by its digest so it can't
change underneath you.

If I say that **no host named bridge was found**, the Bridge container isn't running in this project. Open
**Project**, then `autodo`, and check that `autodo-bridge` runs next to `autodo`.
:::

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

After an update or a restart I come back at that address by myself, still locked, so you can log in from anywhere. If
I don't, for example because you removed me from your tailnet, log in once on your home network.

To decide which of your devices may reach me, limit `tag:autodo` in your tailnet policy under **Access
controls**. This works the same on a laptop as on a NAS.

## Add or remove a service {#change}

1. Change the ticks under [Choose your services](#services), and copy the [project file](#project) again.
2. In **Container Manager**, open **Project**, then `autodo`, then **Action**, then **Stop**. Under **YAML
   Configurations**, replace everything with the new file. Then **Action**, then **Build**.
3. Follow the steps for the service you added.

My data and your settings stay: they live on the `state` volume, which is in every version of the file.

## Keep me up to date {#updates}

**Updating keeps my data.** Everything I know, your settings and your logins live on a volume of their own,
`state`, and an update replaces only the program around it. Afterwards you
[log in](/docs/getting-started/#after-restart) and carry on where you were.

- **autodo:** [let me update at night](#nightly), when you ask me to. Or do it by hand: open **Project**, then `autodo`,
  then **Action**, then **Stop**. Then **Action**, then **Build**, which fetches my newest version. That works because
  of the line `pull_policy: always` under my `image:` line in the project file. If yours doesn't have it, add it under
  **YAML Configurations** before you build. Container Manager shows no update button for me under **Image**.

::: with ollama
- **Ollama:** put the new version in its `image:` line and **Build**. The model stays, because its volume stays.
:::

::: with bridge
- **Bridge:** Proton stops accepting Bridge versions that fall too far behind. When a new version comes out,
  put its tag and digest in the project file and **Build**. Bridge stays logged in, because its volume stays.
:::

Once a new version has opened my data, an older one refuses it, so you can't go back by hand. Never delete the
`state` volume: that does delete my data on the NAS. Keep a copy in your [online storage](/docs/cloud-storage/) in
case the NAS or its disk breaks.

### Let me update at night {#nightly}

With one task in DSM, you press **Update tonight** on Today or under **This installation**, and the NAS does the rest.
The task looks once a night. It does nothing unless someone pressed the button.

1. In DSM, open **Control Panel**, then **Task Scheduler**. Choose **Create**, **Scheduled Task**, **User-defined
   script**.
2. Under **General**, name it `Update autodo` and choose the user `root`, which Docker needs.
3. Under **Schedule**, choose **Daily**, at a quiet time such as 03:30.
4. Under **Task Settings**, paste the script below. To copy it, press **Show script**, click anywhere in it to select
   all of it, and press Ctrl+C, or Cmd+C on a Mac. To hear about it when an update fails, tick **Send run details by
   email**, and only when the script ends abnormally.

```fold Show script
#!/bin/sh
# Updates autodo, only when someone pressed Update tonight. autodo.now/docs/nas#nightly
PATH=$PATH:/usr/local/bin
C=autodo
COPY=autodo-before-update

docker exec "$C" autodo update-wanted >/dev/null 2>&1 || exit 0

label() { docker inspect -f "{{index .Config.Labels \"com.docker.compose.$1\"}}" "$C"; }
PROJECT=$(label project) DIR=$(label project.working_dir)
FILE=$(label project.config_files) SERVICE=$(label service)
STATE=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/state"}}{{.Name}}{{end}}{{end}}' "$C")
TAG=$(docker inspect -f '{{.Config.Image}}' "$C")
OLD=$(docker inspect -f '{{.Image}}' "$C")
[ -n "$PROJECT" ] && [ -n "$FILE" ] && [ -n "$SERVICE" ] && [ -n "$STATE" ] && [ -n "$OLD" ] ||
  { echo "autodo does not run in a Container Manager project"; exit 1; }

start() {
  docker compose -p "$PROJECT" --project-directory "$DIR" -f "$FILE" \
    up -d --no-deps --pull never "$SERVICE"
}
healthy() {
  n=0
  until docker exec "$C" autodo healthcheck >/dev/null 2>&1; do
    n=$((n + 1))
    [ "$n" -le 60 ] || return 1
    sleep 5
  done
}
copy() { # from, to
  docker run --rm --network none --user 0:0 --entrypoint sh -v "$1:/from:ro" -v "$2:/to" "$OLD" \
    -c 'find /to -mindepth 1 -delete && cp -a /from/. /to/'
}

if ! docker pull -q "$TAG"; then
  docker tag "$OLD" "$TAG"
  echo "the new version could not be fetched; nothing changed"
  exit 1
fi
NEW=$(docker image inspect -f '{{.Id}}' "$TAG")
[ "$NEW" != "$OLD" ] || { echo "no newer version yet"; exit 0; }
VERSION=$(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.version"}}' "$NEW")

docker stop "$C"
docker volume rm "$COPY" >/dev/null 2>&1
if ! copy "$STATE" "$COPY"; then
  docker volume rm "$COPY" >/dev/null 2>&1
  docker tag "$OLD" "$TAG"
  docker start "$C"
  echo "no copy could be made, perhaps because the disk is full; nothing changed"
  exit 1
fi

if start && healthy; then
  docker image rm "$OLD" >/dev/null 2>&1
  echo "updated to $VERSION"
  exit 0
fi

echo "$VERSION did not start; going back"
docker stop "$C"
docker tag "$OLD" "$TAG"
if copy "$COPY" "$STATE" && { start || docker start "$C"; } && healthy; then
  docker exec "$C" autodo update-wanted --went-back "$VERSION"
  echo "went back, and nothing is lost"
else
  echo "going back failed too; the volume $COPY holds the data from before the update"
fi
exit 1
```

5. Select the task and choose **Run** once. That tells me the NAS looks every night. From then on I show **Update
   tonight** when a new version is out.

To update right away, press **Update tonight**, then **Run** in Task Scheduler.

The task fetches the new version, stops me, copies my data to the volume `autodo-before-update`, and starts the new
version. If that doesn't start, it puts my data and the version from before back, and I tell you so. It keeps one
such copy, which takes as much room as my data does, and leaves Ollama and Proton Bridge alone. I only ever tell the
task that an update is wanted: which version comes, and how, is up to the NAS.

## Keep it safe {#safety}

- Keep DSM administrator accounts and SSH to the people who look after the NAS, and turn SSH off when you're done.
- My own data is encrypted. After the NAS or the container restarts, I stay locked until someone
  [logs in](/docs/getting-started/#after-restart).
- Never open port 8443 on your router, and don't put me behind DSM's reverse proxy or QuickConnect. I only ever
  answer devices on your own network, and, once you [turn it on](#tailnet), on your own tailnet.

::: with bridge
- Anyone with administrator rights on the NAS can read Bridge's session and the mail it keeps.
:::

## Uninstall me {#uninstall}

Only taking a break? Open **Project**, then `autodo`, then **Action**, then **Stop**. Everything stays, and **Start**
brings me back.

To remove me and my data from the NAS for good:

1. Think you may come back? Make a last [backup in your cloud storage](/docs/cloud-storage/#when) and keep your recovery
   sheet. After step 4 they are the only way to get your data back.
2. If you [let me update at night](#nightly), delete the task `Update autodo` in DSM's **Control Panel**, **Task
   Scheduler**.
3. In **Container Manager**, open **Project**, then `autodo`. Choose **Action**, then **Stop**, and then **Action**, then
   **Delete**.
4. Delete the volumes, which hold my data, with a DSM task that you run once. In **Control Panel**, **Task
   Scheduler**, choose **Create**, **Triggered Task**, **User-defined script**. Choose the user `root`, untick
   **Enabled**, and paste this under **Task Settings**. Then select the task, choose **Run**, and delete the task.

```
PATH=$PATH:/usr/local/bin
docker volume rm -f autodo_state autodo-before-update
::: with ollama
docker volume rm -f autodo_ollama
:::
::: with bridge
docker volume rm -f autodo_protonmail
:::
```

5. Under **Image** in Container Manager, delete `ghcr.io/hongaar/autodo` and the images of the other services. In
   **File Station**, delete the folder `docker/autodo`.

The names in step 4 are right when the project is called `autodo`, as in this guide. Your mail stays in your mailbox. For
your cloud storage, Tailscale and your devices, see [What stays elsewhere](/docs/getting-started/#uninstall-elsewhere).
