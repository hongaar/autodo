# constitution: the phone tells you when something needs you

## Why
The Android app only shows what needs you when you open it. autodo asks for little, so nobody opens it on time for
the one thing that matters, and after a restart it can wait locked for days without anyone knowing.

The phone test of #270 also showed that a passkey signs in and unlocks autodo in the app. A phone therefore needs no
key slot in the vault, as #268 planned. What is left of #268 is a list of phones and a narrow way to ask for news.

## What Changes
- While you are logged in, the app can register the phone. autodo gives it a **notification key** of its own. With that key the
  phone can ask one question: is autodo locked, and if not, how many things need someone. The answer holds a
  number and one meaningless mark per thing, never a title, name, amount or area.
- The app asks about every 15 minutes, or later when the phone saves power. It shows "2 things need you" when something
  new waits, and "autodo is locked" once after a restart. Tapping opens autodo.
- Notifications are off until the user turns them on: after the first login Android asks its own question once (Android 13 and later), and This phone has the switch.
- Your profile lists your phones, with when each last asked, and Remove. Removing ends its key at once.
- **Constitution P1** (1.17): the app may also keep that key and the marks it has already shown. "keeps nothing but
  that address, its certificate fingerprint and its own settings" becomes:

  > keeps nothing but that address, its certificate fingerprint, its own settings, and what its notifications need: a key
  > from the instance that can only ask whether autodo is locked and how many things need someone, and the opaque marks of
  > the last answer. That answer and the notifications never say what those things are.

Not in this change: instant notifications (#271), choosing which things notify, quiet hours (the phone's own Do not
disturb does that).

## Capabilities
### New Capabilities
None. `platform/devices`, named in #268, is not needed.
### Modified Capabilities
- `platform/users-and-audit`: a user's phones, their keys and what a key may ask.
- `clients/android`: the periodic check, its notifications, and the switch on This phone.

## Constitution check
- **P1** changes, as above. No new outbound host, no push service and no relay: the phone asks the household's own address. No LLM egress.
- **P2**, privacy: the answer and the notification are content-free, also on a locked phone screen.
- **P3**: the key is read-only and reaches one address of the API. It cannot log in, unlock or change anything.
- **P16**, attribution: registering and removing a phone are audited.
- Nothing else is touched.

## Scenario IDs
- Added: USR-014.a to USR-014.f, APP-009.a to APP-009.g
- Modified: USR-005 (text only), APP-007.a
- Removed: none

## Impact
A table for phones in the encrypted database, four API endpoints, the "Your phones" rows in Your profile, AndroidX
WorkManager and the notification permission in the app. The screens are in the prototype approved on 2026-12-20.
