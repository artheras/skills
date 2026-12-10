const selector = document.getElementById("state");
const direction = document.getElementById("direction");
const theme = document.getElementById("theme");
const workbench = document.querySelector(".pack-workbench");
const preview = document.getElementById("review-preview");
const statusMessage = document.getElementById("state-announcement");

const sampleRows = [
  {label: "Gross margin", reported: "47.00%", source: "46.21%", delta: "−0.79 pp", status: "difference",
    sourceReference: {label: "Sample filing", location: "p. 12"},
    evidence: "Difference: −0.79 percentage points."},
  {label: "Revenue", reported: "$390m", source: "$390m", status: "matches",
    sourceReference: {label: "Sample filing", location: "p. 12"},
    evidence: "Current period, in USD millions."},
  {label: "Operating cash flow", reported: "$74m", status: "not_verifiable",
    evidence: "The supplied excerpt does not contain this line. No conclusion was reached."},
  {label: "R&D expense", status: "invalid_claim",
    evidence: "The sample claim omitted the reporting period and was not evaluated."},
];

function showState() {
  AriaReviewPanel.render(preview, {state: selector.value, rows: sampleRows, presentation: direction.value});
  statusMessage.textContent = "Preview: " + direction.selectedOptions[0].textContent + " · " + selector.selectedOptions[0].textContent;
}

direction.addEventListener("change", showState);
selector.addEventListener("change", showState);
theme.addEventListener("change", () => { workbench.dataset.theme = theme.value; });
showState();
