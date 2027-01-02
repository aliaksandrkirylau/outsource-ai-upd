#!/usr/bin/env node
// Pictures of a page at fixed widths, taken with a headless Chrome, Edge or Chromium.
//
//   node .claude/scripts/shot.mjs <page> <folder> [options]
//
//   <page>      an HTML file, or an address such as http://127.0.0.1:3000/orders
//   <folder>    where the pictures go; it is created
//   --name      first part of each file name; default: the name of the file or the end of the address
//   --widths    default 375,768,1440. Under 600 the browser acts as a phone: touch, a phone viewport
//   --sections  also one picture for every part of the page that has an id: section, article, footer,
//               or any element that carries data-shot
//   --dark      the page is asked for its dark colours; the file names end in -dark
//   --timeout   seconds for one width, default 45
//   --cookies   for an address behind a sign-in: a text file with one name=value per line, sent to
//               that address as cookies. The values are never printed
//
// Per width: <name>-<width>.png is the first screen, <name>-<width>-full.png the whole page,
// <name>-<width>-<id>.png one part. One line is printed per picture, and a NOTE line when the page
// is wider than the screen at that width (the whole-page picture is then as wide as the page) or
// when an address answered with an error code. A line that starts with FAILED is a width that gave
// no pictures. The last line counts all three: "Done: 15 pictures, 0 NOTE lines, 0 FAILED".
// A phone picture has double density: 750 px wide for the width 375.
// Exit code: 0 every picture written, 1 a width failed, 2 no browser found or wrong arguments.
// The browser: the file CHROME_PATH names, else Chrome, Edge or Chromium in their usual places.
// It is driven through a pipe to this script: no port is opened. Each run gets a profile folder of
// its own in the temporary folder, removed at the end. The page runs its own scripts: give this
// command only pages you trust. No packages: Node 18 or newer.

import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const HEIGHTS = { 375: 812, 768: 1024, 1280: 800, 1440: 900, 1920: 1080 };
const OTHER_HEIGHT = 900;
const TALLEST = 12000; // pixels of page in one picture; a longer page is cut there and a NOTE says so
const PARTS = 'section[id], article[id], footer[id], [data-shot][id]';

function fail(text, code = 2) {
  console.error('shot.mjs: ' + text);
  process.exit(code);
}

function readArguments(list) {
  const options = { widths: '375,768,1440', timeout: '45', sections: false, dark: false };
  const plain = [];
  for (let i = 0; i < list.length; i++) {
    const word = list[i];
    if (word === '--sections' || word === '--dark') options[word.slice(2)] = true;
    else if (word === '--name' || word === '--widths' || word === '--timeout' || word === '--cookies') {
      if (i + 1 >= list.length) fail(word + ' needs a value');
      options[word.slice(2)] = list[++i];
    } else if (word.startsWith('--')) fail('unknown option ' + word);
    else plain.push(word);
  }
  if (plain.length !== 2) fail('usage: node .claude/scripts/shot.mjs <page> <folder> [--name N] [--widths 375,768,1440] [--sections] [--dark] [--timeout 45] [--cookies FILE]');
  const widths = options.widths.split(',').map(part => Number(part.trim())).filter(Boolean);
  if (!widths.length || widths.some(width => !Number.isInteger(width) || width < 240 || width > 3840)) {
    fail('--widths takes whole numbers from 240 to 3840, for example 375,768,1440');
  }
  const timeout = Number(options.timeout);
  if (!Number.isInteger(timeout) || timeout < 5 || timeout > 600) fail('--timeout takes seconds from 5 to 600');
  return { page: plain[0], folder: plain[1], name: options.name, widths, timeout, sections: options.sections, dark: options.dark, cookies: options.cookies };
}

// name=value per line; empty lines and lines that start with # are skipped.
function readCookies(file) {
  if (!existsSync(file) || !statSync(file).isFile()) fail('no such cookies file: ' + file);
  const cookies = [];
  for (const line of readFileSync(file, 'utf8').split(/\r?\n/)) {
    const text = line.trim();
    if (!text || text.startsWith('#')) continue;
    const at = text.indexOf('=');
    if (at < 1) fail('the cookies file has a line that is not name=value (line ' + (cookies.length + 1) + ' of its cookies)');
    cookies.push({ name: text.slice(0, at).trim(), value: text.slice(at + 1).trim() });
  }
  if (!cookies.length) fail('the cookies file holds no name=value line: ' + file);
  return cookies;
}

