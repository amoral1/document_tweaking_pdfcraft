#!/usr/bin/env python3
"""Create or rewrite PDFs in the work folder with PdfCraft.

    ./pdfcraft_tool.py              asks for the file name
    ./pdfcraft_tool.py AI_Product   uses work/AI_Product.pdf
"""
import json, subprocess, sys, time
from pathlib import Path

HOME = Path(__file__).resolve().parent      # __file__ is this script, so HOME is its folder
WORK = HOME / "work"

server = None
last_id = 0

def connect():
    """Start PdfCraft and say hello."""
    global server
    server = subprocess.Popen(
        [str(HOME / "bin" / "pdfcraft-cli"), "mcp", "--compact", "--root", str(WORK)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "script", "version": "1"}})

def send(method, params):
    """Send one request and wait for its reply."""
    global last_id
    last_id += 1
    server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": last_id, "method": method, "params": params}) + "\n")
    server.stdin.flush()
    while True:
        reply = json.loads(server.stdout.readline())
        if reply.get("id") == last_id:
            return reply

def call(tool, **args):
    """Run one PdfCraft tool. **args collects named arguments into a dictionary."""
    listed = {"doc_open", "doc_save", "doc_close", "text_extract", "page_render"}
    if tool not in listed:                      # the rest go through tool_call in compact mode
        tool, args = "tool_call", {"name": tool, "arguments": args}
    reply = send("tools/call", {"name": tool, "arguments": args})
    if "error" in reply:
        raise RuntimeError(reply["error"])      # raise stops with an error message
    content = reply["result"]["content"]
    if reply["result"].get("isError"):
        raise RuntimeError(content[0]["text"])
    if content[0]["type"] == "image":
        return content[0]["data"]
    return json.loads(content[0]["text"])

def new_path(name):
    path = WORK / name
    if path.exists():
        raise FileExistsError(f"{name} already exists, choose another name")
    return str(path)

def paragraphs(doc, page):
    """A page's paragraphs, top to bottom, so a number always means the same place."""
    found = call("text_paragraphs", doc=doc, page=page)["paragraphs"]
    return sorted(found, key=lambda p: (p["rect"][1], p["rect"][0]))

def objects(doc, page):
    return call("object_list", doc=doc, page=page)["objects"]

def write_pdf(output, text):
    """Create a new PDF from plain text."""
    path = new_path(output)
    doc = call("doc_create", **{"from": "text", "text": text})["doc"]
    try:
        call("doc_save", doc=doc, path=path)
    finally:
        call("doc_close", doc=doc, discard_changes=True)
    return output

def read_pdf(source):
    """Return the paragraphs of every page, with their numbers."""
    doc = call("doc_open", path=str(WORK / source))
    try:
        return [{"page": page, "paragraph": number, "text": p["text"]}
                for page in range(1, doc["pages"] + 1)          # range counts 1, 2, ... pages
                for number, p in enumerate(paragraphs(doc["doc"], page), 1)]   # enumerate numbers them from 1
    finally:
        call("doc_close", doc=doc["doc"], discard_changes=True)

def replace_text(source, output, find, replace):
    """Replace a short phrase everywhere it appears."""
    path = new_path(output)
    doc = call("doc_open", path=str(WORK / source))["doc"]
    try:
        result = call("text_replace", doc=doc, find=find, replace=replace, all=True)
        if not result.get("replaced"):
            raise ValueError(f"'{find}' was not replaced")
        call("doc_save", doc=doc, path=path)
    finally:
        call("doc_close", doc=doc, discard_changes=True)
    return output

def lift_off_underline(doc, page, old):
    """Erase the drawn line under a one-row paragraph, keeping its text and font."""
    left, top, right, bottom = old["rect"]      # fills four names from four numbers
    obj = next(o for o in objects(doc, page) if abs(o["rect"][1] - top) < 1 and abs(o["rect"][0] - left) < 1)
    call("object_copy", doc=doc, page=page, cut=True, objects=[{"kind": obj["kind"], "index": obj["index"]}])
    others = [p["text"] for p in paragraphs(doc, page)]
    call("redact_mark", doc=doc, page=page, fill="#ffffff", rect=[left - 1, bottom - 2.8, right + 1, bottom + 1.2])
    call("redact_apply", doc=doc)
    if [p["text"] for p in paragraphs(doc, page)] != others:
        raise ValueError("erasing the underline would damage nearby text, so nothing was saved")
    call("object_paste", doc=doc, page=page)    # back on top of the white strip, slightly offset

    def pasted():
        return next(p for p in paragraphs(doc, page) if p["text"].strip() == old["text"].strip())

    now = pasted()
    call("text_edit", doc=doc, page=page, paragraph=now["paragraph"],   # in dy, positive is up
         dx=left - now["rect"][0], dy=now["rect"][1] - top)
    return pasted()

