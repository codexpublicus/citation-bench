# Fonts

Self-hosted so the site loads nothing from a third party (`font-src 'self'`). All three families are under the SIL Open Font License 1.1; each directory has the family's `OFL.txt`.

Every file comes from [google/fonts](https://github.com/google/fonts) at commit `e7db6ca603fd4862010383ff17ffd6cc4ffac1c0`, cut down to the Latin range Google Fonts serves as `latin` and to the weights the sites use.

| File | Source | Version | Kept |
| --- | --- | --- | --- |
| `source-sans-3/source-sans-3-latin-wght400-700.woff2` | `ofl/sourcesans3/SourceSans3[wght].ttf` ([upstream](https://github.com/adobe-fonts/source-sans)) | 3.052 | weight 400 to 700, without the alternate letters and small capitals |
| `source-serif-4/source-serif-4-latin-wght400-600.woff2` | `ofl/sourceserif4/SourceSerif4[opsz,wght].ttf` ([upstream](https://github.com/adobe-fonts/source-serif)) | 4.004 | weight 400 to 600, optical size 8 to 60 |
| `source-code-pro/source-code-pro-400-latin.woff2` | `ofl/sourcecodepro/SourceCodePro[wght].ttf` ([upstream](https://github.com/adobe-fonts/source-code-pro)) | 1.026 | weight 400 |

The pages are set in Source Sans 3, with Source Code Pro for code. Source Serif 4 is there for the shared footer (`../footer.css`).