function findBrowser() {
  const given = process.env.CHROME_PATH;
  if (given) return existsSync(given) ? given : null;
  const places = [];
  if (process.platform === 'win32') {
    for (const base of [process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA]) {
      if (!base) continue;
      places.push(path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe'),
        path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
        path.join(base, 'Chromium', 'Application', 'chrome.exe'));
    }
  } else if (process.platform === 'darwin') {
    places.push('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
      '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
      '/Applications/Chromium.app/Contents/MacOS/Chromium');
  } else {
    for (const folder of (process.env.PATH || '').split(path.delimiter)) {
      for (const name of ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge']) {
        if (folder) places.push(path.join(folder, name));
      }
    }
  }
  return places.find(place => existsSync(place)) || null;
}

function filePart(text) {
  return String(text).replace(/[^A-Za-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '') || 'page';
}

function isAddress(page) {
  return /^https?:\/\//i.test(page);
}

function defaultName(page) {
  if (!isAddress(page)) return filePart(path.basename(page).replace(/\.[^.]+$/, ''));
  // The last part of the path without its extension, so that /orders.html and orders.html give
  // the same name; the front page of a site is "index".
  let end = '';
  try { end = new URL(page).pathname.split('/').filter(Boolean).pop() || ''; } catch { end = ''; }
  try { end = decodeURIComponent(end); } catch { /* kept as it is */ }
  return filePart(end.replace(/\.(html?|php|aspx?)$/i, '') || 'index');
}

// The browser, driven over two pipes: messages are JSON, each ended by a zero byte.
class Browser {
  constructor(file, profile) {
    this.child = spawn(file, ['--headless=new', '--remote-debugging-pipe', '--no-first-run',
      '--no-default-browser-check', '--disable-extensions', '--disable-gpu', '--hide-scrollbars',
      '--user-data-dir=' + profile, 'about:blank'],
    { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'], detached: process.platform !== 'win32' });
    this.next = 1;
    this.waiting = new Map();
    this.watchers = [];
    this.listeners = [];
    this.pieces = [];
    this.gone = new Promise(resolve => this.child.once('exit', resolve));
    this.child.once('error', error => this.drop(new Error('the browser did not start: ' + error.message)));
    this.child.once('exit', () => this.drop(new Error('the browser ended before it answered')));
    this.child.stdio[3].on('error', () => {});
    this.child.stdio[4].on('data', chunk => this.read(chunk));
  }

  read(chunk) {
    let from = 0;
    for (let at = chunk.indexOf(0); at !== -1; at = chunk.indexOf(0, from)) {
      this.pieces.push(chunk.subarray(from, at));
      const text = Buffer.concat(this.pieces).toString('utf8');
      this.pieces = [];
      from = at + 1;
      if (text) this.take(JSON.parse(text));
    }
    if (from < chunk.length) this.pieces.push(chunk.subarray(from));
  }

  take(message) {
    if (message.id !== undefined) {
      const waiter = this.waiting.get(message.id);
      if (!waiter) return;
      this.waiting.delete(message.id);
      if (message.error) waiter.reject(new Error(waiter.method + ': ' + message.error.message));
      else waiter.resolve(message.result);
      return;
    }
    for (const listener of this.listeners) {
      if (listener.method === message.method && listener.session === message.sessionId) listener.handler(message.params);
    }
    this.watchers = this.watchers.filter(watcher => {
      if (watcher.method !== message.method || watcher.session !== message.sessionId) return true;
      watcher.resolve(message.params);
      return false;
    });
  }

  drop(error) {
    for (const waiter of this.waiting.values()) waiter.reject(error);
    this.waiting.clear();
    for (const watcher of this.watchers) watcher.reject(error);
    this.watchers = [];
  }

  send(method, params = {}, session) {
    const id = this.next++;
    const message = { id, method, params };
    if (session) message.sessionId = session;
    return new Promise((resolve, reject) => {
      this.waiting.set(id, { resolve, reject, method });
      this.child.stdio[3].write(JSON.stringify(message) + '\0');
    });
  }

  once(method, session) {
    return new Promise((resolve, reject) => this.watchers.push({ method, session, resolve, reject }));
  }

  // Every message of that kind, until the returned function is called.
  listen(method, session, handler) {
    const listener = { method, session, handler };
    this.listeners.push(listener);
    return () => { this.listeners = this.listeners.filter(one => one !== listener); };
  }

  async close() {
    const quiet = this.send('Browser.close').catch(() => {});
    const ended = await Promise.race([this.gone.then(() => true), new Promise(resolve => setTimeout(() => resolve(false), 3000))]);
    await Promise.race([quiet, new Promise(resolve => setTimeout(resolve, 200))]);
    if (!ended) this.kill();
  }

  kill() {
    if (this.child.exitCode !== null || this.child.pid === undefined) return;
    if (process.platform === 'win32') spawnSync('taskkill', ['/T', '/F', '/PID', String(this.child.pid)], { stdio: 'ignore' });
    else {
      try { process.kill(-this.child.pid, 'SIGKILL'); } catch { /* already gone */ }
    }
  }
}

function within(promise, seconds, what) {
  let timer;
  const late = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error('no answer in ' + seconds + ' s: ' + what)), seconds * 1000);
  });
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}

