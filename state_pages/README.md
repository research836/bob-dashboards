# State hub pages

Keeps BOB's 50 "Dog breeders in [State]" pages (bailingoutbenji.com/research-and-data/states/) up to date from Airtable. Works like the dashboards: GitHub builds the pages, GitHub Pages hosts them, and the website reads them. Nothing here logs in to WordPress.

## How it works

1. **Monthly report** (`state-pages-report.yml`) runs on the 2nd of each month. It pulls Airtable, rebuilds every page and opens an issue listing what would change, with warnings and big number swings flagged. **It changes nothing on the website.**
2. **Publish** (`state-pages-publish.yml`) runs only when you start it: Actions tab, **State pages: publish**, Run workflow, type `publish`. It rebuilds from Airtable at that moment and saves the finished pages to `docs/state-pages/`, which GitHub Pages serves at `https://research836.github.io/bob-dashboards/state-pages/<state>.html`.
3. Each state page in WordPress holds only a shortcode, for example `[bob_state_page state="iowa"]`. A WPCode snippet (`wpcode_snippet.php`) fetches that state's file on the server, so the text is part of the page for visitors and Google. It keeps the last good copy, so a page never goes blank if GitHub is unreachable.
4. After a publish, wait about 10 minutes for GitHub Pages, then **clear the WP Rocket cache**. Clearing the cache also makes the state pages re-fetch from GitHub.

## Where the page text comes from

Wording lives in Airtable, State Requirements table, in the fields that start with "Page:" (intro, who needs a license, regulator, store note, extra FAQs, and so on). Intros can use placeholders that fill in each month: `{unlicensed}`, `{online}`, `{usda}`, `{stores}`.

**Do not edit these pages in WordPress.** Their content is just the shortcode; the visual editor breaks the layout.

The search titles and descriptions (Rank Math) don't change month to month. Current wording is in `docs/state-pages/seo.json`; if it changes, update Rank Math on each page.

## Files

- `fetch_airtable.py`: pulls the tables (uses the `AIRTABLE_TOKEN` secret, same as the dashboards).
- `compute_stats.py`: every number on the pages.
- `gen.js`: the page template.
- `job.py`: builds the pages, compares them with the live site, and writes them out on publish.
- `make_report.py`: the issue text and CSV.
- `last_published_stats.json`: written by each publish, used to spot big swings next month.
- `wpcode_snippet.php`: the WordPress shortcode (already installed in WPCode; kept here for reference).

## If a run fails

Click the failed run to see the message. "Airtable error 401/403" means the token expired or lost access to a base; see the main README. A failed run never changes the website.
