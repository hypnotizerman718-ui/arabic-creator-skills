// Render a Remotion composition to MP4 with exact lip sync, then clean the temp bundle.
//
//   node render.mjs <CompositionId> <out.mp4> [--project <remotion project dir>] [extra remotion flags]
//
// Why the second pass: Remotion's AAC encoder does not mark its 2048-sample priming as
// skippable, so the voice plays ~42.7 ms late. We remux with the audio shifted back.
// Why the cleanup: every bundle copies all of public/ into the temp folder (often >1 GB), which
// fills a small system drive fast.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, renameSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";

const args = process.argv.slice(2);
const pi = args.indexOf("--project");
const PROJECT = pi >= 0 ? args.splice(pi, 2)[1] : process.cwd();
const [COMP, OUT_ARG, ...extra] = args;
if (!COMP || !OUT_ARG) {
  console.error("usage: node render.mjs <CompositionId> <out.mp4> [--project dir] [remotion flags]");
  process.exit(2);
}
const OUT = resolve(PROJECT, OUT_ARG);
const RAW = OUT.replace(/\.mp4$/, ".raw.mp4");
const AAC_PRIMING_SECONDS = 2048 / 48000;
mkdirSync(dirname(OUT), { recursive: true });

const npx = (a) => execFileSync("npx", a, { stdio: "inherit", shell: true, cwd: PROJECT });

function cleanTemp() {
  let freed = 0;
  for (const name of readdirSync(tmpdir())) {
    if (/^remotion-(webpack-bundle|v4)/.test(name)) {
      try {
        rmSync(join(tmpdir(), name), { recursive: true, force: true });
        freed++;
      } catch {}
    }
  }
  if (freed) console.log(`cleaned ${freed} remotion temp folder(s)`);
}

try {
  const t0 = Date.now();
  npx(["remotion", "render", COMP, `"${RAW}"`, "--crf=18", ...extra]);
  if (extra.includes("--muted")) {
    renameSync(RAW, OUT);
  } else {
    execFileSync(
      "ffmpeg",
      ["-y", "-v", "error", "-i", RAW, "-itsoffset", `-${AAC_PRIMING_SECONDS.toFixed(6)}`, "-i", RAW,
        "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", `${OUT}.tmp.mp4`],
      { stdio: "inherit" },
    );
    rmSync(RAW);
    renameSync(`${OUT}.tmp.mp4`, OUT);
  }
  console.log(`Done in ${Math.round((Date.now() - t0) / 1000)} s: ${OUT}`);
} finally {
  if (existsSync(RAW) && existsSync(OUT)) rmSync(RAW);
  cleanTemp();
}
