---
name: file-bridge
description: Upload a local file to a web page when the browser automation file_upload tool is broken. Use when file_upload returns "expected array, received undefined", CDP error -32000 "Not allowed", or when an upload step needs a real file from disk and the native file dialog cannot be driven. Covers portfolio thumbnails, avatars, attachments, any input[type=file].
---

# File bridge

Puts a real file from disk into a page's `input[type=file]` without touching the native
file dialog. Works when the MCP `file_upload` tool fails.

## When this applies

Reach for it when any of these show up.

1. `file_upload` returns `Input validation error, expected array, received undefined`
   for the `paths` parameter. Array arguments are serialized as strings before the tool
   sees them (anthropics/claude-code#22394, closed as not planned).
2. `file_upload` returns `{"code":-32000,"message":"Not allowed"}` from
   `DOM.setFileInputFiles` (anthropics/claude-code#32561 and four duplicates).
3. The page hides its file input and only exposes a button that opens the OS dialog,
   which no browser tool can drive.

The documented workarounds do not close the gap. `upload_image` wants an imageId rather
than a path, the `computer` tool cannot reach an OS dialog, and a plain DataTransfer
snippet can only build synthetic in-memory files. This skill is the missing piece,
a local origin that hands the page real bytes from disk.

## How it works

Three moves. Serve the file over loopback with the right CORS headers, fetch it from
inside the page, wrap the blob in a `File` and hand it to the input through
`DataTransfer`.

### 1. Serve the file

Run `scripts/serve.py` (stdlib only, no dependencies).

```bash
python scripts/serve.py --dir /path/to/files --port 8765
```

Three response headers matter. `Access-Control-Allow-Origin` for ordinary CORS,
`Cross-Origin-Resource-Policy` so the blob is readable, and
`Access-Control-Allow-Private-Network` because Chrome blocks requests from an https
page to 127.0.0.1 without it.

That last one is the trap. Without it the fetch neither resolves nor rejects, it just
hangs, and the promise looks dead with no error anywhere.

### 2. Inject the file

Run this in the page through the javascript tool, after opening whatever dialog owns
the input.

```js
const input = [...document.querySelectorAll('input[type=file]')]
  .filter(i => /image/.test(i.accept || ''))[0];
const resp = await fetch('http://127.0.0.1:8765/cover.jpg', {mode: 'cors'});
const blob = await resp.blob();
const file = new File([blob], 'cover.jpg', {type: blob.type, lastModified: Date.now()});
const dt = new DataTransfer();
dt.items.add(file);
input.files = dt.files;
input.dispatchEvent(new Event('change', {bubbles: true}));
```

### 3. Confirm

Most upload flows open a preview or crop step after the change event. Wait a few
seconds, then click the save or confirm button. Verify by reading the page rather than
trusting the click.

## Traps worth knowing

**Long awaits time out.** A single `await fetch(...)` inside the javascript tool can
exceed the CDP evaluate timeout of 45 seconds. Start the promise, store the result on
`window`, and read it in the next call.

```js
window.__r = null;
fetch(url).then(r => r.blob()).then(b => { window.__blob = b; window.__r = {ok: true, size: b.size}; })
          .catch(e => { window.__r = {ok: false, err: String(e)}; });
```

**Page reloads wipe your helpers.** Functions parked on `window` disappear on
navigation. Re-inject after every reload.

**isTrusted is false.** The change event is synthetic. Sites that verify event trust,
Google properties among them, will refuse it. Most ordinary upload forms accept it.

**Shrink first.** A 1400x1050 PNG at 400 KB becomes a 1120x840 JPEG at 70 KB with no
visible loss, and it uploads far faster. `scripts/shrink.py` does this with Pillow.

**Stop the server when done.** It serves a directory to anything on the machine, so
keep its lifetime short and its directory narrow.

## Files

`scripts/serve.py` is the loopback server with the three headers.
`scripts/inject.js` is the page-side snippet as a reusable function.
`scripts/shrink.py` converts and resizes images before upload.

## Where it has run

Seven portfolio thumbnails replaced on Upwork in one session, after `file_upload` failed
on every attempt.
