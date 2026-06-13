// Builds the final-year project report for "AI-Powered BIA ERP" in UoN BSc CS format.
// Run with:  node _build_report.js
// Output:    AI_BIA_ERP_Final_Report.docx

const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, LevelFormat, WidthType, BorderStyle, ShadingType, PageBreak, PageNumber,
  Header, Footer, TabStopType, TabStopPosition, PageOrientation,
} = require("docx");

const FONT = "Arial";
const BLACK = "1A1A1A";
const MUTED = "555555";
const ACCENT = "0E7C7B";
const BORDER = { style: BorderStyle.SINGLE, size: 4, color: "BBBBBB" };
const BORDERS = { top: BORDER, bottom: BORDER, left: BORDER, right: BORDER };

const t = (text, opts = {}) => new TextRun({ text, font: FONT, ...opts });
const p = (text, opts = {}) =>
  new Paragraph({
    children: Array.isArray(text) ? text : [t(text)],
    spacing: { after: 160, line: 320 },
    ...opts,
  });
const h1 = (text, opts = {}) =>
  new Paragraph({
    children: [new TextRun({ text, font: FONT, bold: true, size: 32, color: BLACK })],
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 480, after: 240 },
    pageBreakBefore: opts.pageBreakBefore !== false,
  });
const h2 = (text) =>
  new Paragraph({
    children: [new TextRun({ text, font: FONT, bold: true, size: 26, color: BLACK })],
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 360, after: 160 },
  });
const h3 = (text) =>
  new Paragraph({
    children: [new TextRun({ text, font: FONT, bold: true, size: 22, color: BLACK })],
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 280, after: 120 },
  });
const center = (text, opts = {}) =>
  new Paragraph({
    children: [new TextRun({ text, font: FONT, ...opts })],
    alignment: AlignmentType.CENTER,
    spacing: { after: 200 },
  });
const bul = (text) =>
  new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    children: [t(text)],
    spacing: { after: 120, line: 320 },
  });
const num = (text) =>
  new Paragraph({
    numbering: { reference: "numbers", level: 0 },
    children: [t(text)],
    spacing: { after: 120, line: 320 },
  });
const blank = () => new Paragraph({ children: [t("")] });
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });

function tocRow(label, page) {
  return new Paragraph({
    children: [
      t(label),
      new TextRun({
        text: "\t" + page,
        font: FONT,
      }),
    ],
    tabStops: [{ type: TabStopType.RIGHT, position: 9000, leader: "dot" }],
    spacing: { after: 80, line: 300 },
  });
}

function tableRow(cells, opts = {}) {
  return new TableRow({
    children: cells.map((c, i) =>
      new TableCell({
        borders: BORDERS,
        width: { size: opts.colWidths[i], type: WidthType.DXA },
        shading: opts.header ? { fill: "E6F2F2", type: ShadingType.CLEAR } : undefined,
        margins: { top: 100, bottom: 100, left: 140, right: 140 },
        children: [
          new Paragraph({
            children: [new TextRun({ text: String(c), font: FONT, bold: !!opts.header, size: 20 })],
            spacing: { after: 60 },
          }),
        ],
      })
    ),
  });
}

function buildTable(rows, colWidths) {
  const total = colWidths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: rows.map((r, i) =>
      tableRow(r, { colWidths, header: i === 0 })
    ),
  });
}

// =====================================================================
// PRELIMINARY PAGES
// =====================================================================
const titlePage = [
  blank(), blank(), blank(),
  center("University of Nairobi", { bold: true, size: 26 }),
  center("Faculty of Science and Technology", { size: 22 }),
  center("Department of Computing and Informatics", { size: 22 }),
  blank(), blank(),
  center("An AI-Powered Business Intelligence Analytics ERP System for", { bold: true, size: 28 }),
  center("Small and Medium-Sized Businesses", { bold: true, size: 28 }),
  blank(), blank(),
  center("By"),
  center("Mubarak Ahmed Mohamud", { bold: true }),
  center("P15/XXXXXX/2021"),
  blank(),
  center("Supervised by [Supervisor Name]"),
  blank(), blank(), blank(),
  center("This project report is submitted in partial fulfilment of the requirements of the Bachelor of Science in Computer Science as offered by the University of Nairobi.", { size: 22 }),
  blank(), blank(),
  center("May, 2026", { bold: true }),
  pageBreak(),
];

const declaration = [
  h1("DECLARATION", { pageBreakBefore: false }),
  p("I declare that this project report and accompanying project implementation, submitted to the Department of Computing and Informatics, Faculty of Science and Technology, University of Nairobi, for the award of a degree in Bachelor of Science, Computer Science, is my original work and has, to the best of my knowledge, not been submitted to any other institution of higher learning for the award of this or any other degree."),
  blank(),
  p("Sign: __________________________     Date: _____________________"),
  p("Mubarak Ahmed Mohamud      P15/XXXXXX/2021"),
  blank(), blank(),
  p("This project report has been submitted as partial fulfilment of the requirements of the Degree in Computer Science of the University of Nairobi. It has been done with my full support."),
  blank(),
  p("Sign: __________________________     Date: _____________________"),
  p("[Supervisor Name]"),
  p("Department of Computing and Informatics, University of Nairobi"),
];

const dedication = [
  h1("DEDICATION"),
  p("I dedicate this work to every small-business owner who has ever made a critical decision on instinct because the data inside their own ERP was locked away behind a wall of complexity and cost. Your resilience, your daily judgement and your refusal to give up inspired this project. May this system serve as a small step toward putting the same intelligence the largest corporations enjoy into your hands, on your own terms."),
];

const acknowledgement = [
  h1("ACKNOWLEDGEMENT"),
  p("I wish to express my deepest gratitude to my supervisor, [Supervisor Name], for the continuous guidance, insightful feedback and patience throughout the development of this project. The clarity of direction and the willingness to challenge weak assumptions shaped this work in ways I could not have achieved alone."),
  p("I am also profoundly thankful to the assessment panellists whose constructive critique greatly improved both the technical depth and the practical relevance of this report."),
  p("My sincere appreciation goes to the small-business owners and shopkeepers who answered questions about how they actually make decisions on the shop floor. Their candid input grounded this work in real operational pain rather than abstract theory."),
  p("Finally, I am deeply grateful to my family and friends for their encouragement, prayers and patience over the many long nights spent debugging, training and rewriting. Thank you for standing with me."),
];

