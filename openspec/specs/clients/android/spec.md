# clients/android Specification

## Purpose

Defines the autodo app for Android: a client of the household's own instance that shows that instance's own screens in a WebView, connects by the Add a phone code or a typed `https` address, trusts only what the phone trusts or the instance CA the code pinned, and adds what a phone does best: passkeys, the camera, downloads and the share sheet.

## Requirements

### Requirement: APP-001 Connect to your autodo
The app SHALL start at Connect until it has an address. It SHALL take the address from a scanned Add a phone code
(USR-012) or from a typed address. It SHALL accept only `https` addresses. It SHALL load the address only when the
phone trusts its certificate, or when the certificate's SHA-256 fingerprint equals the one the scanned code
carried, which it then keeps for that address. It SHALL never ignore a certificate error. Once loaded, the app
SHALL show the instance's own frontend.

#### Scenario: APP-001.a A scanned code
- **GIVEN** a code for `https://autodo.example-tailnet.ts.net` with no fingerprint, and a certificate the phone trusts
- **WHEN** the code is scanned
- **THEN** the app SHALL keep that address and load it, and the instance's login page SHALL show

#### Scenario: APP-001.b Not https
- **WHEN** `http://autodo.example.com` is typed
- **THEN** the app SHALL refuse it with "The address has to start with https://", keep nothing and load nothing

#### Scenario: APP-001.c A certificate the phone doesn't trust
- **GIVEN** a typed address whose certificate the phone doesn't trust and no pinned fingerprint
- **WHEN** the app connects
- **THEN** it SHALL load nothing and say the certificate is not trusted, pointing to the code in autodo

#### Scenario: APP-001.d The instance's own certificate, pinned by the code
- **GIVEN** a code for `https://autodo-home.local` with the fingerprint of the instance CA's certificate
- **WHEN** the code is scanned and the instance shows a certificate signed by that CA
- **THEN** the app SHALL load it; a certificate with any other fingerprint at that address SHALL be refused

#### Scenario: APP-001.e Change the address
- **GIVEN** the app has an address
- **WHEN** This phone → Change is used and a new address connects
- **THEN** the app SHALL keep the new address and its fingerprint, and forget the old ones

### Requirement: APP-002 Only your autodo in the app
The WebView SHALL load pages of the connected origin only. A link to any other origin SHALL open in the phone's
browser. The page SHALL reach the app's own functions only through one versioned bridge object, and only from
the connected origin.

#### Scenario: APP-002.a A link to another site
- **WHEN** the page opens `https://example.com/help`
- **THEN** the phone's browser SHALL open it, and the app SHALL stay on the instance's page

#### Scenario: APP-002.b The bridge on another origin
- **WHEN** a page of another origin is asked for the bridge
- **THEN** the bridge SHALL not be there

### Requirement: APP-003 Out of reach
When the connected address doesn't answer, the app SHALL show "I can't reach autodo" with the host name, a hint
about Tailscale and the computer autodo runs on, Try again and Change the address.

#### Scenario: APP-003.a The instance doesn't answer
- **GIVEN** a connected address that refuses the connection
- **WHEN** the app opens
- **THEN** it SHALL show "I can't reach autodo", and Try again SHALL load the address again

### Requirement: APP-004 Passkeys in the app
The WebView SHALL let the connected page create and use passkeys (WebAuthn, with PRF where the phone's
passkey provider supports it), through the phone's own passkey sheet.

#### Scenario: APP-004.a Passkeys are on for the connected page
- **WHEN** the app loads the connected address
- **THEN** web authentication support SHALL be on for the app in that WebView

### Requirement: APP-005 Files in and out
A file field on the page SHALL offer the phone's camera next to its files. A
paper's own file SHALL open in the phone's own app for its type, which may only read that file, and the page SHALL
stay. When no app opens it, and for every other download, the file SHALL be saved to Downloads under the name the
instance gives, and the app SHALL say so. The app SHALL keep a copy of the last opened paper only.

#### Scenario: APP-005.a A file field
- **WHEN** the page asks for a file that may be an image or a PDF
- **THEN** the app SHALL offer Take a photo and the phone's files, and hand the chosen file to the page

#### Scenario: APP-005.b A download
- **WHEN** the page downloads `autodo-ca.crt` from the connected origin
- **THEN** the file SHALL be saved under that name in Downloads, with the page's session

#### Scenario: APP-005.c Open the original
- **WHEN** `Open the original` of the paper `2026-12-07 Parking permit.pdf` is pressed
- **THEN** the phone's own PDF app SHALL open it under that name, and going back SHALL show the paper in autodo

### Requirement: APP-006 Share to autodo
The app SHALL appear in the phone's share sheet for files (PDF and images) and text. A shared file SHALL be shown
with "Put this in Papers?" and, once confirmed, be added to the Papers Inbox through the instance's API with the
app's session. Shared text SHALL open Find or ask with that text in it.

#### Scenario: APP-006.a A shared PDF
- **GIVEN** the app is logged in
- **WHEN** `scan-0412.pdf` is shared to autodo and Put it in is chosen
- **THEN** the instance SHALL receive it as a new paper in the Inbox, and the app SHALL say it is in the Inbox

#### Scenario: APP-006.b Shared while logged out
- **GIVEN** the app's session has ended
- **WHEN** a file is shared to autodo
- **THEN** the app SHALL show the instance's login first, then "Put this in Papers?" with the same file

#### Scenario: APP-006.c Shared text
- **WHEN** the text `parking permit renewal` is shared to autodo
- **THEN** the app SHALL open Find or ask with that text in the field

### Requirement: APP-007 This phone
The app SHALL have a This phone page, opened from the instance's menu only inside the app, with the address and
Change, the logged-in user, Log out and the app's and the instance's versions.

#### Scenario: APP-007.a This phone
- **GIVEN** the app is connected to `https://autodo.example-tailnet.ts.net` and `alex` is logged in
- **WHEN** This phone is opened
- **THEN** it SHALL show that address with Change, "Logged in as alex" with Log out, and both versions

### Requirement: APP-008 The phone's bars follow the page
The areas behind the phone's status bar and navigation bar SHALL take the colours of what is next to them: the page's
paper at the top, and at the bottom the bar with the places, or the paper where there is none. They SHALL change with
the area in view and with night shift, and the phone's own icons SHALL stay readable on them.

#### Scenario: APP-008.a Another area
- **GIVEN** the app shows Today on `mint` paper
- **WHEN** the user picks an area with `sky` paper
- **THEN** the area behind the status bar SHALL become that `sky`, and the area behind the navigation bar SHALL keep the colour of the bar with the places