// Goes down the page once and back, so that pictures loaded late and parts shown on scroll are there.
const WALK = `(async () => {
  const pause = ms => new Promise(done => setTimeout(done, ms));
  if (document.fonts && document.fonts.ready) await Promise.race([document.fonts.ready, pause(3000)]);
  const step = Math.max(200, Math.floor(innerHeight * 0.8));
  // "instant": a page with smooth scrolling would still be on its way up when the picture is taken.
  for (let y = 0, turns = 0; y < document.documentElement.scrollHeight && turns < 60; y += step, turns++) {
    scrollTo({ left: 0, top: y, behavior: 'instant' });
    await pause(80);
  }
  scrollTo({ left: 0, top: 0, behavior: 'instant' });
  await pause(300);
  return true;
})()`;

const MEASURE = `JSON.stringify({
  wide: document.documentElement.scrollWidth,
  tall: Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0),
  parts: [...document.querySelectorAll(${JSON.stringify(PARTS)})].map(part => {
    const box = part.getBoundingClientRect();
    return { id: part.id, x: box.left + scrollX, y: box.top + scrollY, width: box.width, height: box.height };
  }),
})`;

async function shootWidth(browser, session, job, width) {
  const send = (method, params) => browser.send(method, params, session);
  const phone = width < 600;
  const height = HEIGHTS[width] || OTHER_HEIGHT;
  const written = [];
  const notes = [];
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: phone ? 2 : 1, mobile: phone });
  await send('Emulation.setTouchEmulationEnabled', { enabled: phone });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: job.dark ? 'dark' : 'light' }] });

  const loaded = browser.once('Page.loadEventFired', session);
  loaded.catch(() => {});
  const answers = [];
  const deaf = browser.listen('Network.responseReceived', session, event => {
    if (event.type === 'Document') answers.push({ frame: event.frameId, status: event.response.status });
  });
  let go;
  try {
    go = await send('Page.navigate', { url: job.address });
    if (go.errorText) throw new Error('the page did not open: ' + go.errorText);
    await loaded;
  } finally {
    deaf();
  }
  // An error page is still a page and gets its pictures, but the reader must know what they show.
  const answer = answers.filter(one => one.frame === go.frameId).pop();
  if (answer && answer.status >= 400) notes.push('the address answered ' + answer.status + ': the pictures show an error page');
  const walked = await send('Runtime.evaluate', { expression: WALK, awaitPromise: true, returnByValue: true });
  if (walked.exceptionDetails) notes.push('a script of the page failed while it was scrolled');
  const measured = await send('Runtime.evaluate', { expression: MEASURE, returnByValue: true });
  const page = JSON.parse(measured.result.value);
  // Against the width that was asked for: a phone browser zooms out to fit a page that is too wide,
  // and then the page's own idea of the screen is as wide as the page.
  const over = page.wide - width;
  if (over > 1) notes.push('the page is ' + over + ' px wider than the screen');

  const save = async (suffix, clip) => {
    const params = { format: 'png' };
    if (clip) Object.assign(params, { captureBeyondViewport: true, clip: { ...clip, scale: 1 } });
    const { data } = await send('Page.captureScreenshot', params);
    const file = path.join(job.folder, job.name + '-' + width + suffix + (job.dark ? '-dark' : '') + '.png');
    const bytes = Buffer.from(data, 'base64');
    writeFileSync(file, bytes);
    written.push({ file, width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20) });
  };

  await save('');
  if (page.tall > TALLEST) notes.push('the page is ' + page.tall + ' px tall: the whole-page picture stops at ' + TALLEST);
  await save('-full', { x: 0, y: 0, width: Math.min(Math.max(width, page.wide), 3840), height: Math.min(page.tall, TALLEST) });
  if (job.sections) {
    const seen = new Set();
    for (const part of page.parts) {
      if (seen.has(part.id) || part.width < 1 || part.height < 1) continue;
      seen.add(part.id);
      await save('-' + filePart(part.id), { x: 0, y: Math.max(0, part.y), width, height: Math.min(part.height, TALLEST) });
    }
  }
  return { written, notes };
}