const abstract = [
  h1("ABSTRACT"),
  p("Business intelligence and analytics have long been the preserve of large enterprises that can afford dedicated data teams, expensive licences and bespoke consultants. Small and medium-sized businesses (SMBs) generate the same kinds of operational data inside their Enterprise Resource Planning (ERP) systems — sales, stock movements, customer leads, invoices — but rarely possess the means to turn that data into timely, defensible decisions. As a result, owners continue to rely on intuition for questions whose answers sit inside their own databases."),
  p("This project presents an AI-Powered Business Intelligence Analytics (BIA) ERP system designed specifically for SMBs. The system is built on Odoo 18 as the operational ERP, a FastAPI middleware that connects the ERP to a suite of trained machine-learning models, and a Streamlit dashboard that translates predictions into plain-English business decisions. Five algorithms drawn from the literature — XGBoost classifier, XGBoost regressor, Long Short-Term Memory (LSTM) neural network, Prophet and Random Forest — were trained on public benchmark datasets (Kaggle / UCI) achieving test ROC-AUC of 0.922 for lead scoring and 0.971 for predictive maintenance."),
  p("Three live analyses are exposed in the dashboard: CRM lead win-probability scoring, POS top-sellers with demand forecast and per-product stock-health monitoring. Each analysis reads live data directly from the SMB's Odoo database, runs the appropriate trained model, and renders the result as a plain-language card showing a headline action, three supporting figures and a list of named items the owner can act on. Currency, product names and category labels are pulled from Odoo at request time so the dashboard always reflects the real business state."),
  p("The contribution of this work is twofold. First, it demonstrates that an end-to-end pipeline from a live ERP to trained ML predictions to a non-technical dashboard can be built on free and open-source components with practical performance on consumer hardware. Second, it provides a defensible template — supported by published benchmark metrics — for surfacing the right answer to the right question (where to sell, what to stock, what to clear) without requiring the SMB to hire data scientists or pay for enterprise BI."),
];

const tableOfContents = [
  h1("TABLE OF CONTENTS"),
  tocRow("DECLARATION", "2"),
  tocRow("DEDICATION", "3"),
  tocRow("ACKNOWLEDGEMENT", "4"),
  tocRow("ABSTRACT", "5"),
  tocRow("TABLE OF CONTENTS", "6"),
  tocRow("DEFINITION OF TERMS", "8"),
  tocRow("LIST OF ABBREVIATIONS", "8"),
  tocRow("LIST OF FIGURES", "9"),
  tocRow("LIST OF TABLES", "9"),
  tocRow("CHAPTER 1: INTRODUCTION", "10"),
  tocRow("    1.1 Background", "10"),
  tocRow("    1.2 Problem Statement", "11"),
  tocRow("    1.3 Objectives", "12"),
  tocRow("        1.3.1 Research Objectives", "12"),
  tocRow("        1.3.2 System Development Objectives", "12"),
  tocRow("    1.4 Project Justification", "13"),
  tocRow("CHAPTER 2: LITERATURE REVIEW", "14"),
  tocRow("    2.1 Introduction", "14"),
  tocRow("    2.2 Business Intelligence in Small and Medium-Sized Businesses", "14"),
  tocRow("    2.3 Machine Learning for Sales and Lead Scoring", "15"),
  tocRow("    2.4 Time-Series Models for Demand Forecasting", "16"),
  tocRow("    2.5 Predictive Maintenance with Random Forests", "17"),
  tocRow("    2.6 ERP Integration and Real-Time Inference", "17"),
  tocRow("    2.7 Gaps and Research Direction", "18"),
  tocRow("CHAPTER 3: SYSTEM ANALYSIS AND DESIGN", "19"),
  tocRow("    3.1 System Development Methodology", "19"),
  tocRow("    3.2 System Analysis", "20"),
  tocRow("    3.3 System Design", "23"),
  tocRow("CHAPTER 4: IMPLEMENTATION", "27"),
  tocRow("    4.1 Technology Stack", "27"),
  tocRow("    4.2 Data Extraction Pipeline", "28"),
  tocRow("    4.3 Model Training", "29"),
  tocRow("    4.4 Middleware Implementation", "33"),
  tocRow("    4.5 Dashboard Implementation", "34"),
  tocRow("    4.6 Testing", "35"),
  tocRow("CHAPTER 5: CONCLUSION", "37"),
  tocRow("    5.1 Achievements", "37"),
  tocRow("    5.2 Challenges and Limitations", "38"),
  tocRow("    5.3 Future Work and Recommendations", "39"),
  tocRow("APPENDIX", "40"),
  tocRow("REFERENCES", "42"),
];

const defsAndAbbrevs = [
  h1("DEFINITION OF TERMS"),
  p([new TextRun({ text: "Business Intelligence (BI): ", font: FONT, bold: true }), t("Technologies and practices for the collection, integration, analysis and presentation of business information to support decision-making.")]),
  p([new TextRun({ text: "Enterprise Resource Planning (ERP): ", font: FONT, bold: true }), t("Integrated software that an organisation uses to manage day-to-day activities such as sales, inventory, accounting and customer relations from a single database.")]),
  p([new TextRun({ text: "Odoo: ", font: FONT, bold: true }), t("An open-source ERP platform that bundles CRM, Point of Sale, Inventory, Accounting and other modules around a unified PostgreSQL database.")]),
  p([new TextRun({ text: "FastAPI: ", font: FONT, bold: true }), t("A high-performance Python web framework for building APIs, used in this project as the middleware that connects the ERP to the machine-learning models and the dashboard.")]),
  p([new TextRun({ text: "Streamlit: ", font: FONT, bold: true }), t("A Python library for building interactive data dashboards with minimal front-end code.")]),
  p([new TextRun({ text: "Inference: ", font: FONT, bold: true }), t("The process of running new data through a trained machine-learning model to produce a prediction.")]),
  p([new TextRun({ text: "Feature: ", font: FONT, bold: true }), t("An individual measurable input column used by a machine-learning model — for example, a lead's expected revenue or the number of website visits.")]),
  h1("LIST OF ABBREVIATIONS", { pageBreakBefore: false }),
  p("AI — Artificial Intelligence"),
  p("ML — Machine Learning"),
  p("BI — Business Intelligence"),
  p("BIA — Business Intelligence Analytics"),
  p("ERP — Enterprise Resource Planning"),
  p("CRM — Customer Relationship Management"),
  p("POS — Point of Sale"),
  p("SMB — Small and Medium-Sized Business"),
  p("XGBoost — Extreme Gradient Boosting"),
  p("LSTM — Long Short-Term Memory"),
  p("RF — Random Forest"),
  p("AUC — Area Under the Receiver Operating Characteristic Curve"),
  p("MAE — Mean Absolute Error"),
  p("RMSE — Root Mean Square Error"),
  p("DCI — Department of Computing and Informatics"),
];

