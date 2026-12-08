## MODIFIED Requirements

### Requirement: WEB-003 Browser security and no external resources
Every response SHALL carry a content security policy that allows resources only from the dashboard itself and no inline scripts, SHALL forbid framing, SHALL send no referrer to other sites, and SHALL disable content sniffing. Pages behind the login, the setup wizard and the recovery pages SHALL not be cached. No page SHALL reference a resource on another host, except the data-free Google Drive picker page (INB-008, WEB-003.c).

#### Scenario: WEB-003.a Security headers
- **WHEN** any page or asset is requested
- **THEN** the response SHALL include `Content-Security-Policy` with `default-src 'self'` and `frame-ancestors 'none'`, `Referrer-Policy: same-origin` and `X-Content-Type-Options: nosniff`, and every page behind the login, every setup wizard page and every recovery page SHALL include `Cache-Control: no-store`

#### Scenario: WEB-003.b Nothing is loaded from elsewhere
- **WHEN** a browser goes through the setup wizard and then opens the home page, the settings page, the users page, the audit log and the health page
- **THEN** every resource the browser requests SHALL be served by the dashboard itself

#### Scenario: WEB-003.c The picker page alone loads Google's picker
- **GIVEN** Google Drive is connected with picker settings
- **WHEN** the picker page and the `File inbox` page are requested
- **THEN** the picker page's policy SHALL allow scripts only from itself and `https://apis.google.com` and frames only from `https://docs.google.com`, still with `frame-ancestors 'none'`, the picker page SHALL show no inbox file, document or other user data, and the `File inbox` page's policy SHALL be the one every other page has
