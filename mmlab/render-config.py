import base64
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import sys


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.script = None
        self.hashes = set()

    def handle_starttag(self, tag, attrs):
        if any(name.startswith("on") for name, _ in attrs):
            raise ValueError("Inline event handlers are blocked by the content policy.")
        if tag == "script":
            if any(name == "src" for name, _ in attrs):
                raise ValueError("External scripts are blocked by the content policy.")
            self.script = []

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            digest = hashlib.sha256("".join(self.script).encode()).digest()
            self.hashes.add("'sha256-" + base64.b64encode(digest).decode() + "'")
            self.script = None


def main():
    html, template, output = map(Path, sys.argv[1:])
    page = Page()
    page.feed(html.read_text(encoding="utf-8"))
    page.close()
    if page.script is not None:
        raise ValueError("Unclosed script tag.")
    scripts = " ".join(sorted(page.hashes)) or "'none'"
    output.write_text(template.read_text().replace("@SCRIPTS@", scripts))


if __name__ == "__main__":
    main()