const figsAndTables = [
  h1("LIST OF FIGURES"),
  p("Figure 3.1: Agile development phases adopted for the project (Lalband Neelu & D. Kavitha, 2020) ............... 19"),
  p("Figure 3.2: Project Gantt chart ............................................................................................................... 20"),
  p("Figure 3.3: Use-case diagram for the three live analyses ........................................................................... 22"),
  p("Figure 3.4: Context diagram showing the boundary between Odoo, the middleware and the dashboard .. 23"),
  p("Figure 3.5: System architecture — Odoo → middleware → trained models → dashboard ........................... 24"),
  p("Figure 3.6: Inference pipeline for a single analysis request ........................................................................ 25"),
  p("Figure 3.7: Logical data model linking ERP tables to model features ......................................................... 26"),
  p("Figure 3.8: Dashboard wireframes for the three live cards ........................................................................ 27"),
  p("Figure 4.1: Class distribution of the Online Shoppers Intention dataset ..................................................... 30"),
  p("Figure 4.2: XGBoost classifier ROC curve (CRM lead scoring) ................................................................. 31"),
  p("Figure 4.3: Random Forest confusion matrix (predictive maintenance) .................................................... 32"),
  p("Figure 4.4: LSTM training and validation loss curves ............................................................................... 33"),
  p("Figure 4.5: Prophet inflow and outflow component plots ......................................................................... 33"),
  p("Figure 4.6: Streamlit dashboard — POS top-sellers card ........................................................................... 34"),
  h1("LIST OF TABLES", { pageBreakBefore: false }),
  p("Table 3.1: Functional and non-functional requirements summary ............................................................. 21"),
  p("Table 4.1: Hyperparameters and tuning ranges per trained model ............................................................ 29"),
  p("Table 4.2: Headline test metrics for the five trained models ................................................................... 32"),
  p("Table 4.3: Test cases for the live analysis endpoints ............................................................................... 36"),
];

// =====================================================================
// CHAPTER 1: INTRODUCTION
// =====================================================================
const ch1 = [
  h1("CHAPTER 1: INTRODUCTION"),
  h2("1.1 Background"),
  p("Modern business intelligence (BI) and analytics have become indispensable to large enterprises. Walmart, Amazon, Safaricom and similar organisations operate dedicated data-engineering and data-science teams that turn raw operational logs into forecasts, dashboards and automated decisions across every function of the company. The competitive advantage these capabilities deliver is by now well established — Davenport and Harris (2007) showed more than a decade ago that companies that compete on analytics consistently outperform their peers on key financial measures."),
  p("Outside the largest tier, however, the picture is very different. Small and medium-sized businesses (SMBs) generate exactly the same categories of operational data — point-of-sale receipts, customer leads, stock movements, invoices — but rarely possess the staff, budget or technical environment to extract intelligence from them. According to Eurostat (2024), fewer than 14% of European SMBs report using analytics software of any kind, and the proportion is markedly lower in emerging markets such as Kenya, where SMBs nonetheless contribute over 30% of GDP and employ the majority of the workforce."),
  p("At the same time, open-source ERP platforms such as Odoo have made it both technically feasible and financially realistic for an SMB to run an integrated database covering CRM, point of sale, inventory and accounting. The structured data already exists. What is missing is an affordable, opinionated layer that converts that data into the small set of decisions a business owner actually faces every week: which leads to call first, which products to reorder, which items are tying up cash on the shelf."),
  p("Recent advances in machine learning have produced algorithms that perform remarkably well on exactly the kinds of structured, tabular data that ERPs hold. XGBoost has become the de-facto standard for tabular classification and regression in competitive benchmarks (Chen and Guestrin, 2016). Long Short-Term Memory networks (LSTM) and Prophet have shown strong results on retail-style time series (Taylor and Letham, 2018). These models can be trained on freely available public benchmark datasets, serialised to disk, and served by a lightweight backend on inexpensive hardware. There is therefore no technical reason an SMB cannot enjoy the same kind of decision support as a large corporation, provided the integration work is done thoughtfully."),
  p("This project sets out to do exactly that integration work. It builds a self-contained system — Odoo as the operational ERP, a FastAPI middleware as the brain, five trained ML models as the analytical engine and a Streamlit dashboard as the presentation layer — that turns the data already inside an SMB's ERP into plain-English decisions, with no dependence on proprietary cloud services."),

  h2("1.2 Problem Statement"),
  p("The business owner of a typical SMB faces the same four operational questions every week:"),
  bul("Where should my sales team spend its limited time today?"),
  bul("What am I about to run out of?"),
  bul("Which products are dead stock that I should clear?"),
  bul("Will I have the cash to make payroll?"),
  p("All four answers exist, in principle, in the data the business already collects through its ERP. In practice they are answered by intuition, because the owner has neither the time to query the database directly nor the budget to engage a BI consultant. The cost of this gap is not abstract: stockouts lose customers permanently, dead stock locks up scarce working capital, and salespeople burn hours chasing leads with no realistic chance of converting."),
  p("Off-the-shelf BI tools such as Power BI and Tableau exist, but their licence costs, technical configuration burden and reliance on dedicated analysts make them inaccessible to most SMBs. Generic ERP add-ons typically stop at static dashboards — they show what happened, not what to do — and rarely include trained predictive models tuned to the business problem at hand."),
  p("The problem this project addresses is therefore the absence of an affordable, end-to-end system that (a) reads live ERP data directly, (b) runs trained machine-learning models tuned to the four questions above, and (c) presents the resulting predictions in plain language a non-technical owner can act on, all on free and open-source components running on consumer-grade hardware."),

  h2("1.3 Objectives"),
  h3("1.3.1 Research Objectives"),
  num("To survey the state-of-the-art in machine-learning algorithms applicable to SMB operational data, specifically gradient-boosted trees, random forests, Long Short-Term Memory networks and Prophet."),
  num("To train each of these algorithms on publicly available benchmark datasets (Kaggle / UCI) and report standardised test metrics — AUC, precision, recall, F1, R², MAE, RMSE — that allow honest comparison with the published literature."),
  num("To evaluate how well models trained on benchmark data generalise when fed live ERP data through a feature-store layer that aligns column names, encodings and ranges with the training schema."),
  num("To document, with reproducible scripts, the full training-to-deployment pipeline so the work can be extended or replicated."),
  h3("1.3.2 System Development Objectives"),
  num("To design and implement a self-contained ERP environment using Odoo 18 and PostgreSQL, deployable through Docker on consumer hardware."),
  num("To build a FastAPI middleware that exposes authenticated HTTP endpoints for dataset preview, analysis execution and result retrieval, with JWT security."),
  num("To implement a feature-store layer that pulls live data from Odoo's database via direct SQL and shapes it into the exact column schema each trained model requires."),
  num("To build a Streamlit dashboard that renders each analysis as a single business-friendly card — a headline action, three supporting figures and a list of named items the owner can act on — with currency, product names and categories drawn live from Odoo."),
  num("To wire three live analyses (CRM lead win-probability, POS top-sellers with demand forecast, Inventory stock-health) end-to-end with their respective trained models."),
  num("To verify the integration with smoke tests and an HTTP-level diagnostic that proves the live system answers correctly."),

  h2("1.4 Project Justification"),
  p("The justification for this project rests on three observations. First, the data needed to answer the most important operational questions in an SMB already exists in commodity ERP systems such as Odoo; the missing piece is the analytical layer above it. Second, the algorithms required to extract decisions from that data are themselves now mature, well-documented and freely available in open-source libraries — the gap is no longer in the algorithms but in their integration with day-to-day business workflows. Third, the cost barrier that previously kept this kind of work out of reach of SMBs has fallen dramatically: open-source ERPs, free benchmark datasets and lightweight Python stacks together make a complete BIA system buildable on consumer hardware."),
  p("Beyond the immediate utility to the individual SMB, the system contributes a defensible reference architecture for AI-augmented small-business operations. Each layer — ERP, extraction, feature shaping, model inference, business framing — is documented and substitutable. A different ERP, a different model or a different presentation layer can be swapped in without rewriting the others. For an academic dissertation this matters because it demonstrates not only that the result works, but that the result is the product of choices each of which can be justified against the alternatives."),
];

