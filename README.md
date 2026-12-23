# Tamil Terminal Mono

Read Tamil and English together in Windows Terminal. Tamil Terminal Mono pairs Tamil syllables fitted to the terminal grid with Cascadia Mono for code. Both Regular and Bold work in the standard Windows Terminal app.

**Download both weights · இரண்டு எழுத்துருக்களையும் பதிவிறக்கவும்**

<https://github.com/0xPyAI/tamil-terminal-font/releases/download/v1.3.0/TamilTerminalMono-1.3.0.zip>

Individual TrueType files are also available.

- **Regular** · <https://github.com/0xPyAI/tamil-terminal-font/releases/latest/download/TamilTerminalMono-Regular.ttf>
- **Bold** · <https://github.com/0xPyAI/tamil-terminal-font/releases/latest/download/TamilTerminalMono-Bold.ttf>

Version 1.3.0 makes the pulli in **ண்**, **ன்** and **ள்** easier to see at small sizes. It also keeps wide forms apart in **இப்போது**, improves spacing in **புதுப்பிப்பு** and places the Tamil anusvara **ஂ** above its letter. [Compare 1.2 and 1.3 at two sizes](docs/build.md#spacing-comparison).

பதிப்பு 1.3.0-இல் **ண்**, **ன்**, **ள்** போன்ற மெய்யெழுத்துகளின் புள்ளி சிறிய அளவிலும் தெளிவாகத் தெரியும். **இப்போது**, **புதுப்பிப்பு** போன்ற சொற்களில் எழுத்துகளுக்கு இடையிலான இடைவெளியும் சீராகியுள்ளது.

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

Paste this line into PowerShell to check the result.

```powershell
Write-Output "வணக்கம், உலகம்! கணினி. நன்றி! தமிழில் எழுதுகிறேன். புதுப்பிப்பு... ௧௨௩ 123"
```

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

- Each weight covers 72 Tamil Unicode characters and 348 fitted forms. The text stays Unicode, so copying and searching work as usual.
- The cursor and selection follow the terminal grid. Letter positioning adjusts only the visible ink. Word endings can still have extra space, especially where the terminal splits text by colour, style or script.
- For the independent vowel **ஔ**, Windows Terminal can allocate two cells to the decomposed spelling **ஔ**. Use **ஔ** (U+0B94) when a single column matters.
- Tamil spacing works even when code kerning is off. Typing Tamil requires a Tamil input method.
- Tested with Windows Terminal. Other applications may shape or measure Tamil differently. To switch back, select your previous font in the same settings.

## Files and source

- The [latest release](https://github.com/0xPyAI/tamil-terminal-font/releases/latest) also includes a ZIP with offline installation instructions and the license, plus SHA-256 checksums.
- [Build and test the fonts](docs/build.md) from pinned upstream sources. The [fonts folder](fonts/) also contains both ready-to-install files.
- For display issues, include the sample text, Terminal version, font size and screen scaling in a [bug report](https://github.com/0xPyAI/tamil-terminal-font/issues/new).

## Credits and license

Tamil Terminal Mono is an independent derivative of [Cascadia Mono](https://github.com/microsoft/cascadia-code) by Microsoft and [Noto Sans Tamil](https://github.com/notofonts/tamil) by the Noto Project Authors. Tamil Cells Regular and Bold served as visual references. Both upstream fonts and this derivative use the [SIL Open Font License 1.1](OFL.txt). Each TTF includes the license and copyright notices.
