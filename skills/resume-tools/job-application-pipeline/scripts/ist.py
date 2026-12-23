import json, os, subprocess, time
BROWSER = os.environ.get("JOB_BROWSER", "Brave Browser")  # any Chromium browser with AppleScript, e.g. "Google Chrome"

HERE = os.path.dirname(os.path.abspath(__file__))


def osa(s):
    r = subprocess.run(["osascript", "-e", s], capture_output=True, text=True)
    return r.stdout.strip() or r.stderr.strip()


def find_tab(substr="interstride"):
    out = osa(f'''tell application "{BROWSER}"
repeat with w from 1 to (count of windows)
repeat with t from 1 to (count of tabs of window w)
if (URL of tab t of window w) contains "{substr}" then return (w as string) & "," & (t as string)
end repeat
end repeat
return ""
end tell''')
    w, t = out.split(",")
    return int(w), int(t)


W, T = find_tab()


def run_js(js):
    p = os.path.join(HERE, "_tmp.js")
    open(p, "w").write(js)
    return osa(f'tell application "{BROWSER}" to execute tab {T} of window {W} javascript (read POSIX file "{p}" as «class utf8»)')


def nav(url):
    osa(f'tell application "{BROWSER}" to set URL of tab {T} of window {W} to "{url}"')


def url():
    return osa(f'tell application "{BROWSER}" to get URL of tab {T} of window {W}')