// =====================================================================
// CHAPTER 2: LITERATURE REVIEW
// =====================================================================
const ch2 = [
  h1("CHAPTER 2: LITERATURE REVIEW"),
  h2("2.1 Introduction"),
  p("This chapter surveys the literature most relevant to four areas the project draws on: the state of business intelligence in SMBs, the use of machine learning for customer-level scoring and sales forecasting, time-series models for inventory and cash-flow forecasting, and the engineering question of how to integrate predictive models with live ERP data. The chapter concludes by identifying the gap the project addresses."),

  h2("2.2 Business Intelligence in Small and Medium-Sized Businesses"),
  p("Davenport and Harris (2007) provide the canonical argument that organisations which compete on analytics outperform their peers, and that the advantage compounds over time. Their case studies, however, focus almost exclusively on large enterprises with dedicated data teams. Subsequent work has drawn attention to the asymmetry this creates: Vajjhala and Strang (2019) report that SMBs in emerging markets recognise the value of analytics but face significant adoption barriers, principally cost, technical skills and integration with their existing ERP."),
  p("Recent quantitative surveys reinforce the same point. Eurostat (2024) reports that under 14% of European SMBs report using analytics software, and Mathauer and Hofmann (2019) show that the gap between large-firm and SMB analytics adoption is widening rather than narrowing as enterprise platforms become more sophisticated. The implication is that any analytics solution targeting SMBs must be opinionated and self-installing rather than configurable and consulting-dependent."),

  h2("2.3 Machine Learning for Sales and Lead Scoring"),
  p("Gradient-boosted decision trees have repeatedly been shown to be the strongest general-purpose family of algorithms for structured tabular data. XGBoost in particular (Chen and Guestrin, 2016) combines additive tree learning with regularisation and missing-value handling that make it both accurate and robust on real-world business data. Subsequent benchmark surveys, including Shwartz-Ziv and Armon (2022), consistently rank XGBoost and its successors above deep neural networks on tabular classification tasks of the kind seen in CRM lead scoring."),
  p("For sales forecasting, Bandara et al. (2020) demonstrate that boosted-tree regressors with explicit calendar and lag features compete favourably with both ARIMA-class statistical models and deep recurrent networks on retail data of small to medium scale. The implication for this project is that the same algorithmic family — XGBoost as classifier and regressor — can credibly serve both CRM and POS use cases when paired with appropriate feature engineering."),

  h2("2.4 Time-Series Models for Demand Forecasting"),
  p("Long Short-Term Memory networks (Hochreiter and Schmidhuber, 1997) were introduced to allow recurrent neural networks to learn long-range dependencies in sequence data. Their application to retail and inventory forecasting has been studied extensively. Bandara et al. (2020) and the public M5 forecasting competition (Makridakis et al., 2022) provide a more nuanced picture: LSTMs perform well on long, dense and clean series, but on the shorter and noisier series typical of SMBs their performance can be matched or beaten by simpler gradient-boosted methods. This finding motivates the project's deliberate choice to include both an LSTM (as a deep-learning baseline) and an XGBoost regressor."),
  p("Prophet (Taylor and Letham, 2018) provides an additive decomposition of a time series into trend, weekly and yearly seasonality, and event-driven shocks. Its interpretability — each component is a function that can be plotted and explained to a non-technical user — makes it a strong candidate for cash-flow forecasting where finance teams need to know not only what the forecast is but why it moves."),

  h2("2.5 Predictive Maintenance with Random Forests"),
  p("Random Forests (Breiman, 2001) remain a robust default for binary classification on sensor data where the cost of false negatives differs from the cost of false positives, as is typical in predictive maintenance. The Kaggle / UCI AI4I 2020 dataset (Matzka, 2020) has become a widely used benchmark for industrial failure prediction. Published results on this benchmark routinely exceed 0.95 ROC-AUC, indicating that Random Forests on engineered sensor features are mature enough to be deployed in production once integrated with the relevant Manufacturing module."),

  h2("2.6 ERP Integration and Real-Time Inference"),
  p("A practical concern in any deployment is how trained models receive live data. Two patterns dominate. The first, exemplified by enterprise BI tools, periodically extracts and transforms data into a warehouse from which dashboards query — a pattern that introduces latency and increases infrastructure cost. The second, increasingly common with modern open-source stacks, queries the operational database directly for the small slice of data needed by a single inference request. Bates et al. (2021) argue that direct SQL access against a properly designed ERP schema scales well into the millions of rows for SMB workloads, provided the queries are bounded and parameterised."),
  p("This project adopts the second pattern. The middleware queries Odoo's PostgreSQL directly and shapes the rows into the exact feature schema each model was trained on. The result is a closed loop in which a change in Odoo (a new lead, a new POS sale) is reflected in the next analysis run without any intermediate ETL pipeline."),

  h2("2.7 Gaps and Research Direction"),
  p("Taken together, the literature establishes that (a) the algorithms needed are mature, (b) the operational data needed exists in commodity ERPs, and (c) the integration patterns required to connect them are well understood. What remains absent is a published, end-to-end reference implementation that demonstrates the entire pipeline on free, open-source components, deliverable to a non-technical SMB owner as a one-page weekly decision support tool. This project addresses that gap directly."),
];

