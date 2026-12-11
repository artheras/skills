// SPDX-License-Identifier: Apache-2.0
// Synthetic, not company data. One fixture for all layout directions.
"use strict";
const AriaStudyFixture = (() => {
 const proof = {
  period:"FY2026",
  claim:"68.4%",
  source:"64.2%",
  delta:"+4.2 pp",
  sourceLabel:"Synthetic FY2026 income statement",
  location:"Table 2, row 7",
  cutoff:"31 January 2027",
 };
 return {...proof, rows:[
    {id:"M-01",code:"M-01",title:"Gross margin",subtitle:proof.period+" · "+proof.location,category:"Difference",tone:"review",
      description:"The draft shows "+proof.claim+". The supplied statement shows "+proof.source+" for "+proof.period+".",
      facts:[["Draft",proof.claim],["Source",proof.source],["Difference",proof.delta],["Source reference",proof.sourceLabel+" · "+proof.location]],
      noteLabel:"Next action",note:"Confirm the denominator and replace the draft value only after review."},
    {id:"M-02",code:"M-02",title:"Revenue",subtitle:"FY2026 · Table 2, row 2",category:"Matched",tone:"ready",
      description:"The draft and statement both show USD 120.0m for FY2026.",
      facts:[["Draft","USD 120.0m"],["Source","USD 120.0m"],["Period","FY2026"]],
      noteLabel:"Next action",note:"No discrepancy in this fixture."},
    {id:"M-03",code:"M-03",title:"Adjusted operating margin",subtitle:"FY2026 · Reconciliation not supplied",category:"Needs evidence",
      description:"The draft shows 22%. No adjusted reconciliation was provided in this sample.",
      facts:[["Draft","22%"],["Source","Not supplied"],["Status","Unverified"]],
      noteLabel:"Next action",note:"Request the reconciliation; missing evidence is not a mismatch."},
  ]};
})();
