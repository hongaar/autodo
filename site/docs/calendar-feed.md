# Calendar feed

How to see autodo's events and deadlines in your own calendar app, including Proton Calendar and Google Calendar.

On **Calendar**, **In your own calendar app** makes a link that your calendar app subscribes to. It stays up to
date by itself. Copy it when I show it: I show a link only once. **Make a new link** stops the old one.

## In a calendar app at home {#link}

The link works at home and over your own private network. Paste it in your calendar app as a calendar from a URL.
Apple Calendar, Thunderbird and most phone calendar apps fetch it themselves, from where you are.

## For Proton Calendar or Google Calendar {#public}

Proton and Google fetch a calendar from their own servers, not from your phone, and their servers can't reach
your home. **Also for Proton or Google Calendar** puts this one read-only link on the internet for them, with
Tailscale Funnel. Nothing else of autodo is reachable from the internet, and their servers then hold the titles,
times and areas of these events.

1. [Make a Tailscale key](#tailscale-key), once.
2. Turn on **Also for Proton or Google Calendar**, and paste the key.
3. Wait up to a minute while I put the link on the internet.
4. Add the link, which looks like `https://autodo-feed.your-tailnet.ts.net/feed/…`, to your calendar:
   - In Proton Calendar: **Add calendar**, then **From URL**.
   - In Google Calendar: **Other calendars**, then **From URL**.

They check the link every few hours, so a change can take a while to show.

## Make the Tailscale key {#tailscale-key}

You need a free Tailscale account. In the Tailscale admin console:

1. Under **Access controls**, add the tag `tag:autodo` to your tailnet policy, with you as its owner:

   ```
   "tagOwners": { "tag:autodo": ["autogroup:admin"] },
   ```

2. In the same policy, allow Funnel for that tag:

   ```
   "nodeAttrs": [{ "target": ["tag:autodo"], "attr": ["funnel"] }],
   ```

3. Under **DNS**, make sure **MagicDNS** and **HTTPS Certificates** are on. Funnel needs both.
4. Under **Settings**, **Keys**, generate an auth key. Make it **Reusable**, as I join your tailnet once for this link
   (`autodo-feed`) and once for [opening me from anywhere](/docs/nas/#tailnet) (`autodo`). Under **Tags** pick
   `tag:autodo`.
5. Copy the key and paste it in autodo the first time you turn on **Also for Proton or Google Calendar**.

I keep the key locked and never show it again. Change or remove it in the Back office under **Connections**,
**Tailscale**. Removing it takes the link off the internet. The same key also [opens me from anywhere](/docs/nas/#tailnet)
on your tailnet, if you turn that on.

To take the link off the internet for a while, press **Pause** there. Everyone's link stays the same and works
again once you press **Turn on again**.

## What the warnings mean {#warnings}

| I say | What to do |
|---|---|
| There's no Tailscale key yet | Turn **Also for Proton or Google Calendar** off and on, and paste a key. |
| Tailscale refused the key | The key was removed or ran out. [Make a new one](#tailscale-key) and paste it under **Connections**. |
| Tailscale doesn't allow Funnel for this key's tag yet | Allow Funnel for `tag:autodo` in your tailnet policy, and turn on HTTPS Certificates (steps 2 and 3 above). |
| Paused in Connections | Press **Turn on again** under **Connections**, **Tailscale**, **Calendar feed**, when you want the link back. |
| I can't reach Tailscale right now | Check this computer's internet. I keep trying while the switch is on. |
