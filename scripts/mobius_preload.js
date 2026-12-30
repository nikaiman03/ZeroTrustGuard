// ZeroTrustGuard - diagnostic preload for Mobius (logs real mysql2 errors, changes nothing else)
const mysql = require("C:/IoT/Mobius/node_modules/mysql2");
const orig = mysql.createPool;
mysql.createPool = function () {
  const p = orig.apply(this, arguments);
  const og = p.getConnection.bind(p);
  p.getConnection = function (cb) {
    return og(function (err, conn) {
      if (err) {
        console.error("[mobius-dbg] getConnection ERR code=" + err.code + " errno=" + err.errno + " msg=" + err.message);
      }
      cb(err, conn);
    });
  };
  return p;
};
