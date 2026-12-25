#!/usr/bin/env python3
"""Makes the zip that buyers receive: dist/Foobrak-<version>.zip.

    python3 tools/build.py plugins/Foobrak && python3 tools/preview_ui.py plugins/Foobrak
    python3 plugins/Foobrak/client/make_client_zip.py          (needs Playwright's Chromium for the PDF)

It holds the plugin folder, "Notice Foobrak.pdf" (from notice.html), INSTALLATION.txt and LICENCES.txt. The project's
README.md is for developers and stays out.
"""
import html, json, os, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
FONTS = os.path.join(PROJECT, "../../tools/fonts")
sys.path.insert(0, os.path.join(PROJECT, "presets"))
import make_presets  # noqa: E402


def text(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def make_pdf(version, path):
    sounds, last = [], None
    for i, s in enumerate(make_presets.read_sounds()):
        if s["style"] != last:
            last = s["style"]
            sounds.append("<h3>%s</h3>" % html.escape(last))
        sounds.append("<div><i>%03d</i>%s</div>" % (i, html.escape(s["name"])))
    page = text("notice.html").replace("VERSION", version).replace("SOUNDS", "".join(sounds))
    page = page.replace("LOGO", "file://%s/logo/foobrak-logo-fond-fonce.png" % PROJECT)
    page = page.replace("SHOTS", "file://%s/build/preview" % PROJECT).replace("FONTS", "file://" + os.path.abspath(FONTS))
    source = os.path.join(PROJECT, "build", "notice.html")
    with open(source, "w", encoding="utf-8") as f:
        f.write(page)
    script = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
              "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
              "await p.pdf({path:process.argv[2],preferCSSPageSize:true,printBackground:true});await b.close()})()")
    subprocess.run(["node", "-e", script, source, path], check=True)


def main():
    with open(os.path.join(PROJECT, "plugin.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    version, folder = manifest["version"], "%s - VST - %s" % (manifest["manufacturer"], manifest["name"])
    built = os.path.join(PROJECT, "build", folder)
    with open(os.path.join(built, "plugin.json"), encoding="utf-8") as f:
        if json.load(f)["version"] != version:
            sys.exit("The built folder is an older version: run tools/build.py first.")
    pdf = os.path.join(PROJECT, "build", "Notice Foobrak.pdf")
    make_pdf(version, pdf)
    os.makedirs(os.path.join(PROJECT, "dist"), exist_ok=True)
    out = os.path.join(PROJECT, "dist", "Foobrak-%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(pdf, "Notice Foobrak.pdf")
        # Windows line ends and a byte order mark, so Notepad shows the accents
        for name in ("INSTALLATION.txt", "LICENCES.txt"):
            z.writestr(name, "\ufeff" + text(name).replace("{version}", version).replace("\n", "\r\n"))
        for root, dirs, files in os.walk(built):
            dirs.sort()
            for f in sorted(files):
                full = os.path.join(root, f)
                z.write(full, os.path.join(folder, os.path.relpath(full, built)))
    print(out, "%.1f MB" % (os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
