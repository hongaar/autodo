# Design

**D1. The press is the approval.** `Put it away` requests the tools with the user as actor, so they are applied
whatever the area's trust level (AUT-004). A question on Today about a button just pressed would be noise.
Closing a todo stays the assistant's action, under the area's level, as MTR-012 has it.

**D2. Read when put away.** Marking read moves along with the move: an unread mail in the inbox is one the user
has not dealt with, as for `action` mail.

**D3. Catching up.** The put-away flag is the record. A sweep applies the actions for mail that is put away, was
never moved and is still in `INBOX`; there is no second queue.

**D4. Mail already archived stays.** Bringing it back would be a one-time bulk move in a real mailbox. It is still
listed under `For reading`, and one move can be undone under Put away.

Ports and adapters: the mail port and its IMAP adapter are unchanged; the core's plan per category gets shorter.
No data leaves the machine other than the IMAP commands of MBX-001.
