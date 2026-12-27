// Reads a deal JSON on stdin, writes the screen result as JSON.
import { screen } from './engine.mjs';
let s = ''; for await (const c of process.stdin) s += c;
process.stdout.write(JSON.stringify(screen(JSON.parse(s)), (k, v) => (v === Infinity ? null : v)));
