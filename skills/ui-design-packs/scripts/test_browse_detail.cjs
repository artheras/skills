const {test} = require("node:test");
const assert = require("node:assert/strict");
require("../assets/browse-detail/browse.js");
const {selectRows} = AriaBrowseDetail;
const rows = [
  {title:"Statement import",subtitle:"Data Studio",category:"Review",code:"PRJ-014"},
  {title:"ＡＢＣ 项目交接",subtitle:"项目团队",category:"Ready",code:"PRJ-015"},
];
test("search intersects normalized terms and exact category", () => {
  assert.deepEqual(selectRows(rows,"  IMPORT   studio ","Review"), [rows[0]]);
  assert.deepEqual(selectRows(rows,"abc 交接","Ready"), [rows[1]]);
  assert.deepEqual(selectRows(rows,"import","Ready"), []);
  assert.deepEqual(selectRows(rows,"abc","ready"), []);
});
test("preserves order and never mutates input", () => {
  const frozen = Object.freeze(rows.map(Object.freeze));
  assert.deepEqual(selectRows(frozen,"",""), rows);
  assert.deepEqual(selectRows(frozen,"no matches",""), []);
  assert.deepEqual(selectRows([],"",""), []);
});
