# Mail

How to connect a mailbox: Gmail, Proton Mail through Proton Bridge, or any other mail server that speaks IMAP.

I read your mail every few minutes, sort it and put away what needs nothing from you. I never send or delete
mail. Until you turn on **Tidy this mailbox**, I don't change anything in your mailbox at all.

## Connect a mailbox {#connect}

In the first questions, or later in the Back office under **Connections**, **Add a mailbox**. Pick what kind it
is, and I fill in the server for you:

| Kind | Password to use |
|---|---|
| Gmail | an app password, see [Gmail](#gmail) |
| Proton Mail | the password Proton Bridge shows, see [Proton Mail](#proton-bridge) |
| Another mail server | your provider's IMAP server and an app password, if your provider has them |

I try the mailbox straight away. When it works, I start with the mail that arrives from then on.

## Gmail: make an app password {#gmail}

Gmail lets other apps in only with an app password, never with your own Google password.

1. Turn on **2-Step Verification** in your Google account, if it isn't on yet.
2. In your Google account, go to **Security**, then **App passwords**, and make one named `autodo`.
3. Paste it as the password. Your own password stays with Google.

Removing that app password in your Google account cuts me off at once.

## Proton Mail: use Proton Bridge {#proton-bridge}

Proton Mail is end-to-end encrypted, so other apps read it through **Proton Mail Bridge**, an app by Proton that
runs on your computer.

1. Install Proton Mail Bridge on the computer I run on, start it and log in.
2. In Bridge, open your address and copy the **IMAP password** it shows. That is not your Proton password.
3. Choose **Proton Mail** and paste it. I look for Bridge myself; when I can't find it, start Bridge, log in,
   and try again.
4. Bridge makes its own certificate, so I ask you to [trust it](#bridge-certificate).

When Bridge isn't running, I can't read your mail. I catch up once it runs again.

Running me on a Synology NAS? Bridge runs in its own container there: tick **Proton Bridge** in
[On a Synology NAS](/docs/nas/#services).

## Trust the Bridge certificate {#bridge-certificate}

A mail server on your own computer, such as Proton Bridge, shows a certificate that no public authority signed.
I don't send your password until you tell me to trust it.

1. Compare the fingerprint I show with the one of Bridge's certificate. In Bridge's command line
   (`bridge --cli`), `cert export` saves it, and
   `openssl x509 -noout -fingerprint -sha256 -in cert.pem` shows its fingerprint.
2. When they match, press **Trust it**.

From then on I sign in only to a server that shows that exact certificate. If it changes, for example after you
reinstall Bridge, I stop and ask again. Don't trust a new certificate when nothing changed on your side.

## Older mail {#older-mail}

I start with new mail. To bring in older mail, open the mailbox under **Connections** and press
**Bring in older mail**. Say how many days back, up to a year. I count them first, and import nothing until you
say so.

## Tidy this mailbox {#tidy}

With **Tidy this mailbox** on, your inbox holds what isn't dealt with yet, and the archive holds what is.
Newsletters and other mail you don't need go to the archive at once, with the label Noise. Everything else gets a
label and stays in your inbox until you put it away in autodo, or finish its last todo. Then I mark it read and move
it to the archive. Everything I do there can be put back under **Put away**. It stays off until you
turn it on, and needs a folder for that mail on the server: the archive, unless you name another one in the mailbox's settings.

## Archive in your own mail app {#own-app}

When you archive, move or delete a mail in your own mail app, I put it away here too, at my next check. Move it back
to your inbox, and it is under **For reading** again. A todo I made from it stays until you close it. This works with
**Tidy this mailbox** on or off.

## When it doesn't work {#problems}

| I say | What to do |
|---|---|
| I can't reach it | Check that the server is running. For Proton Mail: start Bridge and log in. |
| The login failed | Paste the app password again. For Proton Mail: copy the password from Bridge again. |
| Its security certificate changed | Check why, then [trust the new one](#bridge-certificate) only if you expected it. |
| It is behind | I haven't read it for two hours. It usually catches up by itself. |

A mailbox belongs to the computer it was added on. Other computers that share the same data show it as not
reachable there.
