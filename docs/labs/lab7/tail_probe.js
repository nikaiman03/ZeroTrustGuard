const fs = require('fs');
const { Tail } = require('C:/IoT/monitoring/nodered-data/node_modules/tail');
const file = 'C:/Users/nikni/lab7/tailtest.log';
fs.writeFileSync(file, '');
const t = new Tail(file, { separator: '\n', flushAtEOF: true, useWatchFile: true, interval: 1000 });
t.on('line', d => console.log('LINE:', d));
t.on('error', e => console.log('ERR:', e.message));
setTimeout(() => { fs.appendFileSync(file, '{"a":1}\n{"a":2}\n'); console.log('appended'); }, 1500);
setTimeout(() => { process.exit(0); }, 7000);
