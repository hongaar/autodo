## Why
The picture you add in Your profile shows only in the Back office. The rail and the phone's menu button show
just your initial, and Your profile is two steps away (your menu, Back office, Your profile). Issue #324.

## What changes
- Your avatar at the foot of the rail and on the phone's menu button shows your picture, or your initial without
  one, and follows a change in Your profile at once.
- Your menu holds `Your profile`, `Back office` and `Log out`.
- Your profile becomes a plain page of its own at `/profile`, no longer a Back office section (the owner's
  decision in the project thread). The Back office lists eight sections.
- `GET /api/shell` says whether the user has a picture.

## Scenarios
- UIX-027.a changed (the menu's items), UIX-027.c added (your picture).
- API-006.a changed (the answer says whether there is a picture).
- CFG-007 (eight sections; CFG-007.a), CFG-032 (a page of its own; CFG-032.c added).

## Constitution check
No new data, host, effect or egress. The picture is the one USR-011 already keeps and serves to logged-in users.
