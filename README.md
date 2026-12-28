# RouterPlus Pass Watcher

A small, free-tier GitHub Actions monitor for the RouterPlus $5 Pass.

It checks the official pass page every five minutes, looks for positive evidence
that the $5 card has an active purchase control, and sends one push notification
per reopening through ntfy. It does not sign in, click purchase buttons, or buy
anything.

## 1. Create your notification topic

1. Install the **ntfy** app on your phone: https://ntfy.sh/
2. Generate a long, random topic name (do not use a guessable name).
3. Subscribe to that exact topic in the app.
4. Keep the topic private. Anyone who knows it may be able to publish messages
   to it or subscribe to it.

## 2. Put this project on GitHub

1. Create a new GitHub repository.
2. Upload these project files to the repository's default branch.
3. In the repository, open **Settings → Secrets and variables → Actions**.
4. Create a repository secret named `NTFY_TOPIC`.
5. Paste your private ntfy topic name as its value.

Do not put the topic name directly in the code or commit it to the repository.

## 3. Enable and test

1. Open the repository's **Actions** tab.
2. Enable workflows if GitHub asks.
3. Open **Watch RouterPlus Pass** and select **Run workflow** to test it.
4. Check the run log. While the pass is paused, it should report that it is not
   available and should not send an alert.

Scheduled checks run every five minutes, subject to GitHub's scheduling delays.
GitHub says scheduled workflows can be delayed during high load; this is not a
guaranteed real-time service.

## How availability is detected

The monitor requires:
- no capacity-pause notice on the official page; and
- a positive purchase label in the $5 Pass card.

If the page layout changes, it fails closed (no alert) rather than guessing.
Review the GitHub Actions log if checks start failing.

## Important

- This is an unofficial page monitor, not a guarantee that checkout will work.
- A notification means "the page looks open"; verify the official page yourself.
- The workflow only reads the public pass page. It does not use your RouterPlus
  login, API key, payment details, or account.
- GitHub Actions scheduled runs are best-effort, not exact five-minute timers.
- GitHub may disable scheduled workflows in inactive public repositories after
  60 days without repository activity. Check the Actions tab occasionally.
