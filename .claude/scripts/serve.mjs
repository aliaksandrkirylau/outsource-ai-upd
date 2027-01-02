#!/usr/bin/env node
// Serves a folder of prototypes to a browser on this machine, for what a page opened as a file
// cannot do there: run its scripts, load its fonts, be walked through with the keyboard.
//
//   node .claude/scripts/serve.mjs [folder] [port]
//
//   [folder]  default: work
//   [port]    default: 4173
//
// The first line printed is the address. It listens on 127.0.0.1 only and serves files from the
// folder only, never one above it. It runs until it is stopped: run it in the background and end
// it by its process id. No packages: Node 18 or newer.

import http from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.argv[2] || 'work');
const port = Number(process.argv[3] || 4173);
if (!existsSync(root) || !statSync(root).isDirectory()) {
  console.error('serve.mjs: no such folder: ' + root);
  process.exit(2);
}
if (!Number.isInteger(port) || port < 1024 || port > 65535) {
  console.error('serve.mjs: the port is a whole number from 1024 to 65535');
  process.exit(2);
}

const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif',
  '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.woff': 'font/woff', '.txt': 'text/plain; charset=utf-8',
};

function answer(response, code, text) {
  response.writeHead(code, { 'content-type': 'text/plain; charset=utf-8' });
  response.end(text);
}

const server = http.createServer((request, response) => {
  let name;
  try {
    name = decodeURIComponent(new URL(request.url, 'http://127.0.0.1').pathname);
  } catch {
    return answer(response, 400, 'bad address');
  }
  let file = path.join(root, name);
  if (file !== root && !file.startsWith(root + path.sep)) return answer(response, 404, 'not found');
  if (existsSync(file) && statSync(file).isDirectory()) file = path.join(file, 'index.html');
  if (!existsSync(file) || !statSync(file).isFile()) return answer(response, 404, 'not found');
  response.writeHead(200, {
    'content-type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream',
    'cache-control': 'no-store',
  });
  createReadStream(file).pipe(response);
});

server.on('error', error => {
  console.error('serve.mjs: ' + (error.code === 'EADDRINUSE' ? 'the port ' + port + ' is taken: give another one' : error.message));
  process.exit(1);
});
server.listen(port, '127.0.0.1', () => {
  console.log('http://127.0.0.1:' + port + '/');
  console.log('serving ' + root + ' (process ' + process.pid + ')');
});