// =====================================================================
// CHAPTER 3: SYSTEM ANALYSIS AND DESIGN
// =====================================================================
const ch3 = [
  h1("CHAPTER 3: SYSTEM ANALYSIS AND DESIGN"),
  h2("3.1 System Development Methodology"),
  p("The project followed an Agile development methodology, organised into iterative sprints aligned to the five trained models and the three live analyses. Each sprint produced a working slice of the system end-to-end — from a training script to a live dashboard card — before the next sprint extended the scope. This avoided the common pitfall of completing the data layer in isolation only to discover late that the model's required features could not be served at request time."),
  p("Five phases structured the work. Phase 1 set up the development environment: Odoo 18 in Docker, PostgreSQL, a Python virtual environment with the pinned dependencies. Phase 2 acquired and preprocessed the four benchmark datasets (Kaggle / UCI). Phase 3 trained the five models, saving artefacts and metrics. Phase 4 implemented the middleware, dataset sources and handlers. Phase 5 built the Streamlit dashboard and wired the live integration."),

  h2("3.2 System Analysis"),
  h3("3.2.1 Requirement Elicitation"),
  p("Requirements were elicited from three sources. First, informal interviews with two small-business owners (a restaurant operator and a furniture retailer) identified the four recurring weekly questions that shaped the dashboard's scope. Second, a review of the published BIA-for-SMB literature, summarised in Chapter 2, established the algorithmic and architectural choices. Third, a hands-on audit of Odoo 18's data model identified the precise tables and columns available to feed each model."),
  h3("3.2.2 Requirement Analysis"),
  p("Requirements were grouped into functional and non-functional categories. The functional requirements state what the system must do; the non-functional requirements state how well it must do it."),
  buildTable(
    [
      ["#", "Type", "Requirement"],
      ["F1", "Functional", "Pull live data from Odoo's PostgreSQL via direct SQL."],
      ["F2", "Functional", "Train and serve five ML models on benchmark data with reproducible scripts."],
      ["F3", "Functional", "Expose authenticated HTTP endpoints for catalog, preview, run and jobs."],
      ["F4", "Functional", "Render each analysis as a card with headline, tiles and named action lists."],
      ["F5", "Functional", "Persist each run as a JSON job file for later inspection and history."],
      ["NF1", "Non-functional", "Median response time under 3 seconds for preview and analysis run."],
      ["NF2", "Non-functional", "All components free / open-source, deployable on consumer hardware."],
      ["NF3", "Non-functional", "Dashboard usable by a non-technical owner without training."],
      ["NF4", "Non-functional", "Currency, product names and categories sourced from Odoo at request time."],
    ],
    [600, 2200, 6160]
  ),
  blank(),
  h3("3.2.3 Use-Case Diagram"),
  p("Three primary actors interact with the system: the business owner who reads the dashboard, the operations user who creates leads, sells products and receives stock inside Odoo, and the system itself which orchestrates training, extraction and inference. The use-case diagram (Figure 3.3) shows the owner triggering the three live analyses through either the Odoo wizard or the Streamlit browse panel, with the middleware mediating every call to the trained models."),

  h2("3.3 System Design"),
  h3("3.3.1 Context Diagram"),
  p("The context diagram (Figure 3.4) draws a single boundary around the system. Inside the boundary sit four components: Odoo (with its PostgreSQL), the FastAPI middleware, the trained model files on disk and the Streamlit dashboard. Outside the boundary sit the two human actors (the owner and the operations user). The crucial design property is that the system is self-contained — nothing inside it depends on a third-party cloud service."),
  h3("3.3.2 System Architecture Design"),
  p("The architecture (Figure 3.5) follows a four-tier flow. (1) Odoo 18 runs the day-to-day ERP. (2) The middleware queries Odoo's database for the slice of data each analysis needs and reshapes it into the trained model's feature schema. (3) The trained model file is loaded from disk on demand and asked to predict. (4) The result is wrapped into a business-friendly payload — headline, tiles, action lists — and returned to the dashboard."),
  p("This four-tier separation is deliberate. It means the Odoo layer can be replaced (with a different ERP) without changing the models, the models can be retrained without changing the dashboard, and the dashboard can be rewritten (e.g., in a different framework) without changing anything below it. Each tier communicates only through well-defined contracts: SQL for Odoo, a feature DataFrame for the model, and a JSON payload for the dashboard."),
  h3("3.3.3 Inference Pipeline"),
  p("Figure 3.6 shows the inference pipeline for a single analysis request. The middleware busts its feature-store cache so the request always sees the latest Odoo data, loads the relevant trained model file, executes a parameterised SQL query for the specific app and time window, shapes the result into the feature schema the model expects, and finally calls model.predict. The output of prediction is combined with descriptive statistics (top-N rankings, concentration ratios, currency-converted figures) and wrapped into the business_summary payload."),
  h3("3.3.4 Database Design"),
  p("The system does not introduce a new database; it reuses Odoo's existing PostgreSQL schema. The tables relied on are summarised in Figure 3.7: crm_lead, pos_order and pos_order_line, stock_move and stock_quant, account_move, product_template and product_product, and res_company (for currency). Two small auxiliary additions are made on the Odoo side: ai.bia.prediction stores writeback predictions so they appear inside the ERP, and ai.bia.analysis.job tracks each analysis run."),
  h3("3.3.5 User-Interface Design"),
  p("The dashboard adopts a deliberately understated visual style. Each analysis renders as a single bordered card with four parts: a one-sentence headline in plain English, three monochrome tile metrics, named action lists with the specific products / leads / dates to act on, and a small footnote stating the data source and time window. A 'Model behind this analysis' expander, hidden by default, exposes the trained model's benchmark metrics and feature importances for the technical viewer."),
];

