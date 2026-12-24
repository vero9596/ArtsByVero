# Arts by Vero

Open [index.html](index.html) in a browser. The site is static and needs no build step. The photos, illustrations, and fonts are local. Watching videos and subscribing opens YouTube.

## Publishing and updates

The GitHub Pages workflow publishes the repository root on a push to `main`. For other static hosts, keep both HTML files, both stylesheets, all four JavaScript files, the entire `assets` folder, `favicon.ico`, `robots.txt`, and `sitemap.xml` together at the site root.

- Edit the introduction, About section, subscriber milestone, and three tutorial links in `index.html`.
- Add projects inside `#artworks` in `index.html`. Copy an existing print and update its YouTube Short link, image path, description, title, and category. The first four appear by default. With JavaScript disabled, all prints link directly to their videos.
- Save each project's thumbnail as `assets/art/VIDEO_ID.webp`. The viewer centers a 3:4 image within each vertical thumbnail. The current thumbnails have black bars above and below the artwork, which stay outside the frame.
- The gallery, catalog, and subscriber milestone are curated manually. The site does not query the YouTube API.

## Search and sharing

Both pages use `https://artsbyvero.online/` as the public domain. If the domain changes, update the absolute links in the two HTML files, `robots.txt`, and `sitemap.xml`. Keep the image entries in the sitemap in sync with the homepage's artwork and tutorials. Video selections share the canonical order page.

The sharing image is `assets/share.jpg` (1200 × 630). The icon files are `assets/favicon.svg`, `assets/favicon-96.png`, `assets/apple-touch-icon.png`, and `favicon.ico`.

## Snowfall

Snow falls on both pages each December 1–25 in the visitor’s local time. The calendar in `site.js` checks at midnight and when a tab resumes. The snow disappears while a dialog is open or a form field is in focus. It stays off for visitors who prefer reduced motion. The **Hide snow** button in the footer remembers the choice for the tab when session storage is available.

## Order requests

The [order page](order.html) includes the 343 public videos and Shorts found in the [channel uploads playlist](https://www.youtube.com/playlist?list=UUBxh86kQfC00sU_fNF3b-jQ) when the catalog was built. Captions describe the thumbnail or title and are intended for searching. Each thumbnail opens the original on YouTube so customers can check what they want.

Visitors can select several projects, specify quantities, request multiple designs from a single video, and describe details such as size, color, or a timestamp. They can paste a YouTube video link into the search field for newer uploads. The site validates the link format and cannot verify channel ownership for videos outside the catalog.

The public recipient is **joshsorendes@gmail.com**. To change it, update both occurrences in `order.html`. The order code reads the address from the email preview. Customers review the draft, open their email app, and send it themselves. They can also copy the draft into webmail. Long requests use the copy-and-paste flow to prevent truncation.

The site stores selected items, quantities, and design notes in browser session storage where available. It does not save the customer's contact fields to storage. There is no order database, payment processing, automatic email delivery, or inventory tracking. Confirm pricing, availability, delivery, and payment by email.

### Adding a video to the catalog

1. Add the video ID and a short caption as a pair in `catalog.js`, following the existing examples.
2. Save its thumbnail as `assets/catalog/VIDEO_ID.webp`. A centered subject works best for the square previews.
3. To link to an item directly, use `order.html?video=VIDEO_ID#request`. Featured video IDs at the top of the catalog are listed in `order.js`.

## Sources and artwork

The creator's name and interests come from the [Arts by Vero channel](https://www.youtube.com/channel/UCBxh86kQfC00sU_fNF3b-jQ). The first-person website text and gallery captions were written for this portfolio. The 12,000-subscriber milestone is based on the channel's public subscriber count when the site was built.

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
