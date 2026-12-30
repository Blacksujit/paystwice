# Source of demo.gif: a real run, nothing is typed in by hand. From the repository's folder:
# docker run --rm -v "$PWD:/vhs" --entrypoint sh ghcr.io/charmbracelet/vhs -c \
#   "apt-get update -qq && apt-get install -qqy python3-pip && cp -r /vhs /tmp/p && pip install -q --break-system-packages /tmp/p && vhs docs/images/demo.tape"
Output docs/images/demo.gif
Set Width 1200
Set Height 690
Set FontSize 21
Set Padding 28
Set Theme "Catppuccin Mocha"
Set WindowBar Colorful
Set TypingSpeed 70ms
Sleep 500ms
Type "paystwice demo"
Sleep 400ms
Enter
Wait+Screen@40s /demo --safe/
Sleep 7s
