// Runs docs/flasher.js against a simulated V2 bootloader (Node 18+).
//   node tools/web/test_flasher.js path/to/firmware.bin
// Checks: probe in bootloader and app mode, image checks, a full write that
// must land byte for byte at 0x08004000 with the bootloader untouched, reboot.
"use strict";
const fs = require("fs");
const path = require("path");
const F = require(path.join(__dirname, "../../docs/flasher.js"));

const FLASH0 = 0x08000000, USER = 0x08004000, USER_END = 0x08030000, PAGE = 2048;

function mockDevice(mode) {
    const flash = new Uint8Array(0x40000).fill(0xff);
    flash.fill(0xaa, 0, USER - FLASH0);                 // "bootloader"
    const regs = new Uint8Array(256);
    regs[0xf0] = 0x02; regs[0xf1] = 0x01; regs[0xf2] = mode === "boot" ? 0 : 2;
    regs[0xf3] = mode === "boot" ? 0xff : 0x01; regs[0xf4] = mode === "boot" ? 0x02 : 0x04;
    const dev = { flash, regs, rebooted: false, erasedOutside: 0, writeAddr: 0, word: [] };
    let ctrl, q = [];                                   // parser input queue
    const out = (b) => ctrl.enqueue(Uint8Array.from(b));
    function flashByte(b) {
        dev.word.push(b);
        if (dev.word.length < 4) return;
        const a = dev.writeAddr;
        if (a >= USER && a < USER_END) {
            if ((a & (PAGE - 1)) === 0) dev.flash.fill(0xff, a - FLASH0, a - FLASH0 + PAGE);
            dev.flash.set(dev.word, a - FLASH0);
        } else dev.erasedOutside++;
        dev.writeAddr += 4; dev.word = [];
    }
    function parse() {
        for (;;) {
            if (!q.length) return;
            const op = q[0];
            const need = { 0x00: 1, 0x0d: 1, 0x10: 2, 0x12: 2, 0x20: 3, 0x22: 6 }[op];
            if (op === 0x28) {
                if (q.length < 3 || q.length < 3 + q[2]) return;
                const data = q.splice(0, 3 + q[2]).slice(3);
                data.forEach(flashByte);
                continue;
            }
            if (need === undefined) throw new Error("bad opcode " + op.toString(16));
            if (q.length < need) return;
            const c = q.splice(0, need);
            if (op === 0x0d) out([0x02]);
            else if (op === 0x10) out([dev.regs[c[1]]]);
            else if (op === 0x12) out([0, 0, 0, 0]);
            else if (op === 0x20 && c[1] === 0xef && c[2] === 0x5e) dev.rebooted = true;
            else if (op === 0x22 && c[1] === 0xe0) dev.writeAddr = c[2] | c[3] << 8 | c[4] << 16 | (c[5] << 24 >>> 0);
        }
    }
    dev.port = {
        async open() {
            this.readable = new ReadableStream({ start(c) { ctrl = c; } });
            this.writable = new WritableStream({ write(chunk) { q.push(...chunk); parse(); } });
        },
        async close() {}
    };
    return dev;
}

let fails = 0;
function ok(cond, what) { console.log((cond ? "ok   " : "FAIL ") + what); if (!cond) fails++; }

(async () => {
    const file = process.argv[2];
    const img = new Uint8Array(fs.readFileSync(file));

    // probe, app mode
    let d = mockDevice("app"), l = new F.Link(d.port);
    await l.open();
    let p = await F.probe(l);
    ok(p && !p.boot && p.variant === 2, "probe: app mode seen as app");
    await F.reboot(l);
    ok(d.rebooted, "reboot command reaches the device");
    await l.close();

    // image checks
    ok(F.checkImage(img) === null, "checkImage accepts " + path.basename(file));
    ok(F.checkImage(img.subarray(0, 512)) === "img_small", "checkImage rejects a tiny file");
    ok(F.checkImage(new Uint8Array(0x2c001)) === "img_big", "checkImage rejects > 176 KB");
    const withBoot = new Uint8Array(0x4000 + img.length);
    withBoot.set([0xf8, 0xbf, 0, 0x20, 0x01, 0x01, 0, 0x08]); withBoot.set(img, 0x4000);
    ok(F.checkImage(withBoot) !== null, "checkImage rejects an image that includes the bootloader");
    ok(F.checkImage(withBoot.subarray(0, 0x20000)) === "img_vector", "checkImage rejects a vector table outside 0x08004000");
    const odd = img.slice(0, img.length - 1);

    // full write, bootloader mode
    for (const [name, im] of [["full image", img], ["image not a multiple of 4", odd]]) {
        d = mockDevice("boot"); l = new F.Link(d.port);
        await l.open();
        p = await F.probe(l);
        ok(p && p.boot && p.variant === 2, name + ": probe sees the bootloader");
        let last = 0;
        const t0 = Date.now();
        await F.writeImage(l, im, (done) => { last = done; });
        await F.reboot(l);
        await l.close();
        const got = d.flash.subarray(USER - FLASH0, USER - FLASH0 + im.length);
        ok(Buffer.compare(Buffer.from(got), Buffer.from(im)) === 0, name + ": flash matches byte for byte");
        ok(d.flash.subarray(0, USER - FLASH0).every((b) => b === 0xaa), name + ": bootloader untouched");
        ok(d.erasedOutside === 0, name + ": no write outside the app area");
        ok(last === im.length, name + ": progress reaches " + im.length);
        ok(d.rebooted, name + ": reboot sent (" + (Date.now() - t0) + " ms)");
    }

    // no answer: probe returns null, write throws err_noack
    const dead = { async open() { this.readable = new ReadableStream({}); this.writable = new WritableStream({}); }, async close() {} };
    l = new F.Link(dead); await l.open();
    ok((await F.probe(l)) === null, "probe: silence gives null");
    let key = null;
    try { await F.writeImage(l, img, null); } catch (e) { key = e.key; }
    ok(key === "err_noack", "write: silence gives err_noack");
    await l.close();

    console.log(fails ? fails + " FAILED" : "all passed");
    process.exit(fails ? 1 : 0);
})();