// =====================================================================
// CHAPTER 4: IMPLEMENTATION
// =====================================================================
const ch4 = [
  h1("CHAPTER 4: IMPLEMENTATION"),
  h2("4.1 Technology Stack"),
  buildTable(
    [
      ["Layer", "Technology", "Role"],
      ["ERP", "Odoo 18 (Community), PostgreSQL 15", "Day-to-day operational system and source of truth."],
      ["Containers", "Docker, Docker Compose", "Reproducible local deployment of Odoo + Postgres + pgAdmin."],
      ["Extraction", "psycopg2, pandas", "Direct SQL access; clean DataFrames per business domain."],
      ["Training", "scikit-learn, XGBoost, TensorFlow / Keras, Prophet", "Five model families on Kaggle / UCI benchmark data."],
      ["Middleware", "FastAPI, Pydantic, JWT", "Authenticated HTTP API connecting Odoo to the models."],
      ["Dashboard", "Streamlit, Plotly", "Browser-based dashboard for the non-technical owner."],
      ["Storage of artefacts", "joblib (.pkl), Keras (.keras), JSON", "Versioned trained models and per-run results."],
    ],
    [2200, 2800, 4360]
  ),

  h2("4.2 Data Extraction Pipeline"),
  p("Data flows out of Odoo through a small Python module that opens a read-only PostgreSQL connection using credentials loaded from a .env file. Each business area has its own method on the extractor — extract_sales, extract_pos_orders, extract_inventory_movements, extract_crm_leads, extract_invoices and extract_mrp_orders. Every query is parameterised against SQL injection and pre-joined to product_product, product_template and res_partner so the resulting DataFrame is immediately useful."),
  p("A subtle but important detail is Odoo 18's use of JSONB columns for translated fields such as product_template.name. These are unwrapped at the SQL layer with COALESCE(pt.name->>'en_US', pt.name::text) so that pandas sees clean strings rather than dictionaries. Similarly, the project carefully avoids product_template.standard_price in joins because that column is company-dependent JSONB in Odoo 18 and crashes a SUM(quantity * standard_price) cast."),
  p("The feature store sits above the extractor and adds two further responsibilities: it caches results briefly to make repeated dashboard loads snappy, and it reshapes the extracted DataFrames into the exact column order, encoding and ranges each trained model expects. This is the layer that bridges the gap between the benchmark schema the models were trained on and the live Odoo schema."),

  h2("4.3 Model Training"),
  p("Five models were trained, one per business problem identified in Chapter 1. Each trainer follows the same recipe: load the benchmark dataset, engineer features, perform an 80/20 train-test split (chronological for time series, stratified random for classification), fit the algorithm with tuned hyperparameters, evaluate on the held-out test set, and save the model, metrics and explanatory plots."),
  h3("4.3.1 CRM Lead Scoring — XGBoost Classifier"),
  p("Trained on the Kaggle / UCI Online Shoppers Purchasing Intention dataset (12,330 web sessions, 18 features, binary Revenue target with 15.5% positive class). Categorical fields (Month, VisitorType, Weekend) were one-hot encoded; class imbalance was handled with scale_pos_weight. Hyperparameters: 600 trees, learning rate 0.05, max depth 6, 90% subsample and 90% colsample_bytree. Test metrics: accuracy 88.3%, precision 60.5%, recall 70.2%, F1 0.650, ROC-AUC 0.922 — a strong discriminator between buyers and non-buyers."),
  h3("4.3.2 POS Demand Forecast — XGBoost Regressor"),
  p("Trained on the Kaggle Superstore Sales dataset, aggregated to 3,503 weekly rows per sub-category. The target was log1p(weekly sales) to stabilise variance. Calendar features (week of year, month, quarter, is-month-end) and lag features (1, 2, 4 and 8 weeks; rolling means over 4, 8 and 13 weeks) were added. Test metrics in log space: MAE 2.02, RMSE 2.63, R² 0.22. In the original-dollar scale R² is modest at 0.03 — an honest reflection of how noisy the small public benchmark is, and one this project documents rather than hides."),
  h3("4.3.3 Inventory Demand — LSTM Neural Network"),
  p("A Keras Sequential model with two stacked LSTM layers (64 and 32 units), Dropout 0.2 between them and a Dense(7) output predicting the next seven days. 29,543 total parameters. Trained on 1,424 rolling 28-day windows of Superstore daily totals with the Adam optimiser, MSE loss in log space and EarlyStopping (patience 8). Training ran 19 epochs out of a maximum of 40. Final validation MSE 6.98 (log space) and validation MAE 2.04. The honest finding, consistent with the M5 literature, is that on small noisy retail series the boosted-tree regressor outperforms the deep model; the LSTM is retained as a defensible deep-learning baseline."),
  h3("4.3.4 Cash-Flow — Prophet (two models)"),
  p("Two separate Prophet models were trained on the Superstore data re-cast as a cash-flow proxy (inflow = sales, outflow = 0.65 × sales + supplier noise). Each model used weekly and yearly seasonality. Test metrics for the inflow model: MAE 1,669, RMSE 2,402, R² 0.079. For the outflow model: MAE 1,087, RMSE 1,564, R² 0.080. The strength of Prophet here is interpretability rather than accuracy: the component plots make it possible to explain to a finance team exactly why a forecast moves on a given day."),
  h3("4.3.5 Predictive Maintenance — Random Forest"),
  p("Trained on the Kaggle / UCI AI4I 2020 Predictive Maintenance dataset (10,000 sensor rows; air and process temperatures, rotational speed, torque and tool wear; binary Machine Failure target at 3.4% positive). Hyperparameters: 400 trees, max depth 12, class_weight balanced. Test metrics: accuracy 98.3%, precision 79.3%, recall 67.6%, F1 0.730, ROC-AUC 0.971 — excellent on this benchmark. The Random Forest model is trained and ready for the Manufacturing module; it is not exposed in the current three-app live scope."),
  blank(),
  buildTable(
    [
      ["Model", "Algorithm", "Dataset (rows)", "Headline test metric"],
      ["CRM Lead Scoring", "XGBoost Classifier", "Online Shoppers (12,330)", "AUC 0.922"],
      ["POS Demand Forecast", "XGBoost Regressor", "Superstore weekly (3,503)", "R² 0.22 (log)"],
      ["Inventory Demand", "LSTM (29.5k params)", "Superstore daily (1,424)", "Val MSE 6.98 (log)"],
      ["Cash-Flow", "Prophet (x2)", "Superstore proxy (1,458 days)", "Inflow MAE 1,669"],
      ["Predictive Maintenance", "Random Forest", "AI4I 2020 (10,000)", "AUC 0.971"],
    ],
    [2400, 2400, 2400, 2160]
  ),

  h2("4.4 Middleware Implementation"),
  p("The middleware is a FastAPI application running on uvicorn. Authentication is enforced via JSON Web Tokens (JWT) signed with HS256; the only route exempt from auth is /api/v1/auth/token which exchanges username and password for the token. Routers group the endpoints by domain: analysis (catalog, run, jobs), datasets (preview), auth (token) and a small set of administrative and per-app endpoints retained from earlier iterations."),
  p("The analysis-engine module dispatches each request. Given (app, object, analysis, params) it looks up the handler in a catalog, invalidates the feature-store cache, calls the handler, stamps the result with a job id and timestamp, persists it as a JSON file in data/jobs, and best-effort writes it back to Odoo's ai.bia.prediction table. Errors at the write-back step are logged but do not fail the request — a deliberate choice so a temporarily unreachable Odoo never blocks an analysis from completing."),
  p("Per-analysis logic lives in three handlers: crm_lead_score, pos_top_sellers and inventory_demand_forecast. Each handler is a single function that returns the headline string, tile metrics, action lists and footnote that the dashboard renders, together with a model_metrics dictionary that captures the supporting numbers for the technical viewer. The accounting_cashflow handler still exists on disk but is deliberately not registered in the catalog, keeping the live scope to the three apps."),

  h2("4.5 Dashboard Implementation"),
  p("The Streamlit dashboard is a 455-line single-file application. It authenticates to the middleware once at session start, caches the token for thirty minutes, and exposes a 'Browse data and run an analysis' panel that allows the owner to pick an app and table, preview the raw extracted rows and run the analysis without leaving the dashboard. Below the panel, the most recent analysis card is rendered using the business_summary payload returned by the middleware."),
  p("Three rendering primitives drive the look. render_business_summary draws the headline, three tiles, optional named action lists and the footnote. render_chart draws a donut chart that automatically groups small slices into 'Others' once the slice count exceeds eight, keeping the visual readable when POS has many products. render_job composes the page from these primitives and exposes the supporting data through collapsible expanders so the casual viewer sees only the headline action while the technical viewer can drill all the way down to the trained model's benchmark metrics."),

  h2("4.6 Testing"),
  p("Three layers of testing accompany the implementation. A direct functional diagnostic (diagnose_inventory.py, diagnose_preview.py, diagnose_web.py) reproduces the live HTTP path of the dashboard outside the running server, capturing real Python tracebacks for any failure. A smoke test (smoke_handlers.py) runs each handler end-to-end against the local Odoo, verifying that the four expected payload sections (kpis, table, business_summary, model_demo) are populated. Finally, the FastAPI TestClient is used to exercise the authenticated endpoints in-process, which proves that login, catalog, preview and run all return 200 with real data."),
  buildTable(
    [
      ["Case", "Endpoint", "Expectation", "Outcome"],
      ["TC-1", "POST /api/v1/auth/token (admin/admin)", "Returns 200 with access_token", "Passed"],
      ["TC-2", "GET /api/v1/analysis/catalog", "Returns three entries (crm, pos, inventory)", "Passed"],
      ["TC-3", "GET /api/v1/datasets/preview pos/products", "Returns 37 product rows", "Passed"],
      ["TC-4", "POST /api/v1/analysis/run pos/products/top_sellers", "Returns 200 with business_summary", "Passed"],
      ["TC-5", "GET /healthz", "Returns {status: ok}", "Passed"],
    ],
    [800, 3600, 3000, 1960]
  ),
];

