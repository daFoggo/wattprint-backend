// Crop the empty margin of the report PNGs so figures fill the slide area.
const sharp = require("sharp"); const path = require("path"); const fs = require("fs");
const SRC = path.resolve(__dirname, "../report/build/png"), DST = path.join(__dirname, "img");
fs.mkdirSync(DST, { recursive: true });
(async () => {
  for (const n of ["arch-overview","service-data","account-delete-sequence","envoy-gateway","wappi-sequence"]) {
    const buf = await sharp(path.join(SRC, n + ".png")).trim({ background: "#f5f5f5", threshold: 8 }).extend({top:24,bottom:24,left:24,right:24,background:"#f5f5f5"}).png().toBuffer();
    fs.writeFileSync(path.join(DST, n + ".png"), buf);
    const m = await sharp(buf).metadata(); console.log(n, m.width, m.height, (m.width/m.height).toFixed(3));
  }
})();
