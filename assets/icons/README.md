# Podcast and social platform icons

These local SVGs are the unmodified monochrome icons from the official
[Simple Icons repository](https://github.com/simple-icons/simple-icons), retrieved on
2026-11-27 at commit `801eaab5b70f4933137069397ebbd2ce5f9ad56e`.

| Local file | Pinned upstream source | Upstream Git blob SHA |
|---|---|---|
| `spotify.svg` | [spotify.svg](https://github.com/simple-icons/simple-icons/blob/801eaab5b70f4933137069397ebbd2ce5f9ad56e/icons/spotify.svg) | `8d4d095f32a0e17feb002b2680931715239a3229` |
| `applepodcasts.svg` | [applepodcasts.svg](https://github.com/simple-icons/simple-icons/blob/801eaab5b70f4933137069397ebbd2ce5f9ad56e/icons/applepodcasts.svg) | `a5586f1bfa873c9fa9bf3eb6b8540cc3b7def457` |
| `youtube.svg` | [youtube.svg](https://github.com/simple-icons/simple-icons/blob/801eaab5b70f4933137069397ebbd2ce5f9ad56e/icons/youtube.svg) | `0492366a2be42c6f0372a64b8c6f4f6b2cb660f7` |
| `tiktok.svg` | [tiktok.svg](https://github.com/simple-icons/simple-icons/blob/801eaab5b70f4933137069397ebbd2ce5f9ad56e/icons/tiktok.svg) | `57ce3ae5d6e099d2681dccfb5050af2dabf5c353` |

## License and attribution

Simple Icons distributes these files under
[CC0 1.0 Universal](https://github.com/simple-icons/simple-icons/blob/801eaab5b70f4933137069397ebbd2ce5f9ad56e/LICENSE.md)
([Creative Commons reference](https://creativecommons.org/publicdomain/zero/1.0/)).
No attribution is required by CC0; provenance is retained here for maintenance.
CC0 does not grant trademark rights. The platform marks identify the destination
services and do not imply endorsement or affiliation.

The upstream icon metadata cites these brand resources:

- [Spotify design and branding](https://developer.spotify.com/documentation/general/design-and-branding/#using-our-logo)
- [Apple Podcasts identity guidelines](https://www.apple.com/itunes/marketing-on-podcasts/identity-guidelines.html#apple-podcasts-icon)
- [YouTube brand resources](https://www.youtube.com/howyoutubeworks/resources/brand-resources/#logos-icons-and-colors)
- [TikTok](https://tiktok.com)

## Integration

- Serve these files from the website's own origin. No CDN, font, script, or remote
  image is needed at runtime.
- Each file has `viewBox="0 0 24 24"` and uses the upstream black fill. Keep the
  aspect ratio; 24–28 px square is suitable beside the visible platform name on
  the cream background.
- On a dark button, the original monochrome TikTok asset can be displayed in
  white with a local CSS `filter: invert(1)`; the source SVG remains unchanged.
- When a visible platform name accompanies the icon in the same link, use
  `alt=""` and `aria-hidden="true"` on the image to avoid repeating its label.
- The files contain only `svg`, `title`, and `path` elements: no scripts,
  stylesheets, event handlers, external references, or embedded resources.
