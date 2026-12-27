// Records 20 s of Chew Bubblegum (bot playing) at 30 fps and plants three bugs at known times.
// Usage: node make-test-clip.js out.mp4   (needs Playwright and ffmpeg)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const FPS = 30, SECS = 20;
const PLANTED = { freeze: [5, 7], black: [11, 12], flash: [15.2, 15.334] };  // the flash falls between 2 fps samples
const within = (t, [a, b]) => t >= a - 1e-6 && t < b - 1e-6;
(async () => {
  const out = process.argv[2] || 'test-clip.mp4';
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.route(/^https?:/, r => r.abort());
  await page.goto('file://' + path.resolve(__dirname, '../../chewbubblegum/index.html'));
  await page.evaluate(() => { __gum.paused = true; __gum.go('alloc'); __gum.A.auto = true; __gum.sim(1); __gum.click(640, 655); __gum.sim(1.5); });
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', FPS, '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < FPS * SECS; i++) {
    const t = i / FPS;
    const b64 = await page.evaluate(({ frozen, fill }) => {
      if (!frozen) { __gum.step(1 / 60, 2); __gum.frame(); }
      const src = document.getElementById('c');
      const o = window.__o || (window.__o = Object.assign(document.createElement('canvas'), { width: 1280, height: 720 }));
      const g = o.getContext('2d');
      g.drawImage(src, 0, 0, 1280, 720);
      if (fill) { g.fillStyle = fill; g.fillRect(0, 0, 1280, 720); }
      return o.toDataURL('image/jpeg', 0.92).split(',')[1];
    }, { frozen: within(t, PLANTED.freeze), fill: within(t, PLANTED.black) ? '#000' : within(t, PLANTED.flash) ? '#f0f' : null });
    if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log(code ? 'ffmpeg failed' : `wrote ${out}; planted: ${JSON.stringify(PLANTED)}`);
  process.exit(code);
})();
