# Kahaani Pitara brand art

`art.html` draws the YouTube banner and Facebook cover (same Baloo 2 font as the videos, art from `../kahaani-pitara-dp.png`).
Query params: `w`/`h` canvas, `sw`/`sh` the box every device shows.

```bash
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; U="file://$PWD/art.html"
"$C" --headless=new --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=3000 --window-size=2560,1440 --screenshot=$PWD/yt-banner.png "$U?w=2560&h=1440&sw=1440&sh=375"
"$C" --headless=new --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=3000 --window-size=1640,924 --screenshot=$PWD/fb-cover.png "$U?w=1640&h=924&sw=1300&sh=380"
```

`yt-watermark.png` is ready, but YouTube does not show watermarks on made-for-kids channels.
