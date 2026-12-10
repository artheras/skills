// SPDX-License-Identifier: Apache-2.0
"use strict";
const byId = id => document.getElementById(id);
const row = (code, title, subtitle, category, tone, description, facts, noteLabel, note) =>
  ({id:code, code, title, subtitle, category, tone, description, facts, noteLabel, note});
const fixtures = {
  projects: {
    eyebrow:"STUDIO / DELIVERY", title:"Projects in motion",
    intro:"Find a project, see its handoff, and get back to the same results without starting over.",
    caption:"PROJECTS TOTAL", noun:"projects", placeholder:"Try “import” or “QA”",
    filters:["Needs review", "In progress", "Ready"],
    firstTitle:"No projects yet", firstHelp:"This view fills when your project workspace has its first item.",
    rows:[
      row("PRJ-014","Statement import","Data Studio · Updated today","Needs review","review",
        "Preview the first import from the sample ledger and check which rows still need a decision.",
        [["Owner","Data Studio"],["Milestone","Import QA"],["Next","Review 2 rows"]],
        "Handoff","Sample status only. No ledger has been uploaded or changed."),
      row("PRJ-016","Quarterly reporting","Finance Ops · Updated yesterday","In progress","",
        "Prepare the report shell with aligned periods and a visible source reference.",
        [["Owner","Finance Ops"],["Milestone","Report shell"]],"Handoff","The source labels are ready for an internal review."),
      row("PRJ-019","Keyboard navigation","Design Systems · Updated yesterday","Ready","ready",
        "Check that the return action takes keyboard users back to the row they came from.",
        [["Owner","Design Systems"],["Milestone","Keyboard pass"]],"Handoff","This fixture is not a screen-reader verification."),
      row("PRJ-021","项目交接记录与质量检查","项目交接示例 · Updated yesterday","In progress","",
        "保持搜索条件，查看项目交接详情，再返回原来的列表位置。",
        [["Owner","项目团队"],["Milestone","交接检查"]],"Handoff","这是一条本地示例记录。"),
    ],
  },
  library: {
    eyebrow:"FIELDNOTES / COLLECTION 01", title:"The reference shelf",
    intro:"An editorial index for working notes, reusable patterns, and original illustrations.",
    caption:"ITEMS IN COLLECTION", noun:"resources", placeholder:"Try “layout” or “empty”",
    filters:["Pattern", "Illustration", "Guide"],
    firstTitle:"The shelf is empty", firstHelp:"This view fills when your library has its first resource.",
    rows:[
      row("REF-001","Quiet navigation","Pattern · Layout and hierarchy","Pattern","",
        "Let the work lead. Quiet links and a single active item tell users where they are without competing for attention.",
        [["Format","Design pattern"],["Use","Working apps"],["License","Sample"]],
        "Use it when","There are several sections but one immediate user task. Keep secondary actions nearby, not prominent."),
      row("REF-002","Empty without confusion","Illustration · Search and onboarding","Illustration","",
        "Two original line illustrations communicate different states: an empty collection and a search with no matches.",
        [["Format","SVG"],["Use","Empty states"],["License","Apache-2.0"]],
        "Use it when","There is a clear next action or explanation. Omit decoration in data-dense views."),
      row("REF-003","The return path","Guide · Mobile details","Guide","",
        "Opening a detail should not discard filters or move the user to the top of an unrelated list.",
        [["Format","Integration note"],["Use","Compact view"]],"Use it when","The detail replaces the list on a narrow screen."),
    ],
  },
};
let mode = "projects";
let blank = false;
function show() {
  const current = fixtures[mode];
  byId("main").dataset.mode = mode;
  for (const id of Object.keys(fixtures)) byId(id).setAttribute("aria-pressed", String(id === mode));
  for (const [id,key] of [["eyebrow","eyebrow"],["title","title"],["intro","intro"],["caption","caption"]]) {
    byId(id).textContent = current[key];
  }
  byId("number").textContent = String(blank ? 0 : current.rows.length).padStart(2,"0");
  byId("toggle").setAttribute("aria-pressed",String(blank));
  byId("toggle").textContent = blank ? "Restore sample data" : "Show first-use state";
  AriaBrowseDetail.mount(byId("sample"), {...current, rows:blank ? [] : current.rows},
    {firstUse:"first-use.svg",noMatch:"no-match.svg"});
}
for (const id of Object.keys(fixtures)) byId(id).addEventListener("click", () => {
  if (mode === id) return;
  mode = id;
  blank = false;
  show();
});
byId("toggle").addEventListener("click", () => {blank = !blank; show();});
show();
