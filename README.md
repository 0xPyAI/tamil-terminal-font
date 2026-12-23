# Tamil Terminal Mono

Read Tamil and English together in Windows Terminal. This font fits Tamil syllables to the terminal grid while keeping the familiar Cascadia Mono shapes for code. One TrueType file works with the standard Windows Terminal app.

**Download the font · எழுத்துருவைப் பதிவிறக்கவும்**

<https://github.com/0xPyAI/tamil-terminal-font/releases/latest/download/TamilTerminalMono-Regular.ttf>

### Tamil Terminal Mono

![Windows Terminal rendering the greeting வணக்கம், உலகம்! and a row of Tamil vowel signs with Tamil Terminal Mono](docs/after.png)

### Cascadia Mono with Nirmala UI fallback

![The same sample using the default fallback on the test machine, showing overlapping Tamil letters](docs/before.png)

Both images use the same [sample text](examples/sample.txt), 18 pt type and 125% display scaling. Windows Terminal's unmodified renderer produced both images with 18 × 35 pixel cells. The fallback font can vary by computer.

## Install on Windows

1. Open **TamilTerminalMono-Regular.ttf** and select **Install**.
2. Close all Windows Terminal windows and reopen the app.
3. Go to **Settings → Profiles → Defaults → Appearance → Font face**. To change only one profile, choose that profile instead of Defaults.
4. Choose **Tamil Terminal Mono** and select **Save**.

If the font is missing from the list, turn on **Show all fonts** and check that it appears in **Windows Settings → Personalization → Fonts**. A profile with its own font setting overrides Defaults.

## தமிழில் நிறுவும் முறை

1. மேலே உள்ள இணைப்பிலிருந்து எழுத்துருவைப் பதிவிறக்கவும்.
2. **TamilTerminalMono-Regular.ttf** கோப்பைத் திறந்து **Install** என்பதைத் தேர்ந்தெடுக்கவும்.
3. Windows Terminal சாளரங்கள் அனைத்தையும் மூடிவிட்டு மீண்டும் திறக்கவும்.
4. **Settings → Profiles → Defaults → Appearance → Font face** பகுதியில் **Tamil Terminal Mono** என்பதைத் தேர்ந்தெடுத்து **Save** அழுத்தவும்.

தமிழில் தட்டச்சு செய்யத் தமிழ் விசைப்பலகையைத் தனியாகச் சேர்க்க வேண்டும்.

## Try it

Paste this line into PowerShell to check the result.

```powershell
Write-Output "வணக்கம், உலகம்! தமிழில் எழுதுகிறேன். ௧௨௩ 123"
```

<details>
<summary>Set the font in settings.json</summary>

Set `font.face` in your existing profile or in `profiles.defaults`. Keep the other settings in that object. For example, a profile's font setting can look like this.

```json
{
  "font": {
    "face": "Tamil Terminal Mono"
  }
}
```

</details>

## What to expect

- Regular weight, with 72 Tamil Unicode characters and 348 fitted forms. The text stays Unicode, so copying and searching work as usual.
- Some words leave extra space before punctuation or the next word. The cursor and selection still follow terminal cells, so they can sit ahead of the visible letters. Longer words and text split by styling can have uneven spacing.
- Keep OpenType kerning enabled for closer spacing within words. The font changes how text looks. Typing Tamil requires a Tamil input method.
- Tested with Windows Terminal. Other applications may shape or measure Tamil differently. To switch back, select your previous font in the same settings.

## Files and source

- The [latest release](https://github.com/0xPyAI/tamil-terminal-font/releases/latest) also includes a ZIP with offline installation instructions and the license, plus SHA-256 checksums.
- [Build and test the font](docs/build.md) from pinned upstream sources. The ready-to-install file is also in [fonts/TamilTerminalMono-Regular.ttf](fonts/TamilTerminalMono-Regular.ttf).
- For display issues, include the sample text, Terminal version, font size and screen scaling in a [bug report](https://github.com/0xPyAI/tamil-terminal-font/issues/new).

## Credits and license

Tamil Terminal Mono is an independent derivative of [Cascadia Mono](https://github.com/microsoft/cascadia-code) by Microsoft and [Noto Sans Tamil](https://github.com/notofonts/tamil) by the Noto Project Authors. Both upstream fonts and this derivative use the [SIL Open Font License 1.1](OFL.txt). The license and copyright notices are also embedded in the TTF.
