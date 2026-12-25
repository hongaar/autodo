# Runbook: the Android app on Google Play

After a stable release that changed the app, `android-play.yml` uploads it to Google Play's **internal testing**
track (spec REL-023, ADR 0022). The app has the release's version. Moving a version to production is a click in
Play Console.

Set this up once. Until the two repository variables of step 3 exist, the workflow uploads nothing and says so.

## 1. The first upload, by hand

Google Play takes uploads from a workflow only after a first one by hand.

1. In [Play Console](https://play.google.com/console), choose **Create app**: name `autodo`, an app, free.
2. Open the newest green run of
   [android-test-build](https://github.com/hongaar/autodo/actions/workflows/android-test-build.yml?query=branch%3Amain)
   and download `autodo-android-bundle`. Unzip it: inside is one `.aab` file.
3. In Play Console, open **Test and release → Testing → Internal testing** and create a release. Keep Google's own
   app signing key when it asks. Upload the `.aab` and roll the release out.
4. On the **Testers** tab, make an email list with the Google accounts that may install it, and open the opt-in link
   on each phone.

## 2. Passkeys in the Play version

Google Play signs the app again with its own keys, so autodo has to know those too. A new app gets three: a classical
and a post-quantum key for Android 17 and later, and another classical key for Android 16 and earlier. In Play Console,
open **Protected with Play → Play Store distribution → Go to Play app signing** and copy the **SHA-256** fingerprint of
each key under **App signing key** (not the upload key's). They are public. Add them to `FINGERPRINTS` in `backend/autodo/core/android_app.py`. Passkeys work in the Play version once
the instance runs a release that has it; logging in with a password works before that.

A phone with a test APK must uninstall it before installing from Google Play, because the signatures differ.

## 3. Let GitHub upload

GitHub signs in to Google with a short-lived token, only for this workflow on `main`. There is no key to store.

1. In [Google Cloud](https://console.cloud.google.com/), create a project for this, open **Cloud Shell** and paste:

   ```sh
   PROJECT_ID=$(gcloud config get-value project)
   NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
   ACCOUNT="play-upload@${PROJECT_ID}.iam.gserviceaccount.com"
   REPO=hongaar/autodo

   gcloud services enable androidpublisher.googleapis.com iamcredentials.googleapis.com sts.googleapis.com
   gcloud iam service-accounts create play-upload --display-name="autodo to Google Play"
   gcloud iam workload-identity-pools create github --location=global --display-name=GitHub
   gcloud iam workload-identity-pools providers create-oidc autodo \
     --location=global --workload-identity-pool=github \
     --issuer-uri=https://token.actions.githubusercontent.com \
     --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
     --attribute-condition="assertion.repository == '${REPO}' && assertion.workflow_ref == '${REPO}/.github/workflows/android-play.yml@refs/heads/main'"
   gcloud iam service-accounts add-iam-policy-binding "$ACCOUNT" \
     --role=roles/iam.workloadIdentityUser \
     --member="principalSet://iam.googleapis.com/projects/${NUMBER}/locations/global/workloadIdentityPools/github/attribute.repository/${REPO}"

   echo "PLAY_SERVICE_ACCOUNT = $ACCOUNT"
   echo "PLAY_WORKLOAD_IDENTITY_PROVIDER = projects/${NUMBER}/locations/global/workloadIdentityPools/github/providers/autodo"
   ```
2. In Play Console, open **Users and permissions**, invite the `PLAY_SERVICE_ACCOUNT` address, and give it, for the
   autodo app only, **View app information (read-only)** and **Release apps to testing tracks**. Nothing else.
3. On GitHub, add the two printed values under
   [Settings → Secrets and variables → Actions → Variables](https://github.com/hongaar/autodo/settings/variables/actions).
   They are not secret.

Until the app has been published, Google Play may take a release from the workflow only as a draft. The run then ends
with a warning: open **Internal testing** in Play Console and roll the release out.

## Upload a release by hand

Open [android-play](https://github.com/hongaar/autodo/actions/workflows/android-play.yml), choose **Run workflow** on
`main` and give a released version, such as `1.5.1`. Use this when an upload failed, or to upload a release whose app
didn't change. Google Play refuses a version it already has.