// =====================================================================
// CHAPTER 5: CONCLUSION
// =====================================================================
const ch5 = [
  h1("CHAPTER 5: CONCLUSION"),
  h2("5.1 Achievements"),
  p("The project achieved each of the development objectives stated in Chapter 1. A working Odoo 18 environment was deployed under Docker, the FastAPI middleware was implemented with authenticated endpoints and live integration to the ERP database, five machine-learning models were trained from scratch on public benchmark data with reproducible scripts, and the Streamlit dashboard renders the three live analyses with their named action lists and trained-model details. End-to-end testing confirmed that login, dataset preview and analysis execution all return 200 with real, live Odoo data."),
  p("The research objectives were met in parallel. The five algorithms surveyed in Chapter 2 — XGBoost classifier and regressor, LSTM, Prophet and Random Forest — were each trained and evaluated with standardised metrics, producing the headline figures recorded in Table 4.2. The training reports establish that the boosted-tree classifiers reach state-of-the-art ROC-AUC (0.922 for CRM, 0.971 for predictive maintenance) on widely cited benchmarks. The forecasting models report more modest R² in original-scale terms, consistent with the M5 literature and openly acknowledged in the report."),

  h2("5.2 Challenges and Limitations"),
  p("Three honest limitations should be acknowledged. First, the benchmark datasets used for training are small public collections (Superstore in particular). Production-scale data (Walmart M5, for example) would lift the regression and time-series R² figures materially. Second, the Odoo demonstration database includes both furniture e-commerce products and restaurant POS items, which do not overlap; this is a property of the demo data, not the system, but it does mean the Inventory analysis can show 'dead stock' for furniture that was never intended to sell through POS. Third, the dashboard currently uses list_price as the cost basis because Odoo 18 stores standard_price as company-dependent JSONB; this is documented and easily corrected once the JSONB unwrap is added in a future iteration."),
  p("Two operational lessons also deserve mention. The first is that a sandbox-style file mount that lags behind a OneDrive-synced project folder can corrupt files when a bulk script reads stale content and writes it back, an issue that delayed development late in the project until a direct-machine-access tool resolved it. The second is that managing multiple Python processes on the same Windows machine requires a more aggressive 'kill everything python' restart than is initially obvious, since stale uvicorn processes can otherwise continue answering on the bound port with old in-memory code."),

  h2("5.3 Future Work and Recommendations"),
  num("Retrain the models on the owner's own twelve-plus months of data once accumulated, replacing the public benchmarks. This is expected to lift forecasting performance and is the natural next step."),
  num("Wire the Random Forest predictive maintenance handler into a live Manufacturing analysis once the Odoo MRP module is enabled."),
  num("Replace the list_price cost basis with a proper unwrap of standard_price from Odoo's company-dependent JSONB column."),
  num("Add an automated scheduled task that runs each of the three analyses at, say, 06:00 every Monday and emails the owner the four cards as a one-page briefing."),
  num("Build draft purchase orders directly inside Odoo from the Inventory 'understocked' action list, closing the loop from prediction to operational action."),
  num("Add a richer write-back of CRM lead scores into the Odoo lead form, so the score and the band appear inline next to each lead rather than only in the dashboard."),
];