async function main() {
  const args = readArguments(process.argv.slice(2));
  if (!isAddress(args.page) && !(existsSync(args.page) && statSync(args.page).isFile())) fail('no such file: ' + args.page);
  if (args.cookies && !isAddress(args.page)) fail('--cookies goes with an address, not with a file');
  const cookies = args.cookies ? readCookies(args.cookies) : [];
  const file = findBrowser();
  if (!file) fail('no Chrome, Edge or Chromium found. Install one, or set CHROME_PATH to its program file.');
  mkdirSync(args.folder, { recursive: true });
  const job = {
    address: isAddress(args.page) ? args.page : pathToFileURL(path.resolve(args.page)).href,
    folder: path.resolve(args.folder),
    name: args.name ? filePart(args.name) : defaultName(args.page),
    sections: args.sections,
    dark: args.dark,
  };

  const profile = mkdtempSync(path.join(tmpdir(), 'shot-'));
  const browser = new Browser(file, profile);
  let failed = 0;
  let pictures = 0;
  let noted = 0;
  try {
    const { targetId } = await within(browser.send('Target.createTarget', { url: 'about:blank' }), 20, 'starting the browser');
    const { sessionId } = await browser.send('Target.attachToTarget', { targetId, flatten: true });
    await browser.send('Page.enable', {}, sessionId);
    await browser.send('Network.enable', {}, sessionId);
    for (const cookie of cookies) {
      const set = await browser.send('Network.setCookie', { name: cookie.name, value: cookie.value, url: job.address }, sessionId);
      if (!set.success) throw new Error('the browser refused the cookie ' + cookie.name);
    }
    for (const width of args.widths) {
      try {
        const { written, notes } = await within(shootWidth(browser, sessionId, job, width), args.timeout, 'width ' + width);
        for (const one of written) console.log(path.relative(process.cwd(), one.file).split(path.sep).join('/') + '  ' + one.width + 'x' + one.height);
        for (const note of notes) console.log('NOTE  ' + width + ': ' + note);
        pictures += written.length;
        noted += notes.length;
      } catch (error) {
        failed++;
        console.log('FAILED  ' + width + ': ' + error.message);
        if (browser.child.exitCode !== null) break;
      }
    }
  } catch (error) {
    failed++;
    console.log('FAILED  ' + error.message);
  } finally {
    await browser.close();
    try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* the folder is in the temporary folder */ }
  }
  // The last line, so that a reader need not search the list for the two words that matter.
  console.log('Done: ' + pictures + ' pictures, ' + noted + ' NOTE lines, ' + failed + ' FAILED');
  process.exit(failed ? 1 : 0);
}

main();
