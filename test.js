// node test.js
const a = require("assert"), m = require("./docs/app.js");
const rows = m.parseCSV("time,gpu_total,gpu_free,gpu_queued\n2026-01-01T01:00:00Z,10,2,30\n2026-01-01T00:30:00Z,0,0,5\n2026-01-01T04:00:00Z,10,5,0\n2026-01-01T04:30:00Z,10,,1x\n");
a.equal(rows.length, 3); a.ok(rows[0].time < rows[1].time);
a.equal(m.alloc("gpu")(rows[0]), null); a.equal(Math.round(m.alloc("gpu")(rows[1])), 80); a.equal(m.pressure("gpu")(rows[1]), 3);
a.deepEqual(m.segments(rows, r => r.gpu_total).map(s => s.length), [2, 1]);
a.deepEqual([4, 11.6, 169].map(m.niceStep), [1, 5, 50]);
a.equal(m.nearest(rows, rows[2].time - 1), 2);
console.log("ok");
