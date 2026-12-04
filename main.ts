// main.ts — news-image-20261203 entry (Node 22, standard library only).
//
// The entry image is pre-rendered and shipped in this repository as
// entry.png. It was drawn by tools/render.py in the same session that
// built this entry (v6): a broadsheet front page for Thursday 3 December
// 2026 with three verified stories — hero: Iran's Revolutionary Guards
// say an oil tanker hit a sea mine and burned in the Strait of Hormuz;
// Kyiv: a Russian strike hits a shopping centre in Obolon (4+ killed)
// and Berlin summons Russia's ambassador over the German embassy
// damaged in the 2 December wave; Beijing: Kim Jong Un ends his China
// state visit, departing via Tianjin, as Xi pledges steadfast support.
//
// This program copies entry.png to $MAKEFUN_OUTPUT_DIR/entry.png and, before
// writing, re-validates the file itself: PNG signature, every chunk's CRC,
// the IHDR dimensions and the 1 MiB size cap, so a truncated or corrupt
// file can never be submitted. Copying fixed bytes is deterministic, so
// two runs write byte-identical output. No network, no clock, no random
// numbers anywhere in this program.

import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const SIZE_LIMIT = 1048576; // 1 MiB, the competition gate
const IMAGE_WIDTH = 1024;
const IMAGE_HEIGHT = 1024;
const PNG_MAGIC = Buffer.from([
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a,
]);

// CRC-32/IEEE table, built once when the module loads.
function buildCrcTable(): Uint32Array {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n += 1) {
    let c = n;
    for (let k = 0; k < 8; k += 1) {
      c = (c & 1) !== 0 ? (0xedb88320 ^ (c >>> 1)) >>> 0 : c >>> 1;
    }
    table[n] = c >>> 0;
  }
  return table;
}

const CRC_TABLE = buildCrcTable();

function crc32(data: Buffer): number {
  let crc = 0xffffffff;
  for (const byte of data) {
    crc = (CRC_TABLE[(crc ^ byte) & 0xff] ^ (crc >>> 8)) >>> 0;
  }
  return (crc ^ 0xffffffff) >>> 0;
}

interface PngReport {
  bytes: number;
  width: number;
  height: number;
  chunks: number;
  sha256: string;
}

class PngGate {
  private readonly data: Buffer;

  constructor(data: Buffer) {
    this.data = data;
  }

  private reject(reason: string): never {
    throw new Error(`entry.png rejected by the local gate: ${reason}`);
  }

  // Walk the file chunk by chunk, verifying every CRC and reading IHDR.
  // Returns the report the caller prints; throws on any defect.
  validate(): PngReport {
    const data = this.data;
    if (data.length < 8 || !data.subarray(0, 8).equals(PNG_MAGIC)) {
      this.reject("not a PNG file (bad 8-byte signature)");
    }
    if (data.length > SIZE_LIMIT) {
      this.reject(`file is ${data.length} bytes, over the 1 MiB limit`);
    }
    let offset = 8;
    let width = 0;
    let height = 0;
    let chunks = 0;
    let closed = false;
    while (offset + 8 <= data.length) {
      const length = data.readUInt32BE(offset);
      const type = data.toString("latin1", offset + 4, offset + 8);
      const end = offset + 12 + length;
      if (end > data.length) {
        this.reject(`chunk ${type} runs past the end of the file`);
      }
      const stored = data.readUInt32BE(offset + 8 + length);
      const actual = crc32(data.subarray(offset + 4, offset + 8 + length));
      if (stored !== actual) {
        this.reject(`chunk ${type} fails its CRC check`);
      }
      if (type === "IHDR") {
        if (length !== 13) this.reject("IHDR chunk has the wrong length");
        width = data.readUInt32BE(offset + 8);
        height = data.readUInt32BE(offset + 12);
      }
      chunks += 1;
      offset = end;
      if (type === "IEND") {
        closed = true;
        break;
      }
    }
    if (!closed) this.reject("no IEND chunk: file is truncated");
    if (offset !== data.length) {
      this.reject("trailing bytes after the IEND chunk");
    }
    if (chunks < 3) this.reject("fewer than 3 chunks: not a whole PNG");
    if (width !== IMAGE_WIDTH || height !== IMAGE_HEIGHT) {
      this.reject(`image is ${width}x${height}, not 1024x1024`);
    }
    return {
      bytes: data.length,
      width,
      height,
      chunks,
      sha256: createHash("sha256").update(data).digest("hex"),
    };
  }
}

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const sourcePath = join(here, "entry.png");
  const data = readFileSync(sourcePath);
  const report = new PngGate(data).validate();

  const outDir = process.env.MAKEFUN_OUTPUT_DIR?.trim() || "/output";
  mkdirSync(outDir, { recursive: true });
  const target = join(outDir, "entry.png");
  writeFileSync(target, data);

  // Read the file back and confirm the write landed byte-identical.
  const written = readFileSync(target);
  const writtenHash = createHash("sha256").update(written).digest("hex");
  if (writtenHash !== report.sha256) {
    throw new Error("output file does not match the validated source bytes");
  }

  console.log(
    `wrote ${target}: ${report.bytes} bytes, ` +
      `${report.width}x${report.height}, ${report.chunks} PNG chunks, ` +
      `sha256=${report.sha256}`,
  );
}

main();
