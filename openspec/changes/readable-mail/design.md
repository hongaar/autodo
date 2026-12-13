# Design: readable mail

## Reading view
`core/mail/parse.py` gains a reader next to `text()`: the same `HTMLParser` approach, but it emits blocks
(`heading`, `paragraph`, `item`, `quote`, `pair`) whose text is a list of runs, each plain words or a link with
its address. Rules:
- dropped: `script`, `style`, `head`, `title`, `noscript`, `template`, `svg`, `img`, `form`, and elements hidden
  with `display:none`, `max-height:0` or `font-size:0` (preview text); zero-width and spacer characters.
- tables are read row by row; a row of exactly two non-empty cells, the first short (up to 40 characters), becomes
  a `pair`; other rows become paragraphs.
- links keep only `http`, `https` and `mailto` addresses; other schemes keep their words without a link.
- a text part is split on blank lines; `words (address)` and `words <address>` become a named link, a bare
  address becomes a link named by its host.
- a first block whose words equal the subject is dropped, as are empty blocks and repeated neighbours.

The frontend renders the blocks as React elements; there is no `dangerouslySetInnerHTML`. Links get
`target="_blank" rel="noopener noreferrer"`, `title` is the host. Long words wrap (`overflow-wrap: anywhere`).

## Web mail
`mail_connection.webmail` (text, `''` = none; the schema is edited in place, no migration before v1). The Mail
API builds the address from the mail's raw headers:
- Proton Mail: `X-Pm-Internal-Id` (added by Proton Bridge) → `https://mail.proton.me/u/0/all-mail/<id>`.
- Gmail: `Message-ID` and the connection's user → `https://mail.google.com/mail/?authuser=<user>#search/rfc822msgid:<id>`.

The address is built in the web adapter's Mail API from core values; core knows nothing of providers beyond the
setting's value. No request leaves the instance.

## Sheet width
`Opened` gains `reading` (UIX-031): on a wide screen its width is `clamp(456px, 40vw, 720px)`. Mail and Papers pass it.
