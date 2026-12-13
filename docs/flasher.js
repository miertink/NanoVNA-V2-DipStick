/* NanoVNA V2 bootloader over Web Serial.
 *
 * Sends the same bytes as bootload_firmware.py:
 *   0x00 x8                 reset the protocol parser
 *   0x10 reg                read one register (0xF0..0xF4: variant, protocol,
 *                           hw rev, fw major (0xFF = bootloader), fw minor)
 *   0x22 0xE0 addr32        set the flash write address
 *   0x28 0xE4 len data      write up to 255 bytes to the flash FIFO
 *   0x0D                    echo: one byte back once the block is written
 *   0x20 0xEF 0x5E          reboot (from the bootloader: into the app;
 *                           from DipStick: into the bootloader)
 *
 * The bootloader only erases and programs 0x08004000..0x08030000: it never
 * overwrites itself, so a failed write can always be redone.
 */
(function (root) {
"use strict";

var USB_FILTER = { usbVendorId: 0x04b4, usbProductId: 0x0008 };
var APP_ADDR = 0x08004000;
var APP_END = 0x08030000;          // end of the 176 KB app area (V2_2 / SAA-2N layout)
var RAM_END = 0x2000C000;          // GD32F303CC: 48 KB
var CHUNK = 1200;                  // bytes per acknowledged block, as in the Python tool

function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

/* A serial port with a background reader, so reads can time out. */
function Link(port) {
    this.port = port;
    this.rx = [];
    this.wake = null;
    this.closed = false;
    this.err = null;
}
Link.prototype.open = async function () {
    await this.port.open({ baudRate: 115200 });
    this.writer = this.port.writable.getWriter();
    this.reader = this.port.readable.getReader();
    this.pump = this._pump();
};
Link.prototype._pump = async function () {
    try {
        for (;;) {
            var r = await this.reader.read();
            if (r.done) break;
            for (var i = 0; i < r.value.length; i++) this.rx.push(r.value[i]);
            this._wake();
        }
    } catch (e) { this.err = e; }
    this.closed = true;
    this._wake();
};
Link.prototype._wake = function () {
    var w = this.wake; this.wake = null; if (w) w();
};
/* n bytes, or null after ms without them */
Link.prototype.read = async function (n, ms) {
    var self = this, end = Date.now() + ms;
    while (this.rx.length < n) {
        if (this.closed) throw this.err || new Error("port closed");
        var left = end - Date.now();
        if (left <= 0) return null;
        await new Promise(function (r) { self.wake = r; setTimeout(r, left); });
    }
    return Uint8Array.from(this.rx.splice(0, n));
};
Link.prototype.drain = async function (ms) {
    await sleep(ms);
    this.rx.length = 0;
};
Link.prototype.write = function (bytes) {
    return this.writer.write(bytes instanceof Uint8Array ? bytes : Uint8Array.from(bytes));
};
Link.prototype.close = async function () {
    try { await this.reader.cancel(); } catch (e) {}
    try { await this.pump; } catch (e) {}
    try { this.reader.releaseLock(); } catch (e) {}
    try { this.writer.releaseLock(); } catch (e) {}
    try { await this.port.close(); } catch (e) {}
};

/* Who is on the other end: null if nothing answers. */
async function probe(link) {
    await link.drain(150);
    await link.write(new Uint8Array(8));
    await link.write([0x10, 0xf0, 0x10, 0xf1, 0x10, 0xf2, 0x10, 0xf3, 0x10, 0xf4]);
    var r = await link.read(5, 1500);
    if (!r) return null;
    return { variant: r[0], protocol: r[1], hw: r[2], fwMajor: r[3], fwMinor: r[4],
             boot: r[3] === 0xff };
}

/* Does this look like an app image for 0x08004000? null if so, else a reason key. */
function checkImage(bytes) {
    if (bytes.length < 1024) return "img_small";
    if (bytes.length > APP_END - APP_ADDR) return "img_big";
    var dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    var sp = dv.getUint32(0, true), rv = dv.getUint32(4, true);
    // initial stack pointer inside the RAM
    if (sp < 0x20001000 || sp > RAM_END) return "img_vector";
    // reset handler: Thumb, inside this image (an image that includes the
    // bootloader, or one linked for 0x08000000, fails here)
    if (!(rv & 1) || rv < APP_ADDR || rv >= APP_ADDR + bytes.length) return "img_vector";
    return null;
}

async function sha256hex(bytes) {
    var h = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
    return Array.prototype.map.call(h, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
}

/* Write the image at 0x08004000. onProgress(done, total). Throws on a missing ack. */
async function writeImage(link, image, onProgress) {
    // the bootloader programs whole 32-bit words: pad with the erased value
    var bytes = image;
    if (bytes.length % 4) {
        bytes = new Uint8Array((image.length + 3) & ~3).fill(0xff);
        bytes.set(image);
    }
    var a = APP_ADDR;
    await link.drain(50);
    await link.write([0x22, 0xe0, a & 0xff, (a >>> 8) & 0xff, (a >>> 16) & 0xff, (a >>> 24) & 0xff]);
    for (var off = 0; off < bytes.length; off += CHUNK) {
        var chunk = bytes.subarray(off, Math.min(off + CHUNK, bytes.length));
        var n = Math.ceil(chunk.length / 255);
        var cmd = new Uint8Array(chunk.length + 3 * n + 1), p = 0;
        for (var i = 0; i < chunk.length; i += 255) {
            var blk = chunk.subarray(i, Math.min(i + 255, chunk.length));
            cmd[p++] = 0x28; cmd[p++] = 0xe4; cmd[p++] = blk.length;
            cmd.set(blk, p); p += blk.length;
        }
        cmd[p++] = 0x0d;
        await link.write(cmd);
        if (!(await link.read(1, 5000))) {
            var e = new Error("no ack at " + off);
            e.key = "err_noack";
            throw e;
        }
        if (onProgress) onProgress(Math.min(off + chunk.length, image.length), image.length);
    }
}

function reboot(link) { return link.write([0x20, 0xef, 0x5e]); }

root.VnaFlash = {
    USB_FILTER: USB_FILTER, APP_ADDR: APP_ADDR, APP_END: APP_END,
    Link: Link, probe: probe, checkImage: checkImage, sha256hex: sha256hex,
    writeImage: writeImage, reboot: reboot, sleep: sleep
};
if (typeof module !== "undefined") module.exports = root.VnaFlash;
})(typeof window !== "undefined" ? window : globalThis);
