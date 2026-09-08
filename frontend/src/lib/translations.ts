export type SupportedLang = "en" | "hi" | "te" | "mr";

export interface TranslationDict {
  brand: string;
  tagline: string;
  totalFarms: string;
  activeClaims: string;
  pendingPayout: string;
  highRiskFarms: string;
  runDemo: string;
  viewClaims: string;
  registerFarm: string;
  myClaimsTitle: string;
  fileNewClaim: string;
  claimId: string;
  farm: string;
  risk: string;
  coverAmount: string;
  status: string;
  actions: string;
  approved: string;
  pending: string;
  rejected: string;
  eligible: string;
  ineligible: string;
  zkProof: string;
  onChainTx: string;
  stepCreated: string;
  stepProof: string;
  stepChain: string;
  stepVerify: string;
  stepPaid: string;
}

export const TRANSLATIONS: Record<SupportedLang, TranslationDict> = {
  en: {
    brand: "FarmerPulse",
    tagline: "Parametric Crop Insurance & Zero-Knowledge Settlement",
    totalFarms: "Total Farms",
    activeClaims: "Active Claims",
    pendingPayout: "Pending Payout",
    highRiskFarms: "High-Risk Farms",
    runDemo: "Run 30-Sec Demo",
    viewClaims: "View Claims",
    registerFarm: "Register Farm",
    myClaimsTitle: "My Insurance Claims",
    fileNewClaim: "File New Claim",
    claimId: "Claim ID",
    farm: "Farm",
    risk: "Risk",
    coverAmount: "Cover Amount",
    status: "Status",
    actions: "Actions",
    approved: "Approved",
    pending: "Pending",
    rejected: "Rejected",
    eligible: "Eligible (≥ 60%)",
    ineligible: "Ineligible",
    zkProof: "ZK Proof Built",
    onChainTx: "On-Chain Log",
    stepCreated: "Created",
    stepProof: "ZK Proof",
    stepChain: "On-Chain Log",
    stepVerify: "Verification",
    stepPaid: "Paid Out",
  },
  hi: {
    brand: "फार्मर पल्स",
    tagline: "पैरामीट्रिक फसल बीमा व जीरो-नॉलेज दावा निपटान",
    totalFarms: "कुल खेत",
    activeClaims: "सक्रिय दावे",
    pendingPayout: "भुगतान राशि",
    highRiskFarms: "उच्च जोखिम वाले खेत",
    runDemo: "३०-सेकंड डेमो चलाएं",
    viewClaims: "दावे देखें",
    registerFarm: "नया खेत जोड़ें",
    myClaimsTitle: "मेरे फसल बीमा दावे",
    fileNewClaim: "नया दावा दर्ज करें",
    claimId: "दावा संख्या",
    farm: "खेत",
    risk: "जोखिम",
    coverAmount: "बीमा राशि",
    status: "स्थिति",
    actions: "कार्रवाई",
    approved: "स्वीकृत",
    pending: "प्रक्रियाधीन",
    rejected: "अस्वीकृत",
    eligible: "पात्र (≥ 60%)",
    ineligible: "अपात्र",
    zkProof: "ZK प्रमाण तैयार",
    onChainTx: "ब्लॉकचेन पर दर्ज",
    stepCreated: "दर्ज",
    stepProof: "ZK प्रमाण",
    stepChain: "ब्लॉकचेन",
    stepVerify: "सत्यापन",
    stepPaid: "भुगतान पूर्ण",
  },
  te: {
    brand: "ఫార్మర్ పల్స్",
    tagline: "పారామెట్రిక్ పంట బీమా & జీరో-నాలెడ్జ్ క్లెయిమ్ సెటిల్మెంట్",
    totalFarms: "మొత్తం పొలాలు",
    activeClaims: "యాక్టివ్ క్లెయిమ్‌లు",
    pendingPayout: "పరిహారం మొత్తం",
    highRiskFarms: "అధిక ప్రమాద పొలాలు",
    runDemo: "౩౦-సెకన్ల డెమో ప్రారంభించండి",
    viewClaims: "క్లెయిమ్‌లను చూడండి",
    registerFarm: "కొత్త పొలం నమోదు",
    myClaimsTitle: "నా పంట బీమా క్లెయిమ్‌లు",
    fileNewClaim: "కొత్త క్లెయిమ్ సమర్పించండి",
    claimId: "క్లెయిమ్ ఐడీ",
    farm: "పొలం",
    risk: "ప్రమాదం",
    coverAmount: "బీమా మొత్తం",
    status: "స్థితి",
    actions: "చర్యలు",
    approved: "ఆమోదించబడింది",
    pending: "పెండింగ్‌లో ఉంది",
    rejected: "తిరస్కరించబడింది",
    eligible: "అర్హత కలదు (≥ 60%)",
    ineligible: "అర్హత లేదు",
    zkProof: "ZK రుజువు సిద్ధం",
    onChainTx: "బ్లాక్‌చెయిన్ నమోదు",
    stepCreated: "నమోదు",
    stepProof: "ZK రుజువు",
    stepChain: "బ్లాక్‌చెయిన్",
    stepVerify: "ధృవీకరణ",
    stepPaid: "చెల్లింపు పూర్తయింది",
  },
  mr: {
    brand: "फार्मर पल्स",
    tagline: "पॅरामेट्रिक पीक विमा आणि शून्य-ज्ञान दावा निवारण",
    totalFarms: "एकूण शेतजमीन",
    activeClaims: "सक्रिय दावे",
    pendingPayout: "निकाली रक्कम",
    highRiskFarms: "उच्च जोखीम शेतजमीन",
    runDemo: "३०-सेकंद डेमो चालवा",
    viewClaims: "दावे पहा",
    registerFarm: "नवीन शेत जोडा",
    myClaimsTitle: "माझे पीक विमा दावे",
    fileNewClaim: "नवीन दावा नोंदवा",
    claimId: "दावा क्रमांक",
    farm: "शेत",
    risk: "जोखीम",
    coverAmount: "विमा रक्कम",
    status: "स्थिती",
    actions: "कृती",
    approved: "मंजूर",
    pending: "प्रलंबित",
    rejected: "नाकारले",
    eligible: "पात्र (≥ 60%)",
    ineligible: "अपात्र",
    zkProof: "ZK पुरावा तयार",
    onChainTx: "ब्लॉकचेन नोंद",
    stepCreated: "नोंदणी",
    stepProof: "ZK पुरावा",
    stepChain: "ब्लॉकचेन",
    stepVerify: "पडताळणी",
    stepPaid: "रक्कम वितरित",
  },
};