def rewrite_paragraph(source, output, page, paragraph, text, underline=""):
    """Rewrite one paragraph, keeping its font and alignment."""
    path = new_path(output)
    text = text.replace("\u200b", "")           # invisible character that copy and paste can add
    if underline and underline not in text:
        raise ValueError("the words to underline must appear in the new text")
    doc = call("doc_open", path=str(WORK / source))["doc"]
    try:
        old = paragraphs(doc, page)[paragraph - 1]      # lists count from 0
        left, top, right, bottom = old["rect"]
        one_row = bottom - top < 1.8 * old["size"]
        below = [p for p in paragraphs(doc, page) if p["rect"][1] > top + 2]
        lowest = max((p["rect"][3] for p in below), default=0)

        target, change = old, {"text": text}
        if underline:
            if not one_row:
                raise ValueError("underlining only works on a one-row paragraph")
            target = lift_off_underline(doc, page, old)
            start = len(text[:text.index(underline)].encode())
            change["ranges"] = [{"range": [start, start + len(underline.encode())], "underline": True}]
        if one_row and left > 90 and abs((left + right) / 2 - 306) < 3:     # a centred row
            change.update(width=468, align="center", dx=72 - left)         # update adds more settings
        elif one_row:
            change.update(width=540 - left)                                 # room up to the right margin
        call("text_edit", doc=doc, page=page, paragraph=target["paragraph"], **change)

        new = next(p for p in paragraphs(doc, page) if abs(p["rect"][1] - top) < 2)
        grew = new["rect"][3] - bottom
        if grew > 1 and below:                  # a shorter paragraph just leaves a little space
            if lowest + grew > 760:
                raise ValueError("the text would run off the page: shorten it")
            moving = [{"kind": o["kind"], "index": o["index"]} for o in objects(doc, page) if o["rect"][1] > top + 2]
            try:                                # some PDFs do not allow their text to be moved
                call("object_move", doc=doc, page=page, objects=moving, offset=[0, grew])   # [right, down]
            except RuntimeError:
                raise ValueError("the new text is longer than the space and this PDF's text cannot be moved: shorten it")
            print("Text below was moved. Drawn lines stay put, so check the page.")
        call("doc_save", doc=doc, path=path)
    finally:
        call("doc_close", doc=doc, discard_changes=True)
    return output

def spec(name, description, **inputs):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "required": list(inputs),     # list makes a list of the input names
                             "properties": {k: {"type": v} for k, v in inputs.items()}}}   # .items gives (name, type) pairs

TOOLS = [
    spec("write_pdf", "Create a new PDF from plain text.", output="string", text="string"),
    spec("read_pdf", "List every paragraph with its page and number.", source="string"),
    spec("replace_text", "Replace a short phrase. Saves to a new file.",
         source="string", output="string", find="string", replace="string"),
    spec("rewrite_paragraph", "Rewrite one paragraph in a one-column page. Pass underline if the old text was underlined. Saves to a new file.",
         source="string", output="string", page="integer", paragraph="integer", text="string"),
]
TOOLS[-1]["input_schema"]["properties"]["underline"] = {"type": "string"}     # optional input
FUNCTIONS = {f.__name__: f for f in (write_pdf, read_pdf, replace_text, rewrite_paragraph)}   # __name__ is a function's name

def run_tool(name, inputs):
    return FUNCTIONS[name](**inputs)

def show(source):
    """Open the PDF in your usual viewer."""
    subprocess.run(["open", str(WORK / source)])      # open is the macOS command for this

def main():
    # sys.argv lists the words typed on the command line; the first is the script itself
    name = sys.argv[1] if len(sys.argv) > 1 else input("Enter pdf name: ") or "default"
    name = name.removesuffix(".pdf")                  # removesuffix drops the ending if present
    source = f"{name}.pdf"

    if not (WORK / source).exists():                  # new name: create it
        run_tool("write_pdf", {"output": source, "text": input("Text for the new pdf: ")})
        print(f"Saved work/{source}")
        show(source)
        return

    for item in run_tool("read_pdf", {"source": source}):
        print(f"page {item['page']}, paragraph {item['paragraph']}: {item['text']}")
    page = int(input("Page number (Enter for 1): ") or 1)          # int turns typed text into a number
    paragraph = int(input("Paragraph number (Enter for 2): ") or 2)
    text = input("New text (Enter to cancel): ")
    if not text:
        return
    underline = input("Words to underline (Enter for none): ")
    result = f"{name}_{time.strftime('%Y%m%d-%H%M%S')}.pdf"
    run_tool("rewrite_paragraph", {"source": source, "output": result, "page": page,
                                   "paragraph": paragraph, "text": text, "underline": underline})
    print(f"Saved work/{result}")
    show(result)

if __name__ == "__main__":      # true when you run the file, false when another file imports it
    connect()
    try:
        main()
    except (ValueError, RuntimeError, OSError, IndexError) as error:
        sys.exit(f"Stopped: {error}")      # sys.exit prints the message and ends the script
    except (KeyboardInterrupt, EOFError):  # Ctrl+C or Ctrl+D
        sys.exit("\nCancelled")
    finally:
        server.terminate()
