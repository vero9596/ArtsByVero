# Arts by Vero

Open [index.html](index.html) in a browser. The site is static and needs no build step. The photos, illustrations, and fonts are local. Watching videos and subscribing opens YouTube.

## Publishing and updates

The [Pages workflow](.github/workflows/static.yml) checks the [public YouTube feed](https://www.youtube.com/feeds/videos.xml?channel_id=UCBxh86kQfC00sU_fNF3b-jQ) every half hour, at 13 and 43 minutes past the hour. It also runs on pushes to `main` and on demand from [GitHub Actions](https://github.com/vero9596/ArtsByVero/actions/workflows/static.yml). YouTube and GitHub can each introduce delays.

- The [importer](.github/scripts/sync_youtube.py) adds unseen video IDs, captions, formats and gallery categories to `catalog.js` and downloads WebP thumbnails to `assets/catalog/`. The order page shows the three latest additions first, followed by featured projects and the rest of the catalog.
- Each regular upload takes the first tutorial slot and pushes the oldest of the three off the homepage. Older projects remain available to order.
- The workflow updates the image sitemap, commits new projects to `main` with the built-in GitHub token and publishes the updated site in the same run. Scheduled checks skip deployment when the published catalog and channel totals are current. No YouTube API key or visitor-side requests to YouTube are needed.
- The feed currently covers 15 recent uploads. After a long outage, compare the catalog with the [uploads playlist](https://www.youtube.com/playlist?list=UUBxh86kQfC00sU_fNF3b-jQ) for missed projects. [GitHub can disable schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) after 60 days of inactivity in a public repository.

Use **Run workflow** on `main` to check immediately. The workflow needs permission to push to `main` and deploy to Pages. If a thumbnail is unavailable, the importer leaves the current catalog in place and tries again on the next run. A normal push can still publish site edits during a YouTube outage.

### Art gallery

The [gallery](https://artsbyvero.online/#gallery) opens with the first four handpicked pieces in `index.html`. **Show more art** keeps all 16 selected pieces in order, then shows standalone image posts and the remaining videos and Shorts from `catalog.js`, newest first within each group. Each video appears once, with the original image and caption taking priority for featured work. The browser loads additional images as visitors scroll.

The importer also checks the latest page of the public [Posts tab](https://www.youtube.com/@ArtsbyVero/posts). When a post links to a video, the importer adds the post ID to that video's row in `catalog.js`. **View post** in the artwork viewer opens the original post and its photos. The existing 10K celebration post was matched manually to its Short. Standalone photo posts use the first photo as a cover and link to the full post. Polls and text-only updates are skipped. If YouTube changes the page format or the tab is unavailable, video imports can still proceed.

The filters use the saved category for each piece. New uploads get a category from title keywords. Mixed or unrecognized work appears under **All**. To correct a category, edit the fourth field in the catalog or `data-category` for a handpicked piece or image post in `index.html`.

### Shorts slider

The [homepage slider](https://artsbyvero.online/#shorts) shows every catalog entry marked `short`, newest first. The original 333 IDs were checked against the [channel’s Shorts tab](https://www.youtube.com/@ArtsbyVero/shorts). Future uploads are classified by the YouTube feed’s link. A regular video with a `#shorts` hashtag stays in the regular catalog.

Swipe the row, use the arrows, or drag the position control to jump through the collection. With a card focused, use the left and right arrow keys or Home and End. Each thumbnail opens the original Short on YouTube. The bag beside the caption opens an order request for that project. Local thumbnails load as needed.

### Channel totals

The [homepage section](https://artsbyvero.online/#channel-stats) shows subscribers, total views and public videos from the [channel's About panel](https://www.youtube.com/channel/UCBxh86kQfC00sU_fNF3b-jQ/about). [YouTube rounds public subscriber totals](https://support.google.com/youtube/answer/6051134?hl=en) to three significant figures. The public video count can differ from the order catalog, which retains older projects.

GitHub Actions schedules a check every five minutes, including the two upload checks each hour. [GitHub may delay scheduled runs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). When a number changes, [the stats script](.github/scripts/channel_stats.py) updates the published HTML and `channel-stats.json` together. Stats-only updates go directly into the Pages deployment and leave the repository unchanged.

The browser checks the site's JSON every minute while the page is visible and when a visitor returns. **Updated** shows the last change in the visitor's local time. If the source is unavailable or its format changes, the workflow logs a warning and reuses the previous published numbers when available. The checked-in HTML and JSON provide an offline fallback. Run `python3 -B .github/scripts/channel_stats.py` from the repository root to refresh that fallback locally.

### Editing the site

Pull the latest `main` before editing because the workflow commits new projects there. The importer leaves existing IDs and captions alone, including when YouTube titles change or videos disappear. Edit captions in `catalog.js` and their homepage cards in `index.html` as needed. Keep the section comments, stats element IDs and card structure intact. Place permanent gallery pieces between `<!-- Featured art -->` and `<!-- Image posts -->`. Edit the introduction and About section manually.

Run `python3 -B -m unittest discover -s .github/scripts` for offline tests. To import new projects locally, run `python3 .github/scripts/sync_youtube.py` from the repository root with Python 3.10 or later. Review the changes before committing. Both commands use only the standard library.

For other static hosts, keep both HTML files, both stylesheets, all six JavaScript files, `channel-stats.json`, the entire `assets` folder, `favicon.ico`, `robots.txt`, and `sitemap.xml` together at the site root.

## Search and sharing

Both pages use `https://artsbyvero.online/` as the public domain. If the domain changes, update the absolute links in the two HTML files, `robots.txt`, and `sitemap.xml`. Keep the image entries in the sitemap in sync with the homepage's artwork and tutorials. Video selections share the canonical order page.

The sharing image is `assets/share.jpg` (1200 × 630). The icon files are `assets/favicon.svg`, `assets/favicon-96.png`, `assets/apple-touch-icon.png`, and `favicon.ico`.

## Loading artwork

Both pages preload the palette and main fonts. The homepage also preloads Vero’s illustration. The loading screen fades out once the scripts, fonts and images in view are ready, with a four-second fallback if a request stalls. It stays hidden when JavaScript is disabled. The palette and transitions respect reduced motion.

Use `loadArtwork(image, src)` from `site.js` when creating or changing an artwork thumbnail. Keep its frame sized in CSS so that loading the image does not move nearby content.

## Snowfall

Snow falls on both pages each December 1–25 in the visitor’s local time. The calendar in `site.js` checks at midnight and when a tab resumes. The snow disappears while a dialog is open or a form field is in focus. It stays off for visitors who prefer reduced motion. The **Hide snow** button in the footer remembers the choice for the tab when session storage is available.

## Order requests

The [order page](order.html) started with 343 public videos and Shorts from the channel. Captions describe the thumbnail or title and are intended for searching. Each thumbnail opens the original on YouTube so customers can check what they want.

Visitors can select several projects, specify quantities, request multiple designs from a single video, and describe details such as size, color, or a timestamp. They can paste a YouTube video link into the search field for newer uploads. The site validates the link format and cannot verify channel ownership for videos outside the catalog.

The public recipient is **joshsorendes@gmail.com**. To change it, update both occurrences in `order.html`. The order code reads the address from the email preview. Customers review the draft, open their email app, and send it themselves. They can also copy the draft into webmail. Long requests use the copy-and-paste flow to prevent truncation.

The site stores selected items, quantities, and design notes in browser session storage where available. It does not save the customer's contact fields to storage. There is no order database, payment processing, automatic email delivery, or inventory tracking. Confirm pricing, availability, delivery, and payment by email.

### Manually adding a missed video

1. Add a row to `catalog.js` in newest-first order using `["VIDEO_ID","Caption","short","Drawing"]`. Use `video` for regular uploads. Choose `Drawing`, `Painting`, `Paper craft` or `Art` for the fourth field. Optional post IDs go after the category. The gallery includes the new row automatically and the slider includes Shorts.
2. Save its thumbnail as `assets/catalog/VIDEO_ID.webp`. A centered subject works best for the square previews.
3. To link to an item directly, use `order.html?video=VIDEO_ID#request`. Featured video IDs at the top of the catalog are listed in `order.js`.

## Sources and artwork

The creator's name and interests come from the [Arts by Vero channel](https://www.youtube.com/channel/UCBxh86kQfC00sU_fNF3b-jQ). The first-person website text and original gallery captions were written for this portfolio.

Gallery and tutorial images are optimized copies of public thumbnails from Veronica's [Shorts](https://www.youtube.com/@ArtsbyVero/shorts) and [videos](https://www.youtube.com/@ArtsbyVero/videos). Each filename uses the original YouTube video ID. The photo in `assets/veronica.webp` comes from the [1,000 subscribers celebration](https://www.youtube.com/watch?v=XHoTzzc_8vM).

DM Sans, Fraunces, Mr Dafoe, and Caveat are self-hosted. Their licenses are included in `assets/fonts`.

## Homepage illustration

The built-in image generation tool created [assets/vero.webp](assets/vero.webp) using the channel avatar as the character reference. The illustration is a separate website graphic. The gallery features the channel’s own work.

### Generation prompt

```text
Use case: illustration-story. Asset type: standalone wide 4:3 hero illustration for an artist portfolio, on pure WHITE paper. Use the attached YouTube avatar solely as a character reference. Reinterpret this artist character in a gorgeous fresh traditional watercolor and ink illustration. Remove every word and all logo elements. The young adult woman has long voluminous wavy chocolate brown hair with honey highlights, side part, warm tan skin, delicate gold hoop earrings, dark purple glasses and a sunny golden yellow rolled sleeve t-shirt lightly flecked with paint. She leans over an open, slightly angled white sketchbook on a white table and looks down with a joyful, gentle, relaxed smile as she uses a slim paintbrush in her right hand to paint poppy flowers in vivid coral pink with green leaves on the page. Her other hand rests naturally on the paper. Hair strands softly flowing to the right. At the far right on the table is a blue paint-spattered ceramic jar full of colorful wooden paintbrushes. A small well-used watercolor palette and a few colored pencils in the foreground. One beautiful free-flying orange monarch butterfly floats just to the left of her face with breathing room. Behind her a dynamic irregular cloud of loose expressive watercolor washes splashed onto the paper: cobalt blue and bright sky blue on the left, sunny yellow behind her hair, bright coral pink, fuchsia and lavender on right, scattered pigment drops. A few tiny hand drawn golden sparkle doodles. 
Style: very high quality contemporary watercolor portrait illustration, detailed hand-drawn delicate dark sepia pencil line work, soft translucent washes with crisp vibrant accents, luminous warm light from upper left, textured drybrush, granulation, ink spatters. Beautifully drawn expressive stylized face with natural proportions and detailed eyes. Warm, exuberant and personal. Avoid 3D, photorealism, vector art, heavy outlines or shiny digital rendering. 
Composition: landscape format approx 4:3. Hero waist-up figure is the large dominant focal point centered, with the sketchbook clearly visible in the bottom foreground. Fill the frame but contain the ENTIRE painting on pure white, with all edges fading out organically to PURE WHITE on every side, only a narrow white margin. No cutoffs. No background room, no borders, no frame, no text, no letters, no watermark or signature.
```
