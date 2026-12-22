# ChaiOps Night Café · My UI/UX plan

[Open the café](https://himanshu75990.github.io/chaiops-night-cafe/) · [Try the wrong bill](https://himanshu75990.github.io/chaiops-night-cafe/#drift) · [Read the support runbook](runbook.md)

## Why I chose a chai receipt

If I order two cups of chai at ₹25 each and get a bill for ₹500, I don't need to know anything about HTTP to spot the problem. That is the idea behind this dashboard. I want someone looking at it for the first time to understand why I would stop a release, even if the server returns `200 OK`.

I designed the screen around three questions: **Can I release? What went wrong? What should I check next?**

![Price drift: all three requests return 200, but the receipt shows ₹500 instead of ₹50.](dashboard.png)

## The path I want someone to try

1. **Start with Normal.** The receipt shows ₹50 on both lines. This is the baseline.
2. **Choose Price drift.** Look at the bill first, then the third check. It says `200 · Fail`. Keeping those two facts together is the most important part of the screen.
3. **Read the next step.** The price changed to ₹250 per cup. The support action is to check the override, not restart a healthy process.
4. **Go back to normal.** The new result passes. The previous hold stays visible in the recent checks for this tab.
5. **Compare Invalid config.** This time there is no bill. The API cannot use the text `"25"` as a number. I show `—` instead of ₹0 because no quote and a free order are different things.

## What belongs on the screen

| Part | My design decision | Reason |
| --- | --- | --- |
| Release banner | Put PASS or HOLD before the explanation. | Someone on support duty needs the decision first. |
| Service checks | Show the plain-language question, endpoint and status together. | A beginner can read the question; an engineer can reproduce the request. |
| Receipt | Use a cream paper ticket, two aligned amounts and a text stamp. | A price mismatch should stand out even without colour. |
| JSON response | Keep the actual fields visible instead of replacing them with a chart. | I can point to the exact value that caused the failure. |
| Next step | Show one troubleshooting note only on HOLD. | A normal result doesn't need a warning panel. |
| Recent decisions | Keep the newest result on the right and count passes and holds. | A recovery should not hide the preceding incident. |

## Why the night theme

I wanted the screen to feel like a small café still open after dark. The shop illustration sets that scene. I kept it outside the data cards so the numbers stay readable. The background is midnight blue, the main action is warm gold, and the receipt is the lightest part of the screen. Mint and coral reinforce the result, but the words and symbols have to work without them.

On a phone I put the release decision above the illustration and the receipt before the raw JSON. On a laptop the checks, response and receipt fit side by side. I use ordinary buttons and links so the main actions also work from the keyboard.

## Two modes, two different jobs

**GitHub Pages:** I want people to explore the project without installing anything. The demo replays responses generated from the Python handlers. Scenario links are shareable, and **Back to normal** changes the example, not a live configuration. There is no live monitoring or real order processing on Pages.

**Local app:** The checker makes real HTTP requests. The screen refreshes every five seconds. I added **Pause 5s checks** because a request ID can disappear while I'm looking for its log entry. Pausing the browser does not pause the server or Prometheus. I can still use **Run check** for one fresh result.

## Checks before I ship a UI change

- Verify ₹50 produces PASS, ₹500 produces HOLD, and a missing quote never displays ₹0.
- Navigate between examples using Tab and Enter. Confirm that the active example is marked and the decision is readable without relying on colour.
- Check the narrow phone layout for clipped prices, overlapping buttons and horizontal scrolling.
- Pause the local checks, wait past the usual interval, and confirm that the request ID stays put. Run one manual check, then resume.
- Keep the public demo separate from the live server and avoid publishing credentials or private incident data.

## What I would test next

I'd ask someone to open the price-drift example without instructions and tell me what failed. If they say “the server is down,” I need to make the difference between service health and billing accuracy clearer before adding more charts.
