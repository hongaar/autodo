# Design

- **Numbers, not addresses.** The mail's readable form (MIN-014) already holds each link's words and address. Core
  numbers them and replaces each address in the request's text by its number. The answer's number is looked up on
  this computer. A made-up number finds nothing.
- **Values.** A copied value, phone number or address is compared with the mail's text, white space aside, after
  the gateway has put hidden names and numbers back.
- **A named site wins.** A step that names a site the mail vouches for (it is in the text, in a link, or is the
  sender's domain) opens that site as named, whatever link the model picked. This works for older todos too, when
  they are opened.
- **Own site.** Two hosts are the same site when their registrable part is the same: the last two labels, or three
  under a short list of second-level endings such as `co.uk`. No new dependency.
- **Storage.** Actions are kept beside the steps in the todo's details, so stored steps stay readable.
- **Data leaving the machine.** Less than before, through the same LLM adapters. Core stays free of mail-system
  code; no port or adapter changes.
- **Left out.** A map button, which needs a choice of map service.