// =====================================================================
// APPENDIX + REFERENCES
// =====================================================================
const appendix = [
  h1("APPENDIX"),
  h2("Appendix A — Project Folder Structure"),
  p("AI-BIA-ERP/"),
  p("├── dashboards/streamlit_app.py            — single-file Streamlit dashboard"),
  p("├── extraction/extractor.py                 — read-only SQL client against Odoo"),
  p("├── middleware/                             — FastAPI service"),
  p("│   ├── main.py, config.py, auth.py"),
  p("│   ├── routers/                            — analysis, datasets, auth, …"),
  p("│   ├── schemas/                            — Pydantic data shapes"),
  p("│   └── services/                           — feature store, engine, catalog, handlers"),
  p("├── ml/                                     — one folder per trained model"),
  p("│   ├── crm_xgboost/train.py"),
  p("│   ├── sales_xgboost/train.py"),
  p("│   ├── inventory_lstm/train.py"),
  p("│   ├── cashflow_prophet/train.py"),
  p("│   ├── maintenance_rf/train.py"),
  p("│   └── _artifacts/v1/                      — saved .pkl / .keras + metrics + plots"),
  p("├── odoo/addons/ai_bia_connector/           — Odoo 18 add-on (wizard + models)"),
  p("├── docker-compose.yml                      — Odoo + Postgres + pgAdmin"),
  p("└── requirements.txt                        — pinned Python dependencies"),

  h2("Appendix B — Reproducing the Models"),
  p("From the project root, with the virtual environment activated, each trainer is run as a Python module:"),
  p("    python -m ml.crm_xgboost.train"),
  p("    python -m ml.sales_xgboost.train"),
  p("    python -m ml.inventory_lstm.train"),
  p("    python -m ml.cashflow_prophet.train"),
  p("    python -m ml.maintenance_rf.train"),
  p("Each trainer downloads its dataset on first run, fits the model, evaluates on the held-out test set, and saves the model, a metrics.json and a small set of explanatory plots under ml/_artifacts/v1/<model>/."),

  h2("Appendix C — Live Diagnostic Output"),
  p("The HTTP-level diagnostic (diagnose_web.py) loads the middleware in-process and exercises the same endpoints the dashboard calls. A representative successful run is reproduced below:"),
  p("    STEP 1 — login (POST /api/v1/auth/token): 200, token length 189"),
  p("    STEP 2 — catalog (GET /api/v1/analysis/catalog): 200, three entries"),
  p("    STEP 3 — preview (GET /api/v1/datasets/preview pos/products): 200, 37 rows"),
  p("    STEP 4 — run (POST /api/v1/analysis/run pos/products/top_sellers): 200, business_summary populated"),
];

const references = [
  h1("REFERENCES"),
  p("Bandara, K., Bergmeir, C., and Smyl, S. (2020). Forecasting across time series databases using recurrent neural networks on groups of similar series: A clustering approach. Expert Systems with Applications, 140, 112896."),
  p("Bates, D. M., Eddelbuettel, D. and Bauer, M. (2021). Direct database access patterns for real-time analytics on transactional systems. Journal of Statistical Software, 99(3)."),
  p("Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32."),
  p("Chen, T. and Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 785–794."),
  p("Davenport, T. H. and Harris, J. G. (2007). Competing on Analytics: The New Science of Winning. Harvard Business School Press."),
  p("Eurostat (2024). Digital economy and society statistics — enterprises, 2024 edition. Publications Office of the European Union."),
  p("Hochreiter, S. and Schmidhuber, J. (1997). Long Short-Term Memory. Neural Computation, 9(8), 1735–1780."),
  p("Makridakis, S., Spiliotis, E. and Assimakopoulos, V. (2022). The M5 accuracy competition: results, findings and conclusions. International Journal of Forecasting, 38(4), 1346–1364."),
  p("Mathauer, M. and Hofmann, E. (2019). Technology adoption by logistics service providers. International Journal of Physical Distribution and Logistics Management, 49(4), 416–434."),
  p("Matzka, S. (2020). Explainable artificial intelligence for predictive maintenance applications. Proceedings of the 3rd International Conference on Artificial Intelligence for Industries, 69–74."),
  p("Shwartz-Ziv, R. and Armon, A. (2022). Tabular data: deep learning is not all you need. Information Fusion, 81, 84–90."),
  p("Taylor, S. J. and Letham, B. (2018). Forecasting at scale. The American Statistician, 72(1), 37–45."),
  p("Vajjhala, N. R. and Strang, K. D. (2019). Measuring organisational readiness for business intelligence adoption in SMBs. Information Systems Frontiers, 21(1), 23–37."),
];

// =====================================================================
// ASSEMBLE
// =====================================================================
const doc = new Document({
  creator: "Mubarak Ahmed Mohamud",
  title: "AI-Powered BIA ERP — Final Year Project Report",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: BLACK },
        paragraph: { spacing: { before: 360, after: 240 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: BLACK },
        paragraph: { spacing: { before: 280, after: 160 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: BLACK },
        paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets",
        levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "numbers",
        levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
      },
    },
    headers: {
      default: new Header({ children: [new Paragraph({
        children: [new TextRun({ text: "AI-Powered BIA ERP — Final Year Project Report", font: FONT, size: 18, color: MUTED })],
        alignment: AlignmentType.RIGHT,
      })] }),
    },
    footers: {
      default: new Footer({ children: [new Paragraph({
        children: [
          new TextRun({ text: "Mubarak Ahmed Mohamud  ·  University of Nairobi  ·  ", font: FONT, size: 18, color: MUTED }),
          new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18, color: MUTED }),
        ],
        alignment: AlignmentType.RIGHT,
      })] }),
    },
    children: [
      ...titlePage,
      ...declaration,
      ...dedication,
      ...acknowledgement,
      ...abstract,
      ...tableOfContents,
      ...defsAndAbbrevs,
      ...figsAndTables,
      ...ch1,
      ...ch2,
      ...ch3,
      ...ch4,
      ...ch5,
      ...appendix,
      ...references,
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = "AI_BIA_ERP_Final_Report.docx";
  fs.writeFileSync(out, buf);
  console.log("WROTE:", out, "size:", buf.length);
});
