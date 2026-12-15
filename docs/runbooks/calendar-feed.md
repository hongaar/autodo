# Runbook: the calendar feed in Proton or Google Calendar

The Calendar's "Calendar app link" gives each user a link to subscribe to in a calendar app (spec
`tasks/calendar-export`). That link works at home and over your private network. Proton Calendar and Google
Calendar fetch a subscribed calendar from their own servers, so for them the link has to be on the internet.

## How it works

- In the Calendar, open **Calendar app link** and turn on **Also for Proton or Google Calendar**. autodo says
  first which data their servers will hold: the titles, times, places and areas of the events in the feed.
- While any user has it on, autodo runs a second, tiny server inside the container: the feed-only listener, on
  port `8445` (setting `calendar.public_port`). It answers `GET /feed/<token>.ics` for a user whose public feed
  is on, and a bare `404` for everything else. It serves no page, API or file of the app (constitution P1).
- At most 60 fetches per link per hour; every fetch is in the audit log with its time and client address.
- **Show only "autodo" as the title** gives every event in this feed the title `autodo` and no place. The link
  at home keeps the real titles.
- Turning it on makes a new link: only a link's hash is kept. **Make a new link** or turning the feed off stops
  the old link at once.

## Publish the listener with Tailscale Funnel

1. Publish the listener's port to this computer only, next to the app's own port:

   ```bash
   docker run -d --name autodo --restart unless-stopped \
     -p 127.0.0.1:8443:8443 -p 127.0.0.1:8445:8445 \
     -v autodo-state:/state \
     autodo:local
   ```

2. On the same computer, with Tailscale signed in and Funnel allowed for it, run once:

   ```bash
   tailscale funnel --bg --https=8443 http://127.0.0.1:8445
   ```

   The Calendar shows this command too, with the port you chose. Funnel serves it at
   `https://<computer>.<tailnet>.ts.net:8443/feed/<token>.ics`, the public URL the Calendar shows.
3. Paste the public URL in Proton Calendar (Add calendar, From URL) or Google Calendar (Other calendars, From
   URL). They fetch it every few hours, so a change shows up there later.

Keep the app itself off the internet: use `tailscale serve` (tailnet only) for the app, never `funnel`.

## Notes

- The listener answers any client that reaches its port. Publish it on `127.0.0.1` as above, so that only
  Funnel reaches it; with `-p 8445:8445` it would answer the whole LAN as well.
- Another port: change `calendar.public_port` in Settings, publish that port instead, and run the command the
  Calendar then shows.
- To stop it for everyone, each user turns the switch off; `tailscale funnel --https=8443 off` stops Funnel.
