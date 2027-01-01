# Getting started

From the first setup code to opening me on your phone: the steps after the install, in the order you meet them.

Not installed yet? The [install chapter](/#install) has the one command for Linux and the one for Windows.
On a NAS, follow [On a Synology NAS](/docs/nas/) instead.

## Set me up {#setup}

The install ends with my address and a **setup code**. Open the address (`autodo open` does it for you) and:

1. Paste the setup code. Lost it? `autodo token` prints it again.
2. Choose **Start fresh**. Already have autodo data in your online storage? Choose **Use your existing data**
   and follow [Restore](/docs/restore/) instead.
3. Name this computer.
4. Choose your login name and a password.
5. **Print or write down your recovery sheet.** It is the only way back in when you forget your password, and
   I show it only once. Type its last group to show you have it.

Then I ask a few questions about your mail, your AI, your backup and your papers. Skip any of them: every answer
can be changed later in the Back office.

A wrong setup code five times in a row locks the setup for 15 minutes. Every restart before the setup is done
prints a new code, and the old one stops working.

## Add a passkey {#passkey}

After your first login I offer to add a passkey: your fingerprint, your face or the screen lock of this device,
instead of your name and password. Your password stays as the backup. Manage your passkeys in the Back office,
under **Your profile**.

A passkey needs my address to have a name, such as `localhost` or `laptop.local`, not a number like
`192.168.1.20`. See [Open me on your phone](#phone).

## Log in after every restart {#after-restart}

Your data is locked whenever I start, and only your login unlocks it. Until someone logs in, I don't read mail,
make backups or do anything else on my own. After the login, whatever I missed catches up within a few minutes.
If you turned on [Open from anywhere](/docs/nas/#tailnet), you can log in from anywhere too.

Forgot your password? Press **Forgot your password?** on the login page and use the recovery key from your sheet.

## Trust my certificate {#certificate}

I make my own certificate, so a browser warns the first time you open me. To get rid of the warning on a
device, install my certificate on it once. Open my address followed by `/tls`, for example
`https://localhost:8443/tls`. You don't need to log in for that page. Then:

1. Check that the fingerprint on that page matches the one at the top of my log (`autodo logs`).
2. Download the certificate: the `.pem` file for Windows, macOS and Linux, or the `.crt` file for Android and iOS.
3. Follow the steps on that page for your system, then restart the browser.

You trust it once per device. I renew my own certificate before it runs out, and devices that trust me accept
the new one. My certificate only vouches for local names, like `laptop.local` or `192.168.1.20`, so even someone
who copied its key from this computer could never use it to stand in for another website.

## Install me as an app {#app}

Once the browser trusts my certificate, it can install me as an app with my own window and icon:

- **Chrome or Edge:** the install icon at the right of the address bar, or **Install autodo** in the menu.
- **Safari on a Mac:** **File**, then **Add to Dock**.

The app is the same autodo in its own window. It needs me to be running.

## Open me on your phone {#phone}

At first only this computer can open me. To open me from your phone or another computer at home:

1. In the Back office, under **Settings**, turn on **Open on the home network**.
2. Under **Names on the certificate**, add the names or addresses your other devices use for this computer, for
   example `laptop.local` or `192.168.1.20`. Use local names: any other name, such as one ending in `.com`, makes
   me a new certificate, which each device must trust again.
3. Let me listen on the home network as well: run `autodo lan on`. `autodo lan off` makes me listen on this
   computer only again.
4. [Trust my certificate](#certificate) on the other device, and open me at the name you added.

I only ever answer devices on your own network. To open me away from home too, put me on your own tailnet:
see [Open me from anywhere](/docs/nas/#tailnet), which works the same on this computer.

## Update me {#update}

When a new version is out, I say so on Today and in the Back office, under **This installation**. Press **Update** there
on the computer I run on. Your browser asks to open autodo: allow it, and answer `y` in the window that opens. I copy
your data first, and go back by myself when the new version doesn't start. It takes a few minutes, and then you log in
again.

No **Update** button? It shows only at `https://localhost`, on the computer I run on. From another device, or when I run
in WSL, run `autodo upgrade` on that computer. On a NAS, [let me update at night](/docs/nas/#nightly).

## Uninstall me {#uninstall}

On a NAS, follow [Uninstall me](/docs/nas/#uninstall) there. On a computer, choose what should happen to your data:

- **Keep it:** run `autodo uninstall`. I'm gone, and my data stays on this computer in the volume `autodo-state`. When
  you install me again, I carry on with it.
- **Remove it too:** run `autodo uninstall --purge`, and type `autodo` when it asks. This can't be undone. Only a
  [backup in your cloud storage](/docs/cloud-storage/), together with your password or recovery key, brings the data
  back.

### What stays elsewhere {#uninstall-elsewhere}

Neither touches anything outside autodo. Your mail stays in your mailbox. Remove the rest yourself if you don't want it
anymore:

- **Cloud storage:** the folders with your backup and your papers. Keep them if you may come back, or if another
  computer still uses them.
- **Papers on this computer:** the folder with the readable copy, if you chose one.
- **Tailscale:** the machines `autodo` and `autodo-feed`, and the key, in the Tailscale admin console.
- **Your devices:** the installed app, and my certificate where you trusted it.

## Without the autodo command {#by-hand}

You can also run me with Docker or Podman yourself:

```
docker run -d --name autodo --restart unless-stopped \
  -p 127.0.0.1:8443:8443 -v autodo-state:/state ghcr.io/hongaar/autodo:stable
```

Use the tag `next` instead of `stable` for the previews.

- `/state` has to be a named volume. I refuse to start without one, because my data would be lost with the
  container. A folder works too if user 10001 can write it, but never one inside a git repository.
- Keep `127.0.0.1:` in front of the port unless you want me on the home network.
- `docker logs autodo` shows the setup code. To upgrade, pull the new image and run the same command again; the
  volume keeps your data.
- To uninstall, run `docker rm -f autodo`. That keeps your data. `docker volume rm autodo-state` deletes it for good.
