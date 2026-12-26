# Design

## The demo is the frontend on its mock answers
The frontend already runs on typed mock answers from the synthetic world (`VITE_MOCK=1`), which component tests and the
gallery use. The Android build runs that build first and packs its output in the app's assets. Nothing is written twice, and
`tsc` keeps the answers in line with the contracts.

- **Alternative: a demo instance on the internet.** Rejected in the plan: P1 allows no hosted autodo, and it must be kept up
  at all times for Google's reviews.
- **Alternative: recorded screenshots.** Rejected: reviewers have to use the features.

## In the app
- A demo screen of its own with its own WebView loads the assets from a reserved in-app origin (`WebViewAssetLoader`,
  `https://appassets.androidplatform.net`), and refuses every other request, so the demo can't reach a network or an instance.
- It never touches the saved address, fingerprint, key or cookies. The demo's own storage is cleared when it opens.
- The page gets the same bridge as an instance's page, for This phone and the colours of the bars only.
- The line "Made-up data" belongs to the app, above the page, so the frontend needs no demo design of its own.
- Paths of the frontend's own router answer with its `index.html`, as the instance does.

## What the mocks lack
9 of 233 endpoints have no mock. Live event streams aren't opened in the demo. The rest that a demo user can reach get an
answer, and a paper's own file is a synthetic PDF in the assets.

## Data that leaves the phone
None.

## Risks
- The demo ages between app releases: it is built from the same commit as the app, so it is as old as the app itself.
- A new screen without a mock would show an error in the demo: APP-010.c walks every screen in the gate.
