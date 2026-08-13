# claude-file-bridge

Hand a web page real bytes from disk when the browser automation `file_upload` tool
cannot do it.

## Read this before you install anything

The first version of this repository claimed `file_upload` was broken. That claim was
wrong for the most commonly reported failure, and correcting it matters more than the
code below.

If `file_upload` rejects `paths` with `expected array, received undefined`
([claude-code#22394](https://github.com/anthropics/claude-code/issues/22394)), the tool
is fine. Its JSON schema was never loaded. In harnesses that defer browser tools, the
tool name is visible while its parameter schema is not, so the call goes out with no
arguments attached and the validator blames the tool. Load the schema and call it again.

```
ToolSearch  query: "select:mcp__claude-in-chrome__file_upload"
file_upload tabId: <id>  ref: "ref_621"  paths: ["C:/work/cover.jpg"]
```

That works. It went through on a Fiverr gallery after failing on Upwork earlier the same
week, and the only difference was the schema. Two limits remain, a 10 MB cap per call and
a restriction to paths the session may read, so copy files into the session scratchpad
first.

## What this repository is still for

Three cases where the tool genuinely cannot help.

1. `DOM.setFileInputFiles` returns `{"code":-32000,"message":"Not allowed"}`
   ([claude-code#32561](https://github.com/anthropics/claude-code/issues/32561) and four
   duplicates).
2. The page has no `input[type=file]` and only accepts a drop event.
3. Bytes generated inside the browser, a canvas frame or a rendered image, need to reach
   a script on your machine.

A loopback HTTP server hands the page real bytes, the page wraps them in a `File` and
attaches them through `DataTransfer`.

## Install as a skill

```bash
git clone https://github.com/kasparovabi/claude-file-bridge ~/.claude/skills/file-bridge
```

## Use it directly

Serve the folder holding your files.

```bash
python scripts/serve.py --dir ./covers --port 8765
```

Open whatever dialog owns the file input, then run this in the page.

```js
const input = document.querySelector('input[type=file]');
const blob = await (await fetch('http://127.0.0.1:8765/cover.jpg', {mode:'cors'})).blob();
const file = new File([blob], 'cover.jpg', {type: blob.type, lastModified: Date.now()});
const dt = new DataTransfer(); dt.items.add(file);
input.files = dt.files;
input.dispatchEvent(new Event('change', {bubbles: true}));
```

`scripts/inject.js` wraps the same thing with input detection, a non-blocking variant
and a confirm helper.

## Two things that make the fetch hang

**The permission prompt.** Recent Chrome treats a request to a loopback address as local
network access and asks the user to allow it the first time an origin tries. A background
tab never renders that prompt, so the fetch neither resolves nor rejects. Check
`document.visibilityState` first. Permission is per origin, so working code on one site
means nothing on the next.

**The header.** Chrome also refuses the request outright unless the response carries
`Access-Control-Allow-Private-Network: true`, with the same silent hang. `serve.py` sends
it along with `Access-Control-Allow-Origin` and `Cross-Origin-Resource-Policy`.

The server threads its connections. A single-threaded `TCPServer` deadlocks on the first
stalled browser connection, and every later request queues behind it, including the curl
you run to check whether the server is alive.

## Known limits

The change event carries `isTrusted: false`. Sites that verify event trust, Google
properties among them, will refuse it. Ordinary upload forms accept it.

A single long `await fetch` inside the javascript tool can exceed the 45 second CDP
evaluate timeout. Start the promise, park the result on `window`, read it on the next
call. `inject.js` has a `start()` helper for this.

Helper functions parked on `window` disappear when the page navigates. Re-inject.

Uploading several files back to back, right after filling a form through injected JS,
tripped Fiverr's human check. Send one file at a time and wait for its preview.

The server exposes its directory to anything running on the machine. Keep the directory
narrow and stop the process when the upload is done.

## Tested on

Upwork portfolio thumbnails, seven images in one session. Fiverr gig gallery, three
images, one at a time.

## License

MIT
