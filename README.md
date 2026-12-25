# Tamil Terminal Mono

Read Tamil and English together in Windows Terminal. Tamil Terminal Mono pairs Tamil syllables fitted to the terminal grid with Cascadia Mono for code. Both Regular and Bold work in the standard Windows Terminal app.

**Download both weights · இரண்டு எழுத்துருக்களையும் பதிவிறக்கவும்**

<https://github.com/0xPyAI/tamil-terminal-font/releases/download/v1.9.0/TamilTerminalMono-1.9.0.zip>

Individual TrueType files are also available.

- **Regular** · <https://github.com/0xPyAI/tamil-terminal-font/releases/latest/download/TamilTerminalMono-Regular.ttf>
- **Bold** · <https://github.com/0xPyAI/tamil-terminal-font/releases/latest/download/TamilTerminalMono-Bold.ttf>

**Version 1.9.0** gives the consonants in **கை** and **மொ** more room, opens the arch in **ணி** and shortens the long bars in **பு**, **டி** and **ரி**. Small-size adjustments help separate adjacent strokes in both weights. English text, cursor positions and column widths stay the same. [Compare 1.8 and 1.9 at 12 pt](docs/build.md#letter-widths).

**பதிப்பு 1.9.0** · **கை**, **மொ** ஆகியவற்றில் மெய்யெழுத்துக்குக் கூடுதல் இடம் கிடைக்கிறது. **ணி** எழுத்தின் மேல் வளைவு விரிவாகியுள்ளது. **பு**, **டி**, **ரி** ஆகியவற்றில் நீண்டு தெரிந்த கோடுகள் சுருக்கப்பட்டுள்ளன. சிறிய அளவிலும் அடுத்தடுத்த எழுத்துகளைப் பிரித்துப் படிப்பது எளிதாகிறது. ஆங்கில எழுத்துகளின் அகலமும் சுட்டியின் இடமும் மாறாது.

**Try it before installing.** Extract the ZIP and open **Preview.html** in your browser. Choose **Widths** or type your own text to compare Regular and Bold. You can change the size and try [narrower Tamil letters](#tamil-width). The preview works offline and leaves your Terminal settings unchanged.

**நிறுவும் முன் பார்த்துப் படிக்கலாம்.** ZIP கோப்பைப் பிரித்தெடுத்து **Preview.html** கோப்பை உலாவியில் திறக்கவும். **அகலம்** என்பதைத் தேர்ந்தெடுத்தோ உங்கள் உரையைத் தட்டச்சு செய்தோ இரண்டு எழுத்துருக்களையும் ஒப்பிடலாம். எழுத்தளவையும் தமிழ் எழுத்துகளின் அகலத்தையும் மாற்றிப் பார்க்கலாம். இணைய இணைப்பு தேவையில்லை.

### Regular

![Windows Terminal rendering the greeting வணக்கம், உலகம்! and a row of Tamil vowel signs with Tamil Terminal Mono](docs/after.png)

### Bold

![The same Tamil and English sample in Tamil Terminal Mono Bold](docs/bold.png)

### Cascadia Mono with Nirmala UI fallback

![The same sample using the default fallback on the test machine, showing overlapping Tamil letters](docs/before.png)

All three previews use the same [sample text](examples/sample.txt), 18 pt type and 125% display scaling. Windows Terminal's renderer used 18 × 35 pixel cells throughout. The fallback font can vary by computer.

## Install on Windows

1. Download and extract the ZIP. Open **TamilTerminalMono-Regular.ttf** and **TamilTerminalMono-Bold.ttf** and select **Install** for each. When upgrading, allow Windows to replace the older files.
2. Close all Windows Terminal windows and reopen the app.
3. Go to **Settings → Profiles → Defaults → Appearance → Font face**. To change only one profile, choose that profile instead of Defaults.
4. Choose **Tamil Terminal Mono** and select **Save**. Both weights share this family name. To display all text in Bold, change **Font weight** to **Bold**.

If the font is missing from the list, turn on **Show all fonts** and check that it appears in **Windows Settings → Personalization → Fonts**. A profile with its own font setting overrides Defaults.

If Terminal still shows the old spacing or reports a missing font after an upgrade, close Terminal, uninstall **Tamil Terminal Mono** in Windows Settings and install both new files again.

## தமிழில் நிறுவும் முறை

1. மேலே உள்ள ZIP கோப்பைப் பதிவிறக்கி, அதிலுள்ள கோப்புகளைப் பிரித்தெடுக்கவும்.
2. **TamilTerminalMono-Regular.ttf**, **TamilTerminalMono-Bold.ttf** ஆகிய இரு கோப்புகளையும் ஒவ்வொன்றாகத் திறந்து **Install** அழுத்தவும். பழைய பதிப்பைப் புதுப்பிக்க Windows அனுமதி கேட்டால் **Yes** அழுத்தவும்.
3. Windows Terminal சாளரங்கள் அனைத்தையும் மூடிவிட்டு மீண்டும் திறக்கவும்.
4. **Settings → Profiles → Defaults → Appearance → Font face** பகுதியில் **Tamil Terminal Mono** என்பதைத் தேர்ந்தெடுத்து **Save** அழுத்தவும்.

அனைத்து எழுத்துகளும் தடிமனாகத் தெரிய **Font weight** பகுதியில் **Bold** என்பதைத் தேர்ந்தெடுக்கவும். தமிழில் தட்டச்சு செய்யத் தமிழ் விசைப்பலகையைத் தனியாகச் சேர்க்க வேண்டும்.

புதுப்பித்த பிறகும் பழைய இடைவெளி தெரிந்தால் அல்லது எழுத்துரு கிடைக்கவில்லை என்ற பிழை வந்தால், Terminal சாளரங்களை மூடவும். Windows Settings-இல் **Tamil Terminal Mono** எழுத்துருவை நீக்கிவிட்டு இரண்டு புதிய கோப்புகளையும் மீண்டும் நிறுவவும்.

## Try it

Paste these lines into PowerShell to check the result.

```powershell
Write-Output "வணக்கம், உலகம்! கணினி. நன்றி! தமிழில் எழுதுகிறேன். புதுப்பிப்பு... ௧௨௩ 123"
Write-Output "கெ கே கை கொ கோ கௌ  |  சென்னை  கோவில்  கண்ணன்  எண்ணெய்  ஔவையார்"
Write-Output "கி கீ க்  |  நீர், மீன், வீடு  |  கிண்டி. புதுப்பிப்பு.  |  code.py"
Write-Output "கை மொ ணி பு டி ரி  |  ணீ ளௌ ஷொ ஹூ  |  கைப்பேசியில் புதுப்பிப்பு முடிந்தது."
Write-Output "1/4  𑿐  |  1/2  𑿑  |  3/4  𑿓"
```

## Tamil width

Both weights use **50** by default. The width control adjusts 43 Tamil forms, including **பு**, **டி** and **மு**. For wider letters, use **0**. For narrower letters, try **75**. In Windows Terminal's `settings.json`, merge the `axes` entry into the existing `font` object for one profile or for `profiles.defaults`. Keep your other settings.

```json
{
  "font": {
    "face": "Tamil Terminal Mono",
    "axes": { "TAML": 75 }
  }
}
```

The range is **0–100**. The ink in **பு** is about 30% narrower at 50 than at 0. It still occupies two columns, so a higher value can leave more space between letters. To restore the default, remove `TAML` or set it to `50`. [Compare 0, 50 and 100](docs/build.md#tamil-width).

**தமிழ் எழுத்துகளின் அகலம்** · இயல்பான மதிப்பு **50**. பழைய அகலத்துக்கு **0** என அமைக்கவும். **பு**, **டி** போன்ற எழுத்துகள் இன்னும் குறுகலாகத் தெரிய, `settings.json` கோப்பில் `font.axes` பகுதியில் `"TAML": 75` எனச் சேர்த்துப் பார்க்கவும். மதிப்பை 0 முதல் 100 வரை அமைக்கலாம். எழுத்து குறுகினாலும் அதற்கு ஒதுக்கப்பட்ட இடம் மாறாது. அதனால் எழுத்துகளுக்கு இடையே கூடுதல் இடைவெளி தெரியலாம்.

<details>
<summary>Optional punctuation setting in settings.json · நிறுத்தக்குறிகளுக்கான விருப்ப அமைப்பு</summary>

The new spacing works with the default settings. For tighter punctuation, try adding `"liga": 1` to `font.features` in your profile or in `profiles.defaults`. Keep any other font settings. This is an example of the profile fragment.

```json
{
  "font": {
    "face": "Tamil Terminal Mono",
    "features": { "liga": 1 }
  }
}
```

In our Windows Terminal tests, explicitly enabling this feature let the renderer position closing punctuation together with Tamil. A dot in a filename such as `தமிழில்.txt` can also move slightly towards the Tamil text. To undo the change, restore your previous `features` setting.

புதிய எழுத்துருவைப் பயன்படுத்த இந்த அமைப்பு தேவையில்லை. நிறுத்தக்குறிகள் சொல்லுக்கு இன்னும் அருகில் தெரிய வேண்டுமெனில் `font.features` பகுதியில் `"liga": 1` என்பதைச் சேர்க்கலாம். `தமிழில்.txt` போன்ற கோப்புப் பெயர்களிலும் புள்ளி சற்றே நகரலாம்.

</details>

## What to expect

- Each weight covers 72 Tamil characters in 348 fitted forms plus the 51 symbols in the [Tamil Supplement](https://www.unicode.org/Public/UCD/latest/charts/nameslist/11fc0/). For intricate historical symbols, try 16 pt or larger. The text stays Unicode, so copying and searching work as usual.
- The cursor and selection follow the terminal grid. Letter positioning adjusts only the visible ink. Word endings can still have extra space, especially where the terminal splits text by colour, style or script.
- For the independent vowel **ஔ**, Windows Terminal can allocate two cells to the decomposed spelling **ஔ**. Use **ஔ** (U+0B94) when a single column matters.
- Tamil spacing works even when code kerning is off. Typing Tamil requires a Tamil input method.
- Tested with Windows Terminal. Other applications may shape or measure Tamil differently. To switch back, select your previous font in the same settings.

## Files and source

- The [latest release](https://github.com/0xPyAI/tamil-terminal-font/releases/latest) includes a ZIP with both fonts, a bilingual preview, installation instructions and the license. SHA-256 checksums are available separately.
- [Build and test the fonts](docs/build.md) from pinned upstream sources. The [fonts folder](fonts/) also contains both ready-to-install files.
- For display issues, include the sample text, Terminal version, font size and screen scaling in a [bug report](https://github.com/0xPyAI/tamil-terminal-font/issues/new).

## Credits and license

Tamil Terminal Mono is an independent derivative of three fonts.

- [Cascadia Mono](https://github.com/microsoft/cascadia-code) by Microsoft, designed by Aaron Bell.
- [Noto Sans Tamil](https://github.com/notofonts/tamil) by the Noto Project Authors, designed by Jelle Bosma of the Monotype Design Team.
- [Noto Sans Tamil Supplement](https://github.com/google/fonts/tree/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/notosanstamilsupplement) by the Noto Project Authors, designed by Ek Type. For these 51 symbols only, the build derives Bold by thickening Regular.

Tamil Cells Regular and Bold served as visual references. All three source fonts and this derivative use the [SIL Open Font License 1.1](OFL.txt). Each TTF includes the license and copyright notices.
