# claude-file-bridge

Upload a real file from disk to a web page when the browser automation `file_upload`
tool is broken.

Claude in Chrome ships a `file_upload` tool that does not work. It fails two different
ways depending on how you reach it, and neither has a fix.

1. Called through the MCP interface it rejects the `paths` argument with
   `expected array, received undefined`. Array arguments get serialized as strings on
   the way in ([claude-code#22394](https://github.com/anthropics/claude-code/issues/22394),
   closed as not planned).
2. Called where the argument does arrive it fails at the CDP layer with
   `{"code":-32000,"message":"Not allowed"}` from `DOM.setFileInputFiles`
   ([claude-code#32561](https://github.com/anthropics/claude-code/issues/32561), plus
   four duplicates).

That issue lists three workarounds and dismisses all of them. `upload_image` wants an
imageId rather than a path. The `computer` tool cannot drive an OS dialog. A DataTransfer
snippet can build a synthetic in-memory file but, in the maintainers' words, cannot read
an actual file from disk.

This repository closes that last gap. A loopback HTTP server hands the page real bytes,
the page wraps them in a `File` and attaches them through `DataTransfer`. No native
dialog, no CDP call, no synthetic placeholder.

## Install as a skill

```bash
git clone https://github.com/kasparovabi/claude-file-bridge ~/.claude/skills/file-bridge
```

Claude loads `SKILL.md` and reaches for it when an upload step fails.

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

## The header that makes it work

Chrome refuses a request from an https page to 127.0.0.1 unless the response carries
`Access-Control-Allow-Private-Network: true`. Without it the fetch neither resolves nor
rejects. It hangs, and no error appears anywhere, which costs an hour if you do not know
to look for it.

`serve.py` sends that header, along with `Access-Control-Allow-Origin` and
`Cross-Origin-Resource-Policy`.

## Known limits

The change event carries `isTrusted: false`. Sites that verify event trust, Google
properties among them, will refuse it. Ordinary upload forms accept it.

A single long `await fetch` inside the javascript tool can exceed the 45 second CDP
evaluate timeout. Start the promise, park the result on `window`, read it on the next
call. `inject.js` has a `start()` helper for this.

Helper functions parked on `window` disappear when the page navigates. Re-inject.

The server exposes its directory to anything running on the machine. Keep the directory
narrow and stop the process when the upload is done.

## Tested on

Upwork portfolio thumbnails, seven images in one session, after `file_upload` failed on
every attempt. JPEG at 1120 wide, 60 to 80 KB each.

## License

MIT
